/* Search for igel-mcp.com: landing page and docs pages.
   build_docs.py writes search.json and copies this file next to it. One entry per section:
   p page title, h heading, w where it is (shown under the hit), u address from the site root, c text.
   The pages carry only the button, hidden until this script runs. No third-party code, no request
   other than search.json from this site, and that one only when the search is opened. */
(function () {
  "use strict";
  var trigger = document.getElementById("search-open");
  if (!trigger || !window.HTMLDialogElement || !document.currentScript) return;
  var base = new URL(".", document.currentScript.src);

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text) node.textContent = text;
    return node;
  }

  var dlg = el("dialog", { id: "search", "aria-label": "Search" });
  var form = el("form", { method: "dialog" });
  var input = el("input", { id: "search-input", type: "search", placeholder: "Search the site",
    "aria-label": "Search the site", autocomplete: "off", spellcheck: "false" });
  var out = el("div", { id: "search-results", "aria-live": "polite" });
  form.appendChild(input);
  form.appendChild(el("button", { type: "submit" }, "Close"));
  dlg.appendChild(form);
  dlg.appendChild(out);
  document.body.appendChild(dlg);

  var index = null;
  function load() {
    if (!index) {
      index = fetch(new URL("search.json", base)).then(function (r) {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      });
    }
    return index;
  }
  function note(text) { out.textContent = ""; out.appendChild(el("p", {}, text)); }
  function open() {
    if (dlg.open) return;
    dlg.showModal();
    input.select();
    load().then(run).catch(function () { index = null; note("The search index could not be loaded."); });
  }

  function run() {
    var words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) { out.textContent = ""; return; }
    load().then(function (entries) {
      var hits = entries.map(function (e) {
        var fields = [[e.h || e.p, 10], [e.p, 6], [e.c, 1]].map(function (f) { return [String(f[0]).toLowerCase(), f[1]]; });
        var score = 0;
        var all = words.every(function (w) {
          var s = 0;
          fields.forEach(function (f) { if (f[0].indexOf(w) >= 0) s += f[1]; });
          score += s;
          return s > 0;
        });
        if (all && fields[0][0].indexOf(words.join(" ")) === 0) score += 8;   /* a title that starts with the query comes first */
        return { e: e, score: all ? score : 0 };
      }).filter(function (h) { return h.score; }).sort(function (a, b) { return b.score - a.score; }).slice(0, 12);
      if (!hits.length) { note("Nothing found."); return; }
      out.textContent = "";
      hits.forEach(function (h) {
        var e = h.e, a = el("a", { href: new URL(e.u, base).href });
        a.appendChild(el("strong", {}, e.h || e.p));
        if (e.w) a.appendChild(el("em", {}, e.w));
        var at = e.c.toLowerCase().indexOf(words[0]), from = Math.max(0, at - 50);
        var cut = e.c.slice(from, from + 150).trim();
        if (cut) a.appendChild(el("span", {}, (from ? "... " : "") + cut + (from + 150 < e.c.length ? " ..." : "")));
        a.addEventListener("click", function () { dlg.close(); });
        out.appendChild(a);
      });
    });
  }

  trigger.hidden = false;
  trigger.addEventListener("click", open);
  input.addEventListener("input", run);
  input.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") { ev.preventDefault(); dlg.close(); return; }   /* a search field would only clear itself first */
    if (ev.key !== "Enter") return;
    ev.preventDefault();
    var first = out.querySelector("a");
    if (first) first.click();
  });
  dlg.addEventListener("click", function (ev) { if (ev.target === dlg) dlg.close(); });
  document.addEventListener("keydown", function (ev) {
    if (dlg.open || /^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName)) return;
    if (ev.key === "/" || (ev.key === "k" && (ev.ctrlKey || ev.metaKey))) { ev.preventDefault(); open(); }
  });
})();
