"""Masking of secrets in query results.

Runs in Python, the same for every database type. Works together with the
column lock in the database (sql/mcp_reader_column_lock.sql): the lock stops
the read, the masking catches what still gets through, for example secrets
stored as values in ordinary settings rows.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

MASK = "***hidden***"

# Secret columns found in the UMS 12.15.100 schema, as table.column. Same list
# as the database column lock.
SECRET_COLUMNS = frozenset({
    "ad_ldap_config.user_pw", "ad_realm.browse_user_pw", "ald_token.token",
    "ald_token.activation_key", "ald_token.product_key", "apo_brepository.userpassword",
    "apo_brepository.adminpassword", "auth_remember_me_token.token", "certificate.private_key",
    "dsa_license.activationkey", "dsa_license.license_key", "external_storage.secret_ref",
    "fw_customization.pw", "idp_client_registration.client_secret",
    "keystore_entries.private_key", "license_deployment_exec.ald_token",
    "oauth2_authorization.access_token_value", "oauth2_authorization.oidc_id_token_value",
    "oauth2_authorization.refresh_token_value", "oauth2_authorized_client.access_token_value",
    "oauth2_authorized_client.refresh_token_value", "oauth2_registered_client.client_secret",
    "onboarding_token.token", "push_certificate_renewal.renew_private_key",
    "remoteaccesspassword.password", "service_auth.private_key", "service_auth.key_certificate",
    "tcuser.password", "thinclienthassecret.certificate", "tpe_ios.push_token",
    "tpe_ios.unlock_token", "trusteeuser.pw", "ums_proxys.proxy_password", "urlfile.password",
    "user_registration_mdm.identity_certificate", "user_registration_otm.password",
    "user_registration_otm.password_hashed", "user_registration_tc.password",
    "user_registration_tc.password_hashed", "user_registration_ums.password",
    "usg_user_registration.password", "usg_user_registration.onetimepassword",
    "usg_user_registration.identity_certificate",
    # added 2026-11-27 after a scan of the readable columns (license keys and
    # files, OAuth codes, session data, device terminal keys, the iOS view)
    "auth_login_session_attributes.attribute_bytes",
    "auth_remember_me_token.series",
    "dsa_license.license_file",
    "epr_ums_license_files.epr_license_actkey",
    "epr_ums_license_files.epr_license_content",
    "oauth2_authorization.attributes",
    "oauth2_authorization.authorization_code_value",
    "oauth2_authorization.device_code_value",
    "oauth2_authorization.state",
    "oauth2_authorization.user_code_value",
    "thinclient.activationkey",
    "thinclient.terminalkey",
    "tpe_ios.push_magic",
    "tpe_ios_devices.push_magic",
    "tpe_ios_devices.push_token",
    "tpe_ios_devices.unlock_token",
})

# Column names that hold secrets in any table, also after aliasing to a
# similar name. Over-masking a harmless column is the safe side.
SECRET_COLUMN_NAME = re.compile(
    r"(passw|^pw$|_pw$|pwd|secret|^token$|_token$|token_value|private_?key|key_certificate"
    r"|credential|activation_?key|actkey|terminal_?key|license_?key|product_?key|keytab|passphrase"
    r"|code_value|push_magic|license_file|license_content)",
    re.IGNORECASE,
)

# Settings whose value is a secret, recognised by the setting's class name.
SECRET_SETTING_CLASS = re.compile(r"(passw|crypt|secret|passphrase|keytab)", re.IGNORECASE)
SETTING_CLASS_COLUMNS = frozenset({"classname", "paramclassname"})
SETTING_VALUE_COLUMNS = frozenset({"pvalue", "defaultvalue", "assignedvalue", "value"})

# IGEL stores encrypted settings as <001 followed by hex digits>.
CRYPT_VALUE = re.compile(r"^<?0\d{2}[0-9a-fA-F]{16,}>?$")

# Password hashes in common formats: {ALGORITHM}..., $2a$..., $argon2...,
# $5$ / $6$ crypt, pbkdf2. Caught by content, also when the column is aliased.
HASH_VALUE = re.compile(
    r"^(\{[A-Z0-9_-]{3,}\}\S{8,}|\$(2[abxy]|argon2(id|i|d)?|5|6|pbkdf2[-_a-z0-9]*)\$\S{8,})$")


# Column names too common to block everywhere. They count as secret only in
# the tables listed in SECRET_COLUMNS (app state, session attributes elsewhere
# are harmless).
GENERIC_COLUMN_NAMES = frozenset({"state", "attributes", "series"})


def is_secret_column(column: str, tables: "Sequence[str] | None" = None) -> bool:
    """True for a column that holds secrets. A distinctive name is secret in
    any table. A generic name is secret only in one of the given tables."""
    col = column.lower()
    if col in GENERIC_COLUMN_NAMES:
        return any(f"{t.lower()}.{col}" in SECRET_COLUMNS for t in (tables or ()))
    return bool(SECRET_COLUMN_NAME.search(col)) or any(s.endswith("." + col) for s in SECRET_COLUMNS)


#: tables (and views) that hold at least one secret column
SECRET_TABLES = frozenset(s.split(".", 1)[0] for s in SECRET_COLUMNS)


def tables_with_secrets(tables: "Sequence[str]") -> list[str]:
    """Those of the given tables that hold a secret column, lower case, sorted."""
    return sorted({t.lower() for t in tables} & SECRET_TABLES)


def is_secret_value(value: str) -> bool:
    v = value.strip()
    return bool(CRYPT_VALUE.match(v) or HASH_VALUE.match(v))


def _is_secret_column(column: str, table: str | None,
                      tables: "Sequence[str] | None" = None) -> bool:
    col = column.lower()
    for t in ([table] if table else []) + list(tables or ()):
        if f"{t.lower()}.{col}" in SECRET_COLUMNS:
            return True
    return bool(SECRET_COLUMN_NAME.search(col))


def mask_rows(
    columns: Sequence[str], rows: Sequence[Sequence[Any]], table: str | None = None,
    tables: "Sequence[str] | None" = None,
) -> tuple[list[list[Any]], int]:
    """Return the rows with secrets replaced, and how many values were masked.
    tables names every table a free query reads: a result column then counts as
    secret when any of them has a secret column of that name."""
    lower = [c.lower() for c in columns]
    secret_idx = {i for i, c in enumerate(lower) if _is_secret_column(c, table, tables)}
    class_idx = [i for i, c in enumerate(lower) if c in SETTING_CLASS_COLUMNS]
    value_idx = [i for i, c in enumerate(lower) if c in SETTING_VALUE_COLUMNS]
    masked = 0
    out: list[list[Any]] = []
    for row in rows:
        new = list(row)
        row_secret = set(secret_idx)
        if class_idx and value_idx:
            for i in class_idx:
                v = new[i]
                if isinstance(v, str) and SECRET_SETTING_CLASS.search(v):
                    row_secret.update(value_idx)
        for i, v in enumerate(new):
            if v is None:
                continue
            if i in row_secret:
                new[i] = MASK
                masked += 1
            elif isinstance(v, (bytes, bytearray, memoryview)):
                new[i] = f"<binary, {len(bytes(v))} bytes>"
            elif isinstance(v, str) and is_secret_value(v):
                new[i] = MASK
                masked += 1
        out.append(new)
    return out, masked


def mask_setting_value(classname: str, value):
    """Mask one setting value by its class name or its content."""
    if value is None:
        return None
    if SECRET_SETTING_CLASS.search(classname or ""):
        return MASK
    if isinstance(value, str) and is_secret_value(value):
        return MASK
    return value


def mask_json(data: Any) -> tuple[Any, int]:
    """Mask secrets in a JSON answer (IMI): keys that name a secret, and
    values that look like an encrypted setting or a password hash."""
    count = 0

    def walk(x: Any) -> Any:
        nonlocal count
        if isinstance(x, dict):
            out = {}
            for k, v in x.items():
                if isinstance(k, str) and SECRET_COLUMN_NAME.search(k) and v not in (None, ""):
                    out[k] = MASK
                    count += 1
                else:
                    out[k] = walk(v)
            return out
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, str) and is_secret_value(x):
            count += 1
            return MASK
        return x

    return walk(data), count
