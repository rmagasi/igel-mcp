"""Apache Derby backend: the UMS embedded database.

The UMS starts a Derby network server on localhost (port 1528) inside its own
process, so igel-mcp can read while the UMS runs. Python has no Derby driver,
the backend uses JDBC through JPype with the Java runtime and derbyclient.jar
the UMS ships. That means igel-mcp runs on the UMS server (deployment mode
"server") or reaches localhost:1528 through a tunnel.

Read-only: the database user is in derby.database.readOnlyAccessUsers, the
connection is set read-only as well, plus the SQL guard. Derby has no
column-level lock here, secrets are masked by igel-mcp.
"""

from __future__ import annotations

import datetime as dt
import decimal
import glob
import math
import os
import re
import threading
from typing import Any, Callable

from igel_mcp.config import DbConfig
from igel_mcp.db.derby_booleans import BOOLEAN_COLUMNS
from igel_mcp.masking import is_secret_column
from igel_mcp.db.base import Backend, DatabaseError, QueryResult, bind, check_identifier

UMS_HOMES = (r"C:\Program Files\IGEL\RemoteManager", "/opt/IGEL/RemoteManager")
_JVM_LOCK = threading.Lock()


def _ums_home() -> str | None:
    for home in UMS_HOMES:
        if os.path.isdir(home):
            return home
    return None


def find_java_home(cfg: DbConfig) -> str:
    if cfg.java_home:
        return cfg.java_home
    home = _ums_home()
    if home and os.path.isdir(os.path.join(home, "_jvm")):
        return os.path.join(home, "_jvm")
    if os.environ.get("JAVA_HOME"):
        return os.environ["JAVA_HOME"]
    raise DatabaseError("no Java runtime found, set IGEL_MCP_JAVA_HOME (Java 21 for Derby 10.17)")


def find_jvm_library(java_home: str) -> str:
    for rel in (("bin", "server", "jvm.dll"), ("lib", "server", "libjvm.so"),
                ("lib", "server", "libjvm.dylib")):
        path = os.path.join(java_home, *rel)
        if os.path.isfile(path):
            return path
    raise DatabaseError(f"no JVM library under {java_home}")


def find_classpath(cfg: DbConfig) -> list[str]:
    if cfg.derby_classpath:
        return [p for p in cfg.derby_classpath.split(os.pathsep) if p]
    home = _ums_home()
    jars: list[str] = []
    if home:
        lib = os.path.join(home, "rmguiserver", "lib")
        for pattern in ("derbyclient-*.jar", "derbyshared-*.jar"):
            jars += sorted(glob.glob(os.path.join(lib, pattern)))
    if not any("derbyclient" in j for j in jars):
        raise DatabaseError("derbyclient.jar not found, set IGEL_MCP_DERBY_CLASSPATH")
    return jars


class DerbyBackend(Backend):
    dialect = "derby"
    display_name = "Apache Derby (UMS embedded database)"
    column_lock = False

    def __init__(self, cfg: DbConfig) -> None:
        super().__init__(cfg)
        self.schema = check_identifier(cfg.schema, "schema").upper()
        self._jpype: Any = None

    # -- JVM and connection ----------------------------------------------

    def _jvm(self) -> Any:
        with _JVM_LOCK:
            if self._jpype is not None:
                return self._jpype
            try:
                import jpype
            except ImportError:
                raise DatabaseError("the Derby backend needs JPype1, install igel-mcp[derby]") from None
            if not jpype.isJVMStarted():
                java_home = find_java_home(self.cfg)
                jpype.startJVM(find_jvm_library(java_home), "-Xmx256m",
                               classpath=find_classpath(self.cfg), convertStrings=True)
            self._jpype = jpype
            return jpype

    def _connect(self) -> Any:
        jpype = self._jvm()
        props = jpype.JClass("java.util.Properties")()
        props.setProperty("user", self.cfg.user)
        props.setProperty("password", self.cfg.password)
        url = f"jdbc:derby://{self.cfg.host}:{self.cfg.port}/{self.cfg.name}"
        try:
            conn = jpype.JClass("java.sql.DriverManager").getConnection(url, props)
        except Exception as exc:  # java.sql.SQLException
            raise DatabaseError(f"cannot connect to the Derby database: {_message(exc)}") from None
        conn.setReadOnly(True)
        conn.setAutoCommit(False)
        conn.setSchema(self.schema)
        return conn

    def known_raw(self, name: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        # with the content of blobs, which every other path replaces by their size
        columns, rows, _ = self._execute(self.known_sql(name), params or {}, self.CATALOG_ROWS,
                                         blobs=True)
        return [dict(zip(columns, row)) for row in rows]

    def _execute(self, query: Any, params: dict[str, Any], max_rows: int, blobs: bool = False
                 ) -> tuple[list[str], list[list[Any]], bool]:
        sql, args = bind(query, params) if params else (str(query), [])
        conn = self._connect()
        try:
            stmt = conn.prepareStatement(sql)
            stmt.setQueryTimeout(max(1, math.ceil(self.cfg.statement_timeout_ms / 1000)))
            stmt.setMaxRows(max_rows + 1)
            for i, value in enumerate(args, 1):
                self._set(stmt, i, value)
            rs = stmt.executeQuery()
            md = rs.getMetaData()
            n = md.getColumnCount()
            columns = [str(md.getColumnLabel(i)).lower() for i in range(1, n + 1)]
            booleans = _boolean_positions(md, n, self._jpype.JClass("java.sql.Types").SMALLINT)
            rows: list[list[Any]] = []
            while rs.next():
                row = [_value(rs.getObject(i), blobs) for i in range(1, n + 1)]
                for i in booleans:
                    if row[i] in (0, 1):
                        row[i] = bool(row[i])
                rows.append(row)
        except DatabaseError:
            raise
        except Exception as exc:
            raise _translate(exc, self.cfg.statement_timeout_ms) from None
        finally:
            try:
                conn.rollback()
            finally:
                conn.close()
        truncated = len(rows) > max_rows
        return columns, rows[:max_rows], truncated

    def _set(self, stmt: Any, i: int, value: Any) -> None:
        jpype = self._jpype
        types = jpype.JClass("java.sql.Types")
        if value is None:
            try:
                sqltype = stmt.getParameterMetaData().getParameterType(i)
            except Exception:
                sqltype = types.VARCHAR
            stmt.setNull(i, sqltype)
        elif isinstance(value, bool):
            stmt.setBoolean(i, value)
        elif isinstance(value, int):
            stmt.setLong(i, jpype.JLong(int(value)))
        elif isinstance(value, float):
            stmt.setDouble(i, jpype.JDouble(float(value)))
        elif isinstance(value, dt.datetime):
            ts = jpype.JClass("java.sql.Timestamp")
            stmt.setTimestamp(i, ts.valueOf(value.strftime("%Y-%m-%d %H:%M:%S")))
        else:
            stmt.setString(i, str(value))

    # -- catalog through JDBC metadata -------------------------------------

    def _metadata(self, call: Callable[[Any], Any]) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rs = call(conn.getMetaData())
            md = rs.getMetaData()
            n = md.getColumnCount()
            names = [str(md.getColumnLabel(i)).lower() for i in range(1, n + 1)]
            out = []
            while rs.next():
                out.append({names[i - 1]: _value(rs.getObject(i)) for i in range(1, n + 1)})
            return out
        except DatabaseError:
            raise
        except Exception as exc:
            raise _translate(exc, self.cfg.statement_timeout_ms) from None
        finally:
            try:
                conn.rollback()
            finally:
                conn.close()

    def _table(self, table: str) -> str:
        name = check_identifier(table, "table name").upper()
        found = self._metadata(lambda m: m.getTables(None, self.schema, name, None))
        if not found:
            raise DatabaseError(f"table {table!r} not found in schema {self.schema.lower()!r}")
        return name

    def list_tables(self) -> QueryResult:
        rows = self._metadata(lambda m: m.getTables(None, self.schema, "%", None))
        cols = self._metadata(lambda m: m.getColumns(None, self.schema, "%", "%"))
        blocked: dict[str, int] = {}
        for c in cols:
            if is_secret_column(c["column_name"], [c["table_name"]]):
                t = c["table_name"].lower()
                blocked[t] = blocked.get(t, 0) + 1
        out = [[r["table_name"].lower(), "view" if r["table_type"] == "VIEW" else "table",
                None, r["table_name"].lower() not in blocked, blocked.get(r["table_name"].lower(), 0)]
               for r in rows if r["table_type"] in ("TABLE", "VIEW")]
        res = QueryResult(["table_name", "kind", "approx_rows", "fully_readable", "locked_columns"],
                          sorted(out))
        res.notes.append("Derby keeps no row statistics, approx_rows is empty. Derby has no "
                         "column lock: igel-mcp blocks secret columns in db_query and masks "
                         "them in db_sample_rows (locked_columns counts them).")
        return res

    def describe_table(self, table: str) -> dict[str, Any]:
        name = self._table(table)
        cols = self._metadata(lambda m: m.getColumns(None, self.schema, name, "%"))
        pks = self._metadata(lambda m: m.getPrimaryKeys(None, self.schema, name))
        out_fk = self._metadata(lambda m: m.getImportedKeys(None, self.schema, name))
        in_fk = self._metadata(lambda m: m.getExportedKeys(None, self.schema, name))
        constraints: list[dict[str, Any]] = []
        if pks:
            constraints.append({"name": pks[0]["pk_name"], "kind": "primary key",
                                "definition": "PRIMARY KEY (" + ", ".join(
                                    p["column_name"].lower() for p in
                                    sorted(pks, key=lambda p: p["key_seq"])) + ")",
                                "direction": "outgoing", "from_table": name.lower()})
        for fk in out_fk:
            constraints.append({"name": fk["fk_name"], "kind": "foreign key",
                                "definition": f"FOREIGN KEY ({fk['fkcolumn_name'].lower()}) REFERENCES "
                                              f"{fk['pktable_name'].lower()}({fk['pkcolumn_name'].lower()})",
                                "direction": "outgoing", "from_table": name.lower()})
        for fk in in_fk:
            constraints.append({"name": fk["fk_name"], "kind": "foreign key",
                                "definition": f"FOREIGN KEY ({fk['fkcolumn_name'].lower()}) REFERENCES "
                                              f"{name.lower()}({fk['pkcolumn_name'].lower()})",
                                "direction": "incoming", "from_table": fk["fktable_name"].lower()})
        return {
            "table": name.lower(),
            "schema": self.schema.lower(),
            "columns": [{"column_name": c["column_name"].lower(),
                         "data_type": _type_text(c),
                         "nullable": c["nullable"] == 1,
                         "readable": not is_secret_column(c["column_name"], [name])} for c in sorted(cols, key=lambda c: c["ordinal_position"])],
            "constraints": constraints,
        }

    def find_columns(self, keyword: str) -> QueryResult:
        kw = (keyword or "").strip().lower()
        if not kw or len(kw) > 60:
            raise DatabaseError("keyword must be 1 to 60 characters")
        cols = self._metadata(lambda m: m.getColumns(None, self.schema, "%", "%"))
        rows = [[c["table_name"].lower(), c["column_name"].lower(), _type_text(c),
                 not is_secret_column(c["column_name"], [c["table_name"]])]
                for c in cols if kw in c["table_name"].lower() or kw in c["column_name"].lower()]
        return QueryResult(["table_name", "column_name", "data_type", "readable"], rows[:500],
                           truncated=len(rows) > 500)

    def sample_rows(self, table: str, limit: int) -> QueryResult:
        name = self._table(table)
        cols = self._metadata(lambda m: m.getColumns(None, self.schema, name, "%"))
        names = [c["column_name"] for c in sorted(cols, key=lambda c: c["ordinal_position"])]
        n = min(limit, 50)
        sql = ("SELECT " + ", ".join(f'"{c}"' for c in names) +
               f' FROM "{self.schema}"."{name}" FETCH FIRST {n} ROWS ONLY')
        return self.run(sql, max_rows=n, table=name.lower())

    def known_sql(self, name: str) -> str:
        from igel_mcp.db.portable_queries import QUERIES, sql_for

        if name not in QUERIES or callable(QUERIES[name]):
            raise DatabaseError(f"query {name!r} has no SQL text")
        return sql_for(self, name)

    def known(self, name: str, params: dict[str, Any] | None = None,
              max_rows: int | None = None) -> QueryResult:
        from igel_mcp.db.portable_queries import QUERIES

        try:
            query = QUERIES[name]
        except KeyError:
            raise DatabaseError(f"unknown query {name!r}") from None
        if callable(query):
            return query(self, params or {}, max_rows)
        return self.run(query, params or {}, max_rows=max_rows)


__all__ = ["DerbyBackend", "bind"]


def _type_text(col: dict[str, Any]) -> str:
    t = str(col.get("type_name") or "").lower()
    size = col.get("column_size")
    if t in ("varchar", "char", "character", "char () for bit data", "varchar () for bit data") and size:
        return f"{t}({size})"
    if t == "decimal" and size:
        return f"decimal({size},{col.get('decimal_digits') or 0})"
    return t


def _blob_bytes(v: Any) -> bytes:
    """The content of a java.sql.Blob."""
    size = int(v.length())
    return bytes(v.getBytes(1, size)) if size else b""


def _value(v: Any, blobs: bool = False) -> Any:
    if v is None:
        return None
    try:
        cls = str(v.getClass().getName())
    except Exception:
        return v  # already a Python value
    if cls in ("java.lang.Integer", "java.lang.Long", "java.lang.Short", "java.lang.Byte"):
        return int(v)
    if cls in ("java.lang.Double", "java.lang.Float"):
        return float(v)
    if cls == "java.lang.Boolean":
        return bool(v)
    if cls == "java.lang.String":
        return str(v)
    if cls == "java.math.BigDecimal":
        return decimal.Decimal(str(v.toPlainString()))
    if cls == "java.sql.Timestamp":
        return dt.datetime.fromisoformat(str(v.toString()))
    if cls == "java.sql.Date":
        return dt.date.fromisoformat(str(v.toString()))
    if cls == "java.sql.Time":
        return dt.time.fromisoformat(str(v.toString()))
    if "Clob" in cls:
        return str(v.getSubString(1, int(v.length())))
    if "Blob" in cls:
        # by default only the size travels on (shown as "<binary, n bytes>")
        return _blob_bytes(v) if blobs else bytes(int(v.length()))
    if cls == "[B":
        return bytes(v)
    return str(v)


def _message(exc: BaseException) -> str:
    text = str(getattr(exc, "getMessage", lambda: str(exc))() or exc)
    return text.strip().splitlines()[0] if text.strip() else type(exc).__name__


def _boolean_positions(md: Any, n: int, smallint: int) -> list[int]:
    """Result positions that hold a PostgreSQL-boolean column, found by base
    table and column. Derby reports an alias as the column name, so an aliased
    column (is_error AS e) stays 0/1. Computed values stay numbers."""
    out = []
    for i in range(1, n + 1):
        try:
            if md.getColumnType(i) != smallint:
                continue
            key = f"{str(md.getTableName(i)).lower()}.{str(md.getColumnName(i)).lower()}"
        except Exception:
            continue
        if key in BOOLEAN_COLUMNS:
            out.append(i - 1)
    return out


def _translate(exc: BaseException, timeout_ms: int) -> DatabaseError:
    state = ""
    try:
        state = str(exc.getSQLState() or "")
    except Exception:
        pass
    # 2550x: refused by the read-only user, XJ207: the driver refuses to run
    # anything but a query through executeQuery
    if state in ("25502", "25503", "25505", "XJ207"):
        return DatabaseError("write attempt blocked, the connection is read-only")
    if state == "XCL52":
        return DatabaseError(f"query cancelled after {timeout_ms} ms (statement timeout)")
    if state.startswith("08"):
        return DatabaseError(f"Derby connection error: {_message(exc)}")
    return DatabaseError(f"database error ({state or 'unknown'}): {_message(exc)}")
