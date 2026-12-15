// igel-mcp setup wizard. The work happens in Python (setupcore), reached through
// window.pywebview.api. Generated passwords and the trusted certificate stay on
// the Python side, the page only asks and shows.
"use strict";

const $ = (id) => document.getElementById(id);
const STEP = { source: "Data source", admin: "Administrator", database: "Database", imi: "IMI", tls: "Certificate",
  clients: "Clients", network: "Network", remote: "igel-mcp server", apps: "AI apps", summary: "Finish" };
const TEXT = {
  source: ["Where is the UMS data?", "igel-mcp reads the UMS database (the most detail: effective settings, apps, licenses, logins) and/or the IMI, the REST API of the UMS server. Both together work best. Everything stays read-only."],
  database: ["Database", "Find database and schema in the UMS Administrator under Datasource. The server name is the one this machine reaches, not the 'localhost' the UMS Administrator shows."],
  imi: ["IMI (UMS REST API)", "A UMS administrator for igel-mcp with Browse and Read on the Devices and Profiles nodes (UMS Console > Access Control), no global permissions. The address is the UMS server with its web port, usually 8443."],
  apps: ["AI apps and settings file", "Pick the AI apps that should use igel-mcp. Each gets an entry named igel, other entries stay and a backup is made. The settings file holds addresses and names only, passwords go to the secret store."],
  summary: ["Summary", "Check what Finish will set up. Nothing is changed before you click Finish."],
  admin: ["Server mode", "igel-mcp runs on this UMS server as a Windows service, and AI apps on the admin PCs connect over HTTPS."],
  tls: ["Certificate for HTTPS", "The admin PCs connect to igel-mcp over HTTPS. The certificate must carry the name the clients use."],
  clients: ["Clients", "Every admin PC or person gets a token of its own. Remove a client here to lock it out."],
  network: ["Port and firewall", "The service listens on this port. Windows Firewall lets only the admin PCs in."],
  remote: ["Connect to an igel-mcp server", "The UMS server runs igel-mcp in server mode. This PC connects to it with its own token."],
};
const SOURCE_NAME = { mssql: "Microsoft SQL Server", postgres: "PostgreSQL", derby: "Embedded database", none: "IMI only", remote: "igel-mcp server" };

let state = null;
let index = 0;
let certPending = false;

const api = () => (window.pywebview && window.pywebview.api) || window.mockApi;
const val = (id) => ($(id).value || "").trim();
const checked = (id) => !!$(id).checked;
const source = () => (!serverRole() && !state.ums_here && $("access").value === "remote") ? "remote" : ($("source").value || "mssql");
const useImi = () => source() !== "remote" && (checked("use-imi") || source() === "none");
const serverRole = () => !!state && state.ums_here && $("role").value === "server";
let remoteMode = "full";
let dbOk = false, imiOk = false;       /* a passing test is needed before Next */
let dbUnlocked = false, dbManual = false, newPw = false;
let tlsReady = false;
let clients = [];

function pages() {
  const p = ["source"];
  if (serverRole()) {
    if (!state.admin) return p;          /* Next restarts the wizard as administrator */
    if (source() !== "none") p.push("database");
    if (useImi()) p.push("imi");
    return p.concat(["tls", "clients", "network", "summary"]);
  }
  /* no path chosen yet: the steps are not known, show the first one only */
  if (!state.ums_here && !$("access").value) return p;
  if (source() === "remote") return p.concat(["remote", "apps", "summary"]);
  if (source() !== "none") p.push("database");
  if (useImi()) p.push("imi");
  return p.concat(["apps", "summary"]);
}

function setStatus(id, kind, text) {
  const el = $(id);
  el.className = "status " + (kind || "");
  el.textContent = text || "";
  /* a result below the fold is easy to miss: bring it into view */
  if (text) requestAnimationFrame(() => el.scrollIntoView({ block: "nearest", behavior: "smooth" }));
}

function collect() {
  const v = {}, s = {};
  const src = source();
  if (src === "remote") {
    v.IGEL_MCP_CONNECT_URL = val("remote-url");
    s.IGEL_MCP_CONNECT_TOKEN = $("remote-token").value || "";
    if (remoteMode === "imi") {
      v.IGEL_MCP_CONNECT_UMS_USER = val("remote-ums-user");
      s.IGEL_MCP_CONNECT_UMS_PASSWORD = $("remote-ums-password").value || "";
    }
    return [v, s];
  }
  if (src !== "none") {
    v.IGEL_MCP_DB_TYPE = src;
    v.IGEL_MCP_DB_HOST = src === "derby" ? "localhost" : val("db-host");
    v.IGEL_MCP_DB_PORT = src === "derby" ? "" : val("db-port");
    if (src !== "derby") { v.IGEL_MCP_DB_NAME = val("db-name"); v.IGEL_MCP_DB_SCHEMA = val("db-schema"); }
    if (src === "mssql" && checked("db-windows")) v.IGEL_MCP_DB_AUTH = "windows";
    else { v.IGEL_MCP_DB_USER = val("db-user"); s.IGEL_MCP_DB_PASSWORD = $("db-password").value || ""; }
    if (src === "mssql" && checked("db-trust")) v.IGEL_MCP_DB_TRUST_SERVER_CERT = "true";
  }
  if (useImi()) {
    v.IGEL_MCP_IMI_URL = val("imi-url").replace(/\/+$/, "");
    v.IGEL_MCP_IMI_USER = val("imi-user");
    s.IGEL_MCP_IMI_PASSWORD = $("imi-password").value || "";
  }
  /* personal data: the login history tools are off unless switched on here */
  const other = state.enable_other ? state.enable_other.split(",") : [];
  v.IGEL_MCP_ENABLE_TOOLS = other.concat(checked("login-history") ? ["ums_login_history", "imi_login_history"] : []).join(",");
  return [v, s];
}

function show() {
  const p = pages();
  index = Math.min(index, p.length - 1);
  const page = p[index];
  document.querySelectorAll(".page").forEach((el) => el.classList.toggle("active", el.dataset.page === page));
  const [title, sub] = TEXT[page];
  $("title").textContent = page === "database" ? `Database: ${SOURCE_NAME[source()]}` : title;
  $("subtitle").textContent = sub;
  $("steps").innerHTML = p.map((name, i) => {
    const cls = i === index ? "current" : i < index ? "done" : "";
    const mark = i < index ? "✓" : String(i + 1);
    return `<li class="${cls}"><span class="mark">${mark}</span>${STEP[name]}</li>`;
  }).join("");
  $("btn-back").disabled = index === 0;
  $("btn-next").textContent = page === "summary" ? "Finish" : "Next";
  if (page === "database") {
    layoutDatabase();
    /* server mode with a stored password: test at once, nothing to type */
    if (serverRole() && !dbOk && (state.odbc || source() !== "mssql") && (state.stored.IGEL_MCP_DB_PASSWORD || state.pendingDbPassword)) $("btn-test-db").click();
  }
  if (page === "tls") layoutTls();
  if (page === "remote") layoutRemote();
  $("role-card").hidden = !state.ums_here;
  $("access-card").hidden = !!state.ums_here || !!state.open_file;
  $("open-file-card").hidden = !state.open_file || !!state.ums_here;
  const undecided = !state.ums_here && !$("access").value;
  const direct = source() !== "remote" && !undecided;
  $("db-card").hidden = !direct || (serverRole() && !dbManual);
  $("imi-card").hidden = !direct;
  $("login-history-card").hidden = !direct;
  /* the note on the embedded database only makes sense next to the database choice */
  if (!state.ums_here) $("derby-hint").hidden = !direct;
  $("btn-next").textContent = page === "summary" ? "Finish"
    : (page === "source" && serverRole() && !state.admin) ? "Next (as administrator)" : "Next";
  if (page === "imi" && !val("imi-url") && state.ums_here && state.fqdn) $("imi-url").value = `https://${state.fqdn}:8443`;
  fitWindow();
  if (page === "imi" && !val("imi-url") && val("db-host") && source() !== "derby")
    $("imi-url").value = `https://${val("db-host").split("\\")[0]}:8443`;
  if (page === "summary") renderSummary();
}

function layoutTls() {
  const kind = $("tls-kind").value || "pfx";
  document.querySelectorAll("[data-tls]").forEach((el) => el.classList.toggle("hidden", el.dataset.tls !== kind));
}

function layoutRemote() {
  document.querySelectorAll("[data-remote]").forEach((el) => el.classList.toggle("hidden", remoteMode !== "imi"));
}

function renderClients() {
  $("client-list").innerHTML = clients.length ? clients.map((c) => `
    <div class="client-row"><span><b>${esc(c.name)}</b> <span class="badge">${c.mode === "imi" ? "own UMS account" : "full"}</span>${c.until ? ` <span class="badge">${c.expired ? "ended " : "until "}${esc(c.until)}</span>` : ""}${c.isNew ? ' <span class="badge">new</span>' : ""}</span>
      <fluent-button appearance="subtle" data-remove="${esc(c.name)}">Remove</fluent-button></div>`).join("")
    : '<p class="muted small">No client yet.</p>';
  $("client-list").querySelectorAll("[data-remove]").forEach((b) => {
    b.onclick = async () => { clients = (await api().client_remove(b.dataset.remove)).clients; renderClients(); };
  });
}

function layoutDatabase() {
  const src = source();
  document.querySelectorAll("[data-only]").forEach((el) => el.classList.toggle("hidden", el.dataset.only !== src));
  document.querySelectorAll("[data-hide]").forEach((el) => el.classList.toggle("hidden", el.dataset.hide === src));
  const needDriver = src === "mssql" && !state.odbc;
  $("odbc-card").hidden = !needDriver;
  for (const id of ["btn-test-db", "btn-create-login"]) $(id).disabled = needDriver;
  const server = serverRole();
  document.querySelectorAll("[data-not-server]").forEach((el) => el.classList.toggle("hidden", server || el.dataset.only !== src && !!el.dataset.only));
  if (server) $("db-windows").checked = false;
  const windows = src === "mssql" && checked("db-windows");
  document.querySelectorAll("[data-login]").forEach((el) => el.classList.toggle("hidden", windows));
  const stored = (state.stored.IGEL_MCP_DB_PASSWORD || state.pendingDbPassword) && !newPw && !windows;
  document.querySelectorAll("[data-pw]").forEach((el) => el.classList.toggle("hidden", windows || stored));
  document.querySelectorAll("[data-stored]").forEach((el) => { el.hidden = !stored; });
  $("db-stored-text").textContent = `${val("db-user") || "mcp_reader"}: password in ${state.store_kind}`;
  const locked = server && !dbUnlocked && !dbManual;
  for (const id of ["db-host", "db-port", "db-name", "db-schema"]) {
    if (locked) $(id).setAttribute("readonly", ""); else $(id).removeAttribute("readonly");
  }
  $("db-trust").disabled = locked;
  $("db-locked").hidden = !locked;
}

function serverArgs() {
  const [v, s] = collect();
  return [v, s, val("http-port") || "8765", val("http-name"), val("fw-remote")];
}

async function renderSummary() {
  if (serverRole()) {
    const r = await api().server_summary(...serverArgs());
    $("summary").textContent = r.lines.join("\n");
    return;
  }
  const [v, s] = collect();
  const r = await api().summary(v, s, val("settings-path"), chosenApps());
  $("summary").textContent = r.lines.join("\n");
}

function validate(page) {
  const [v, s] = collect();
  const stored = (k) => s[k] || state.stored[k] || (k === "IGEL_MCP_DB_PASSWORD" && state.pendingDbPassword);
  if (page === "database") {
    if (source() !== "derby" && !v.IGEL_MCP_DB_HOST) return "Enter the database server.";
    if (source() !== "derby" && !v.IGEL_MCP_DB_NAME) return "Enter the UMS database name.";
    if ("IGEL_MCP_DB_USER" in v && !stored("IGEL_MCP_DB_PASSWORD")) return "Enter the password of the read-only login, or create the login first.";
  }
  if (page === "remote") {
    if (!(v.IGEL_MCP_CONNECT_URL || "").startsWith("https://")) return "Enter the server address, starting with https://, or open the client file.";
    if (!s.IGEL_MCP_CONNECT_TOKEN && !state.pendingToken && !state.stored.IGEL_MCP_CONNECT_TOKEN) return "Enter the token or open the client file.";
    if (remoteMode === "imi" && (!v.IGEL_MCP_CONNECT_UMS_USER || !(s.IGEL_MCP_CONNECT_UMS_PASSWORD || state.stored.IGEL_MCP_CONNECT_UMS_PASSWORD)))
      return "This token needs your own UMS account and its password.";
  }
  if (page === "database" && source() === "mssql" && !state.odbc) return "Install the ODBC driver first, then Test connection.";
  if (page === "database" && !dbOk) return "Click Test connection, Next needs a working connection.";
  if (page === "imi" && !imiOk) return "Click Test IMI, Next needs a working IMI login.";
  if (page === "tls" && !tlsReady && ($("tls-kind").value || "pfx") !== "keep") return "Load the PFX file or make a self-signed certificate.";
  if (page === "tls" && !val("http-name")) return "Enter the address the clients use, a name from the certificate.";
  if (page === "clients" && !clients.length) return "Add at least one client.";
  if (page === "imi") {
    if (!(v.IGEL_MCP_IMI_URL || "").startsWith("https://")) return "Enter the IMI address, starting with https://";
    if (!v.IGEL_MCP_IMI_USER || !stored("IGEL_MCP_IMI_PASSWORD")) return "Enter the UMS account and its password.";
  }
  if (page === "apps") {
    const missing = state.apps.find((a) => checked("app-on-" + a.id) && !val("app-path-" + a.id));
    if (missing) return `Choose the ${missing.name} config file, or switch it off.`;
  }
  if (page === "source" && !checked("accept-risk")) return "Tick the box under Use at your own risk to go on.";
  if (page === "source" && !state.ums_here && !$("access").value) return "access";
  return "";
}

async function next() {
  const page = pages()[index];
  const problem = validate(page);
  if (page === "summary") return finish();
  const statusId = { database: "db-status", imi: "imi-status", remote: "remote-status", tls: "tls-status",
    clients: "clients-status", network: "network-status" }[page] || null;
  if (problem === "access") { $("access-missing").hidden = false; $("access-card").scrollIntoView({ block: "nearest", behavior: "smooth" }); return; }
  if (problem && page === "source") { $("risk").classList.add("attention"); $("risk").scrollIntoView({ block: "nearest", behavior: "smooth" }); return; }
  if (page === "source" && serverRole() && !state.admin) {
    const r = await api().relaunch_admin();
    if (!r.ok) alert(r.message);
    return;
  }
  if (problem) { if (statusId) setStatus(statusId, "error", problem); else alert(problem); return; }
  if (page === "network") {
    const r = await api().check_network(val("http-port") || "8765", val("fw-remote"));
    if (!r.ok) return setStatus("network-status", "error", r.message);
  }
  index += 1;
  show();
}

function heading(title, sub) { $("title").textContent = title; $("subtitle").textContent = sub; }

function showResult(r, okText) {
  $("progress").hidden = true;
  $("btn-next").disabled = false;
  $("btn-back").disabled = false;
  if (r.ok) {
    heading("Done", "igel-mcp is set up.");
    $("summary").textContent = okText + r.lines.join("\n") + "\n\nLog: " + (r.log || "");
    $("btn-next").textContent = "Close";
    $("btn-next").onclick = () => api().close();
    $("btn-back").disabled = true;
    $("btn-cancel").hidden = true;
  } else {
    heading("Not finished", "Fix the problem below, then Try again, or go Back. Steps that worked stay done. Cancel closes without more changes.");
    $("btn-next").textContent = "Try again";
    $("summary").textContent = r.lines.join("\n") + "\n\nLog: " + (r.log || "");
  }
}

function startProgress(steps) {
  heading("Setting up igel-mcp", "This takes up to a minute, keep the window open.");
  $("btn-next").disabled = true;
  $("btn-back").disabled = true;
  $("summary").textContent = "";
  $("progress").hidden = false;
  $("progress-steps").innerHTML = steps.map((t, i) => `<li id="pstep-${i + 1}">${esc(t)}</li>`).join("");
  progress(0, steps[0]);
}

/* called from Python while Finish runs */
window.progress = (n, text) => {
  const items = [...$("progress-steps").children];
  items.forEach((li, i) => { li.className = i + 1 < n ? "done" : i + 1 === n ? "now" : ""; });
  $("progress-fill").style.width = Math.round((Math.max(n - 1, 0) / items.length) * 100) + "%";
};

async function finish() {
  if (serverRole()) return finishServer();
  const [v, s] = collect();
  const apps = chosenApps();
  startProgress(["Settings file", "Passwords to the secret store", "AI apps"]);
  const r = await api().finish(v, s, val("settings-path"), apps);
  showResult(r, Object.keys(apps).length
    ? "Restart the AI apps you picked so they load igel-mcp (Claude Desktop: tray icon > Quit, then start it again).\n\n" : "");
}

async function finishServer() {
  startProgress(state.server_steps);
  const r = await api().server_finish(...serverArgs());
  showResult(r, "The admin PCs connect with their client files: run Configure igel-mcp there and choose An igel-mcp server.\n\n");
}

async function run(statusId, fn) {
  setStatus(statusId, "busy", "Working...");
  try {
    const r = await fn();
    setStatus(statusId, r.ok ? "ok" : "error", r.message);
    return r;
  } catch (e) {
    setStatus(statusId, "error", String(e));
    return { ok: false };
  }
}

function wire() {
  $("btn-next").onclick = next;
  $("btn-back").onclick = () => { index -= 1; show(); };
  $("btn-cancel").onclick = () => api().close();
  $("source").addEventListener("change", show);
  $("access").addEventListener("change", () => { $("access-missing").hidden = true; show(); });
  $("role").addEventListener("change", async () => {
    show();
    if (serverRole() && state.admin) prefillFromUms();
  });
  $("btn-elevate").onclick = async () => {
    const r = await api().relaunch_admin();
    if (!r.ok) setStatus("admin-status", "error", r.message);
  };
  $("tls-kind").addEventListener("change", layoutTls);
  $("btn-pfx-browse").onclick = async () => { const p = await api().browse("pfx", val("pfx-path")); if (p) $("pfx-path").value = p; };
  const tlsDone = (r) => {
    if (!r.ok) return setStatus("tls-status", "error", r.message);
    tlsReady = true;
    $("tls-info").textContent = r.summary;
    if (!val("http-name") && r.names.length) $("http-name").value = r.names[0];
    setStatus("tls-status", "ok", r.message);
  };
  $("btn-pfx-load").onclick = async () => {
    const r = await api().tls_pfx(val("pfx-path"), $("pfx-password").value || "");
    $("pfx-password").value = "";
    tlsDone(r);
  };
  $("btn-self-make").onclick = async () => tlsDone(await api().tls_self_signed(val("self-names")));
  let lastClient = "";
  $("btn-client-add").onclick = async () => {
    const r = await api().client_add(val("client-name"), checked("client-imi"), val("http-name"), val("http-port") || "8765", val("client-days"));
    if (!r.ok) return setStatus("clients-status", "error", r.message);
    clients = r.clients;
    renderClients();
    lastClient = val("client-name");
    $("client-name").value = "";
    $("client-days").value = "";
    $("client-dlg-name").textContent = lastClient;
    $("client-token").hidden = true;
    $("client-pass-box").hidden = true;
    $("client-pass").textContent = "";
    setStatus("clients-status", "ok", r.message);
    $("dlg-client").show();
  };
  $("btn-client-token").onclick = async () => {
    $("client-token").textContent = (await api().client_token(lastClient)).text;
    $("client-token").hidden = false;
  };
  $("btn-client-save").onclick = async () => {
    const r = await api().client_save(lastClient);
    if (r.ok) {
      setStatus("clients-status", "ok", r.message);
      // the passphrase is shown once, in the dialog, which stays open until Close
      $("client-pass").textContent = r.passphrase;
      $("client-pass-box").hidden = false;
      $("client-pass-status").textContent = "";
      $("client-token").hidden = true;      // one secret on screen at a time
    }
  };
  $("btn-client-pass-copy").onclick = async () => {
    const r = await api().copy_passphrase();
    $("client-pass-status").textContent = r.message;
  };
  $("btn-configured-close").onclick = () => api().close();
  $("btn-show-settings").onclick = async () => {
    const box = $("settings-preview");
    if (!box.hidden) { box.hidden = true; return; }
    const [v] = collect();
    box.textContent = (await api().settings_preview(v, val("settings-path"))).text;
    box.hidden = false;
    fitWindow();
  };
  $("settings-path").addEventListener("change", () => { $("settings-preview").hidden = true; });
  $("btn-remove-apps").onclick = () => $("dlg-remove").show();
  $("btn-remove-no").onclick = () => $("dlg-remove").hide();
  $("btn-remove-yes").onclick = async () => {
    $("dlg-remove").hide();
    const r = await run("apps-status", () => api().remove_apps(allApps()));
    if (r.ok) {
      /* Finish adds igel-mcp to every app that is switched on: after a removal
         none may stay on, or Finish would put the entry straight back */
      for (const a of state.apps) {
        $("app-on-" + a.id).checked = false;
        const card = $("app-" + a.id);
        if (card) card.classList.add("off");
      }
    }
  };
  $("btn-client-close").onclick = () => $("dlg-client").hide();
  $("btn-create-derby").onclick = () => { setStatus("derby-status", "", ""); $("dlg-derby").show(); };
  $("btn-derby-close").onclick = () => $("dlg-derby").hide();
  $("btn-derby-go").onclick = async () => {
    const r = await run("derby-status", () => api().create_derby_user($("rmlogin-password").value || ""));
    $("rmlogin-password").value = "";
    if (r.ok) {
      state.pendingDbPassword = true;
      $("db-user").value = "mcp_reader";
      $("db-password").value = "";
      layoutDatabase();
      setStatus("db-status", "ok", r.message);
      setTimeout(() => $("dlg-derby").hide(), 1200);
    }
  };
  $("btn-remote-import").onclick = async () => {
    const r = await api().remote_import($("remote-pass").value || "", false);
    await importDone(r);
  };
  $("btn-remote-other").onclick = async () => importDone(await api().remote_import($("remote-pass").value || "", true));
  const importDone = async (r) => {
    if (!r.ok) {
      if (r.message) setStatus("remote-status", "error", r.message);
      if (r.need_passphrase) $("remote-pass").focus();
      return;
    }
    $("remote-pass").value = "";
    $("remote-url").value = r.url;
    $("remote-token").value = "";
    $("remote-token").placeholder = "from the client file";
    state.pendingToken = true;
    remoteMode = r.mode;
    $("remote-ca").textContent = r.ca ? "from the client file (saved at Finish)" : "not needed";
    layoutRemote();
    setStatus("remote-status", "ok", r.message);
  };
  $("btn-remote-test").onclick = () => { const [v, s] = collect(); run("remote-status", () => api().remote_test(v, s)); };
  $("use-imi").addEventListener("change", show);
  $("db-windows").addEventListener("change", layoutDatabase);

  $("btn-test-db").onclick = async () => { const [v, s] = collect(); dbOk = !!(await run("db-status", () => api().test_database(v, s))).ok; };
  $("btn-test-imi").onclick = async () => { const [v, s] = collect(); imiOk = !!(await run("imi-status", () => api().test_imi(v, s))).ok; };
  for (const id of ["db-host", "db-port", "db-name", "db-schema", "db-user", "db-password", "db-windows", "db-trust", "source"])
    $(id).addEventListener("change", () => { dbOk = false; });
  for (const id of ["imi-url", "imi-user", "imi-password"]) $(id).addEventListener("change", () => { imiOk = false; });
  $("odbc-version").textContent = state.odbc_version || "18";
  $("odbc-terms").onclick = (e) => { e.preventDefault(); api().open_url("https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server"); };
  window.odbcProgress = (text) => setStatus("odbc-status", "busy", text + "...");
  $("btn-odbc").onclick = async () => {
    $("btn-odbc").disabled = true;
    const r = await run("odbc-status", () => api().install_odbc());
    $("btn-odbc").disabled = false;
    if (r.installed) {
      state.odbc = true;
      layoutDatabase();
      setStatus("db-status", "ok", r.message);
      if (serverRole() && (state.stored.IGEL_MCP_DB_PASSWORD || state.pendingDbPassword)) $("btn-test-db").click();
    }
  };
  $("btn-db-unlock").onclick = (e) => { e.preventDefault(); dbUnlocked = true; dbOk = false; layoutDatabase(); };
  $("btn-db-newpw").onclick = () => { newPw = true; dbOk = false; layoutDatabase(); };
  let loginConfirmed = false;

  $("btn-create-login").onclick = () => {
    setStatus("login-status", "", "");
    loginConfirmed = false;
    $("btn-login-go").textContent = "Create";
    $("login-name").textContent = state.db_login || "mcp_reader";
    $("login-store").textContent = state.store_kind || "the secret store";
    $("dlg-login").show();
  };
  $("btn-login-close").onclick = () => $("dlg-login").hide();
  $("btn-login-go").onclick = async () => {
    const [v] = collect();
    const user = checked("admin-windows") ? "" : val("admin-user");
    const r = await run("login-status", () => api().create_login(v, user, $("admin-password").value || "", loginConfirmed));
    if (r.exists) {
      /* this PC's login exists already: a second click renews its password */
      loginConfirmed = true;
      $("btn-login-go").textContent = "Renew password";
      setStatus("login-status", "error", r.message);
      return;
    }
    $("admin-password").value = "";
    if (r.ok) {
      state.pendingDbPassword = true;
      newPw = false;
      $("db-user").value = r.login || "mcp_reader";
      $("db-password").value = "";
      layoutDatabase();
      setStatus("db-status", "ok", r.message);
      setTimeout(() => $("dlg-login").hide(), 1200);
      $("btn-test-db").click();          /* prove it right away */
    }
  };

  $("btn-script").onclick = async () => {
    const r = await api().script(source(), val("db-schema"));
    $("script-text").textContent = r.text || r.message;
    $("dlg-script").show();
  };
  $("btn-script-close").onclick = () => $("dlg-script").hide();
  $("btn-script-save").onclick = () => api().save_script($("script-text").textContent, source());

  $("btn-cert").onclick = async () => {
    setStatus("imi-status", "busy", "Reading the certificate...");
    const r = await api().fetch_certificate(val("imi-url"));
    if (!r.ok) return setStatus("imi-status", "error", r.message);
    if (!r.name_ok) {
      /* the address must use a name from the certificate, offer the right one */
      const u = new URL(val("imi-url"));
      const good = r.names.find((n) => !/^[\d.:]+$/.test(n)) || r.names[0];
      setStatus("imi-status", "error", `The certificate is issued for ${r.names.join(", ")}, not for ${u.hostname}. `);
      const b = document.createElement("fluent-button");
      b.textContent = "Use " + good;
      b.onclick = () => { u.hostname = good; $("imi-url").value = u.toString().replace(/\/$/, ""); setStatus("imi-status", "", ""); $("btn-cert").click(); };
      $("imi-status").appendChild(b);
      return;
    }
    if (r.trusted_already) {
      certPending = false;
      $("imi-ca").textContent = "trusted by this machine already";
      return setStatus("imi-status", "ok", "The certificate is trusted by this machine already, nothing to do.");
    }
    $("cert-subject").textContent = r.subject;
    $("cert-issuer").textContent = r.issuer;
    $("cert-until").textContent = r.not_after;
    $("cert-sha").textContent = r.sha256;
    setStatus("imi-status", "", "");
    $("dlg-cert").show();
  };
  $("btn-cert-yes").onclick = async () => {
    const r = await api().trust_certificate(true, val("settings-path"));
    certPending = true;
    $("imi-ca").textContent = r.path + " (saved at Finish)";
    $("dlg-cert").hide();
    setStatus("imi-status", "ok", "Certificate accepted. Test the IMI now.");
  };
  $("btn-cert-no").onclick = async () => {
    await api().trust_certificate(false, "");
    $("dlg-cert").hide();
    setStatus("imi-status", "error", "Certificate not accepted.");
  };

  $("btn-browse-settings").onclick = async () => { const p = await api().browse("env", val("settings-path")); if (p) $("settings-path").value = p; };
}

function fill() {
  const v = state.values;
  document.documentElement.classList.toggle("dark", !!state.dark);
  if (window.fluentSetTheme) window.fluentSetTheme(!!state.dark);
  brand(!!state.dark);
  $("version").textContent = "Version " + state.version;
  $("source").value = state.source;
  $("use-imi").checked = !!v.IGEL_MCP_IMI_URL;
  $("db-host").value = v.IGEL_MCP_DB_HOST || "";
  $("db-port").value = v.IGEL_MCP_DB_PORT || "";
  $("db-name").value = v.IGEL_MCP_DB_NAME || "umsdb";
  $("db-schema").value = v.IGEL_MCP_DB_SCHEMA || "rmlogin";
  $("db-user").value = v.IGEL_MCP_DB_USER || "mcp_reader";
  $("db-windows").checked = v.IGEL_MCP_DB_AUTH === "windows";
  $("db-trust").checked = (v.IGEL_MCP_DB_TRUST_SERVER_CERT || "").toLowerCase() === "true";
  $("imi-url").value = v.IGEL_MCP_IMI_URL || "";
  $("imi-user").value = v.IGEL_MCP_IMI_USER || "mcp-readonly";
  if (v.IGEL_MCP_IMI_CA_FILE) $("imi-ca").textContent = v.IGEL_MCP_IMI_CA_FILE;
  $("imi-password").placeholder = state.stored.IGEL_MCP_IMI_PASSWORD ? "stored, leave empty to keep it" : "";
  renderApps();
  $("accept-risk").addEventListener("change", () => $("risk").classList.toggle("attention", !checked("accept-risk")));
  $("settings-path").value = state.settings_path;
  if (state.settings_from) {
    $("settings-move").textContent = "Your settings are read from " + state.settings_from
      + ". Finish writes them to the file above and removes the old one, unless an AI app you leave out still uses it.";
    $("settings-move").hidden = false;
  }
  $("store-warning").hidden = !!state.store_name;
  /* a PC that is set up keeps its path, a client file decides, a new PC has to choose */
  if (v.IGEL_MCP_CONNECT_URL || state.open_file) $("access").value = "remote";
  else if (state.configured) $("access").value = "direct";
  $("login-history").checked = !!state.login_history;
  /* a PC that is set up: say so first, an update needs no second run of the wizard */
  if (state.configured_as && !state.open_file && !(state.accepted && state.admin)) {
    $("configured-what").textContent = state.configured_as;
    /* a client PC without an AI app entry is not done: say so instead of offering Close */
    const needsApp = !state.ums_here && !(state.registered_apps || []).length;
    $("configured-ok").hidden = needsApp;
    $("configured-no-app").hidden = !needsApp;
    $("configured-apps").textContent = (state.registered_apps || []).join(", ") || "the igel-mcp service";
    $("configured-card").hidden = false;
  }
  if (state.open_file) {
    $("open-file-name").textContent = state.open_file;
    $("btn-remote-import").textContent = "Import " + state.open_file;
    $("btn-remote-other").hidden = false;
  }
  if (state.ums_here) {
    $("role").value = state.role === "server" || state.service_exists ? "server" : "local";
    $("role-card").hidden = false;
  }
  if (state.accepted) $("accept-risk").checked = true;
  if (v.IGEL_MCP_CONNECT_URL) {
    $("remote-url").value = v.IGEL_MCP_CONNECT_URL;
    $("remote-ums-user").value = v.IGEL_MCP_CONNECT_UMS_USER || "";
    remoteMode = v.IGEL_MCP_CONNECT_UMS_USER ? "imi" : "full";
    if (state.stored.IGEL_MCP_CONNECT_TOKEN) $("remote-token").placeholder = "stored, leave empty to keep it";
    if (v.IGEL_MCP_CONNECT_CA_FILE) $("remote-ca").textContent = v.IGEL_MCP_CONNECT_CA_FILE;
  }
  if (state.server) {
    clients = state.server.clients;
    renderClients();
    $("http-port").value = state.server.port || "";
    $("http-name").value = state.server.name || "";
    $("fw-remote").value = state.server.remote || "";
    if (state.server.cert) {
      tlsReady = true;
      $("tls-info").textContent = state.server.cert;
      $("tls-kind").value = "keep";
    } else {
      $("tls-keep-field").hidden = true;
      $("tls-kind").value = "pfx";
    }
  }
  if (serverRole() && state.admin) prefillFromUms();
  if (!state.ums_here) {
    $("derby-field").querySelector("fluent-radio").disabled = true;
  } else {
    $("derby-hint").hidden = true;
  }
}

/* Fluent's brand colour tokens set to the EUC Insights blue. Inline styles on
   <html> win over the theme sheet that fluentSetTheme adds. */
function brand(dark) {
  const c = dark
    ? { bg: "#5aa9ff", hover: "#8cc4ff", pressed: "#3d8fe6", fg: "#5aa9ff", on: "#0b1a2e" }
    : { bg: "#0056b2", hover: "#003c82", pressed: "#002f66", fg: "#0056b2", on: "#ffffff" };
  const set = (k, v) => document.documentElement.style.setProperty("--" + k, v);
  for (const k of ["colorBrandBackground", "colorCompoundBrandBackground", "colorBrandBackgroundSelected"]) set(k, c.bg);
  for (const k of ["colorBrandBackgroundHover", "colorCompoundBrandBackgroundHover"]) set(k, c.hover);
  for (const k of ["colorBrandBackgroundPressed", "colorCompoundBrandBackgroundPressed"]) set(k, c.pressed);
  for (const k of ["colorBrandForeground1", "colorCompoundBrandForeground1", "colorBrandForegroundLink",
                   "colorBrandStroke1", "colorCompoundBrandStroke", "colorStrokeFocus2"]) set(k, c.fg);
  set("colorNeutralForegroundOnBrand", c.on);
}

async function prefillFromUms() {
  const r = await api().datasource();
  if (!r.ok) { dbManual = true; show(); return setStatus("db-status", "error", r.message); }
  const v = r.values;
  $("source").value = v.IGEL_MCP_DB_TYPE;
  if (v.IGEL_MCP_DB_HOST) $("db-host").value = v.IGEL_MCP_DB_HOST;
  $("db-port").value = v.IGEL_MCP_DB_PORT || "";
  if (v.IGEL_MCP_DB_NAME) $("db-name").value = v.IGEL_MCP_DB_NAME;
  if (v.IGEL_MCP_DB_SCHEMA) $("db-schema").value = v.IGEL_MCP_DB_SCHEMA;
  $("db-trust").checked = v.IGEL_MCP_DB_TRUST_SERVER_CERT === "true";
  setStatus("db-status", "ok", "Database values taken from the UMS (umsadmin-cli): " + SOURCE_NAME[v.IGEL_MCP_DB_TYPE]);
  show();
}

function esc(t) { return String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

function renderApps() {
  $("apps").innerHTML = state.apps.map((a) => `
    <div class="card aiapp" id="app-${a.id}">
      <div class="row">
        <div><div class="card-title">${esc(a.name)}${a.detected ? ' <span class="badge">found</span>' : ""}</div>
          <div class="muted small">${esc(a.note)}</div></div>
        <fluent-switch id="app-on-${a.id}"></fluent-switch>
      </div>
      <div class="app-detail">
        <div class="with-button"><fluent-text-input id="app-path-${a.id}"></fluent-text-input>
          <fluent-button id="app-browse-${a.id}">Browse...</fluent-button>
          <fluent-button id="app-show-${a.id}" appearance="subtle">Show entry</fluent-button></div>
        <pre id="app-entry-${a.id}" class="entry" hidden></pre>
      </div>
    </div>`).join("");
  for (const a of state.apps) {
    const on = $("app-on-" + a.id);
    on.checked = !!a.detected;
    $("app-path-" + a.id).value = a.path;
    const sync = () => $("app-" + a.id).classList.toggle("off", !checked("app-on-" + a.id));
    on.addEventListener("change", sync);
    sync();
    $("app-browse-" + a.id).onclick = async () => {
      const p = await api().browse(a.kind, val("app-path-" + a.id));
      if (p) $("app-path-" + a.id).value = p;
    };
    $("app-show-" + a.id).onclick = async () => {
      const box = $("app-entry-" + a.id);
      if (!box.hidden) { box.hidden = true; return; }
      const r = await api().entry(a.id, val("settings-path"), source() === "remote");
      box.textContent = r.text;
      box.hidden = false;
    };
  }
}

function allApps() {
  const out = {};
  for (const a of state.apps) if (val("app-path-" + a.id)) out[a.id] = val("app-path-" + a.id);
  return out;
}

function chosenApps() {
  const out = {};
  for (const a of state.apps) if (checked("app-on-" + a.id)) out[a.id] = val("app-path-" + a.id);
  return out;
}

/* a failed call into Python must never end silently: show it on the page */
window.addEventListener("unhandledrejection", (e) => {
  const page = pages()[index] || "";
  const id = { database: "db-status", imi: "imi-status", remote: "remote-status", tls: "tls-status",
    clients: "clients-status", network: "network-status" }[page];
  const msg = "Something went wrong: " + ((e.reason && (e.reason.message || e.reason)) || "unknown error");
  if (id) setStatus(id, "error", msg); else alert(msg);
});

async function start() {
  state = await api().state();
  fill();
  wire();
  if (state.accepted && serverRole() && state.admin) index = 1;   /* restarted as administrator */
  show();
}

/* grow the window to its content, up to the screen height. Measured after the
   components and fonts have rendered, else the page looks shorter than it is */
function fitWindow() {
  if (!window.pywebview) return;
  const measure = () => {
    const c = document.querySelector(".content");
    const extra = c.scrollHeight - c.clientHeight;
    const max = (screen.availHeight || 900) - 20;
    if (extra > 0 && window.outerHeight < max) api().fit(window.outerWidth, Math.min(window.outerHeight + extra + 16, max));
  };
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => setTimeout(measure, 250));
}

if (window.pywebview && window.pywebview.api) start();
else if (window.mockApi) window.addEventListener("load", start);
else window.addEventListener("pywebviewready", start);
