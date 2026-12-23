# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py==4.2.0", "mdurl==0.1.2", "pygments==2.21.0"]
# ///
"""Builds the docs pages of igel-mcp.com from the Markdown in this repository.

The pages under docs/, the changelog and the license section of the README are
rendered the way GitHub renders them (note blocks, tables, heading anchors) into
the design of the landing page. The Markdown files stay plain: they also ship in
the Windows package and are read on GitHub.

The build fails when a link between these files, a section anchor or a picture
does not resolve, so a broken link is caught before it is published.

Run from the repository root:
    uv run website/build_docs.py --out _site      build into _site/docs
    uv run website/build_docs.py --check          only check links and anchors

It also writes the search index (search.json, one entry per section of the docs
pages and of the landing page) and copies search.js and menu.js next to it.
"""
from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

REPO_URL = "https://github.com/rmagasi/igel-mcp"
SITE_URL = "https://igel-mcp.com"
NOT_AFFILIATED = (
    "Not affiliated with or endorsed by IGEL Technology GmbH. IGEL is a trademark of IGEL Technology GmbH. "
    "Claude, ChatGPT, GitHub Copilot and Gemini are trademarks of their owners."
)

#: groups of pages in menu order: (slug, source file, menu title, one line for the overview and the search snippet)
NAV = [
    ("Start here", [
        ("get-started", "docs/get-started.md", "Get started", "Which setup fits, the prerequisites, the quick start with the setup wizard"),
        ("install", "docs/install.md", "Install", "setup.exe, MSI, ZIP, with Python, and how to uninstall"),
        ("server-mode", "docs/server-mode.md", "Server mode", "igel-mcp on the UMS server, with the setup wizard and by hand"),
    ]),
    ("Use it", [
        ("tools", "docs/tools.md", "Tools and example questions", "What you can ask, every tool, the skill for Claude"),
        ("safety", "docs/safety.md", "Safety and your data", "How read-only is enforced, and what the AI app sends to its provider"),
        ("ai-apps", "docs/ai-apps.md", "Connect AI apps", "The entry for Claude Desktop, ChatGPT, GitHub Copilot and Gemini CLI"),
    ]),
    ("Reference", [
        ("setup-by-hand", "docs/setup-by-hand.md", "Setup by hand", "Every step without the wizard: SQL Server, PostgreSQL, the embedded database, the IMI, Linux"),
        ("configuration", "docs/configuration.md", "Configuration", "Every setting of the env file"),
        ("troubleshooting", "docs/troubleshooting.md", "Troubleshooting", "Messages you may see and what to do"),
        ("tested-with", "docs/tested-with.md", "Tested with", "The versions igel-mcp was tested with, and what was not tested"),
        ("ums-schema-map", "docs/schema-map-ums-12.15.100.md", "UMS database schema map", "The UMS tables the database tools read"),
    ]),
    ("Project", [
        ("changelog", "CHANGELOG.md", "Changelog", "What changed in each version"),
        ("code-signing-policy", "docs/code-signing-policy.md", "Code signing policy", "The Windows files are not signed yet: how to check a download"),
        ("install-terms", "docs/install-terms.md", "Install terms", "What the installer and the setup wizard download and accept on your behalf"),
        ("license-and-disclaimer", "README.md#License and disclaimer", "License and disclaimer", "Apache License 2.0, and the terms of use at your own risk"),
    ]),
]
PAGES = [p for _, group in NAV for p in group]
#: the arrow on menu links that leave the site, and the lens of the search button (the same drawings as on robertmagasi.com)
ARROW = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 5h11v11M19 5L6 18"/></svg>'
LENS = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'
#: the menu button on narrow screens: three lines, a cross while the menu is open
BARS = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path class="bars" d="M4 7h16M4 12h16M4 17h16"/><path class="cross" d="M6 6l12 12M18 6L6 18"/></svg>'
NOTE_LABELS = {"note": "Note", "tip": "Tip", "important": "Important", "warning": "Warning", "caution": "Caution"}
ALERT = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*\n?")


def github_slug(text: str, seen: dict[str, int]) -> str:
    """The id GitHub gives a heading: lower case, punctuation dropped, spaces to hyphens."""
    slug = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return slug if count == 0 else f"{slug}-{count}"


def _highlight(code: str, lang: str, _attrs: str) -> str:
    """Colour a code block. markdown-it keeps a result that starts with "<pre" as it is and
    wraps anything else in <pre><code> again, so this returns the whole block."""
    if not lang or lang == "mermaid":
        return ""
    try:
        inner = highlight(code, get_lexer_by_name(lang), HtmlFormatter(nowrap=True))
    except ClassNotFound:
        return ""
    return f"<pre><code>{inner}</code></pre>"


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _Nesting(HTMLParser):
    """Finds the first end tag that does not close the element opened last."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, int]] = []
        self.problem: str | None = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag not in VOID_TAGS:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag: str) -> None:
        if self.problem or tag in VOID_TAGS:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
            return
        last = f"<{self.stack[-1][0]}> from line {self.stack[-1][1]} is still open" if self.stack else "nothing is open"
        self.problem = f"line {self.getpos()[0]}: </{tag}> but {last}"


#: tags inside a word. A link is not one of them: menus put links side by side
INLINE_TAGS = {"abbr", "b", "code", "em", "i", "kbd", "strong", "sub", "sup"}


class _Text(HTMLParser):
    """The readable text of a piece of HTML, for the search index."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skipping: list[str] = []
        self.code = 0   # inside <pre> the colours are spans in the middle of a command

    def _gap(self, tag: str) -> None:
        if tag not in INLINE_TAGS and not (tag == "span" and self.code):
            self.parts.append(" ")

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style", "svg", "button", "video"):
            self.skipping.append(tag)
            return
        self.code += tag == "pre"
        self._gap(tag)

    def handle_endtag(self, tag: str) -> None:
        if self.skipping and self.skipping[-1] == tag:
            self.skipping.pop()
            return
        self._gap(tag)
        self.code -= tag == "pre"

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.parts.append(data)


def plain(fragment: str) -> str:
    """HTML to one line of text. The '#' links next to headings are left out."""
    parser = _Text()
    parser.feed(re.sub(r'\s*<a class="anchor"[^>]*>#</a>', "", fragment))
    parser.close()
    text = " ".join("".join(parser.parts).split())
    return re.sub(r"\( ", "(", re.sub(r" ([.,:;!?)])", r"\1", text))


def page_entries(title: str, url: str, body: str) -> list[dict[str, str]]:
    """One search entry for the top of a docs page and one for each section below a heading."""
    parts = re.split(r'(<h[23] id="[^"]+">.*?</h[23]>)', body, flags=re.DOTALL)
    entries = [{"p": title, "h": "", "w": "Docs", "u": url,
                "c": plain(re.sub(r"<h1[^>]*>.*?</h1>", "", parts[0], flags=re.DOTALL))}]
    for heading, text in zip(parts[1::2], parts[2::2]):
        anchor = re.match(r'<h[23] id="([^"]+)">', heading).group(1)
        entries.append({"p": title, "h": plain(heading), "w": f"Docs, {title}", "u": f"{url}#{anchor}", "c": plain(text)})
    return entries


def landing_entries(page: str) -> list[dict[str, str]]:
    """Search entries for the landing page: the top, and each section that has an id and a heading."""
    main = re.search(r"<main[^>]*>(.*)</main>", page, flags=re.DOTALL)
    if not main:
        return []
    sections = list(re.finditer(r'<section[^>]*\bid="([^"]+)"[^>]*>(.*?)</section>', main.group(1), flags=re.DOTALL))
    top = main.group(1)[: sections[0].start()] if sections else main.group(1)
    title = re.search(r"<h1[^>]*>(.*?)</h1>", top, flags=re.DOTALL)
    entries = [{"p": "Home", "h": plain(title.group(1)) if title else "igel-mcp", "w": "Home", "u": "",
                "c": plain(re.sub(r"<h1[^>]*>.*?</h1>", "", top, flags=re.DOTALL))}]
    for section in sections:
        heading = re.search(r"<h2[^>]*>(.*?)</h2>", section.group(2), flags=re.DOTALL)
        if heading:
            entries.append({"p": "Home", "h": plain(heading.group(1)), "w": "Home", "u": f"#{section.group(1)}",
                            "c": plain(re.sub(r'<p class="eyebrow">.*?</p>', "", section.group(2)).replace(heading.group(0), "", 1))})
    return entries


def nesting_problem(page: str) -> str | None:
    """A stray or missing end tag breaks the page layout from that point on, so the build stops on one."""
    parser = _Nesting()
    parser.feed(page)
    parser.close()
    if parser.problem:
        return parser.problem
    if parser.stack:
        return f"<{parser.stack[-1][0]}> from line {parser.stack[-1][1]} is never closed"
    return None


MD = MarkdownIt("gfm-like", {"html": True, "linkify": False, "highlight": _highlight})


class Source:
    """One Markdown source: its text, its headings and the html anchors in it."""

    def __init__(self, repo: Path, spec: str):
        path, _, section = spec.partition("#")
        self.path = path
        text = (repo / path).read_text(encoding="utf-8")
        if section:
            match = re.search(rf"^## {re.escape(section)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
            if not match:
                raise SystemExit(f"{path}: section '{section}' not found")
            text = f"# {section}\n\n{match.group(1).strip()}\n"
        self.text = text
        self.tokens = MD.parse(text)
        self.anchors: set[str] = set(re.findall(r'<a (?:name|id)="([^"]+)"', text))
        self.title = ""
        seen: dict[str, int] = {}
        for i, tok in enumerate(self.tokens):
            if tok.type == "heading_open":
                plain = "".join(c.content for c in self.tokens[i + 1].children or [] if c.type in ("text", "code_inline"))
                tok.attrSet("id", github_slug(plain, seen))
                self.anchors.add(tok.attrGet("id"))
                if tok.tag == "h1" and not self.title:
                    self.title = plain.strip()


class Builder:
    def __init__(self, repo: Path):
        self.repo = repo
        self.errors: list[str] = []
        self.sources = {slug: Source(repo, spec) for slug, spec, _, _ in PAGES}
        self.by_path = {spec: slug for slug, spec, _, _ in PAGES if "#" not in spec}
        self.readme = Source(repo, "README.md")
        self.images: set[str] = set()
        self.search: list[dict[str, str]] = []

    # -- links -------------------------------------------------------------
    def link(self, slug: str, href: str | None) -> str | None:
        """Where a link in the page `slug` points on the site."""
        if not href or re.match(r"^[a-z][a-z0-9+.-]*:", href):
            return href
        source = self.sources[slug]
        target, _, anchor = href.partition("#")
        if not target:
            if anchor and anchor not in source.anchors:
                self.errors.append(f"{source.path}: no section '#{anchor}' on this page")
            return href
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source.path), target))
        if path.startswith(".."):
            self.errors.append(f"{source.path}: link '{href}' leaves the repository")
            return href
        if path in self.by_path:
            other = self.by_path[path]
            if anchor and anchor not in self.sources[other].anchors:
                self.errors.append(f"{source.path}: '{href}' names a section that {path} does not have")
            return f"../{other}/" + (f"#{anchor}" if anchor else "")
        if path == "README.md":
            if not anchor:
                return "../"
            if anchor == "license-and-disclaimer":
                return "../license-and-disclaimer/"
            if anchor not in self.readme.anchors:
                self.errors.append(f"{source.path}: '{href}' names a section that README.md does not have")
            return f"{REPO_URL}#{anchor}"
        if not (self.repo / path).exists():
            self.errors.append(f"{source.path}: link '{href}' points to '{path}', which does not exist")
            return href
        kind = "tree" if (self.repo / path).is_dir() else "blob"
        return f"{REPO_URL}/{kind}/main/{path}" + (f"#{anchor}" if anchor else "")

    def image(self, slug: str, src: str) -> str:
        if re.match(r"^[a-z][a-z0-9+.-]*:", src):
            return src
        source = self.sources[slug]
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source.path), src))
        if not (self.repo / path).is_file():
            self.errors.append(f"{source.path}: picture '{src}' does not exist")
            return src
        self.images.add(path)
        return f"../img/{posixpath.basename(path)}"

    # -- rendering ---------------------------------------------------------
    def body(self, slug: str) -> tuple[str, list[tuple[str, str]]]:
        source = self.sources[slug]
        tokens = source.tokens
        toc: list[tuple[str, str]] = []
        for i, tok in enumerate(tokens):
            if tok.type == "heading_open" and tok.tag == "h2":
                toc.append((tok.attrGet("id"), "".join(c.content for c in tokens[i + 1].children or [] if c.type in ("text", "code_inline"))))
            if tok.type == "blockquote_open" and i + 2 < len(tokens) and tokens[i + 2].type == "inline":
                match = ALERT.match(tokens[i + 2].content)
                if match:
                    kind = match.group(1).lower()
                    tok.tag = "div"
                    tok.attrSet("class", f"note note-{kind}")
                    tok.meta["label"] = NOTE_LABELS[kind]
                    inline = tokens[i + 2]
                    inline.content = inline.content[match.end():]
                    inline.children = MD.parseInline(inline.content)[0].children
                    depth = 0
                    for later in tokens[i:]:
                        depth += later.type == "blockquote_open"
                        if later.type == "blockquote_close":
                            depth -= 1
                            if depth == 0:
                                later.tag = "div"
                                break
            if tok.type == "inline":
                for child in tok.children or []:
                    if child.type == "link_open":
                        child.attrSet("href", self.link(slug, child.attrGet("href")))
                    if child.type == "image":
                        child.attrSet("src", self.image(slug, child.attrGet("src")))
            if tok.type == "fence" and tok.info.strip() == "mermaid":
                tok.info = ""
                tok.meta["mermaid"] = True
        out = MD.renderer.render(tokens, MD.options, {})
        for kind, label in NOTE_LABELS.items():
            out = out.replace(f'<div class="note note-{kind}">', f'<div class="note note-{kind}"><p class="note-label">{label}</p>')
        out = out.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
        # Every code block, coloured or not, becomes div.code > pre > code.
        out, opened = re.subn(r'<pre><code(?: class="[^"]*")?>', '<div class="code"><pre><code>', out)
        if opened != out.count("</code></pre>"):
            self.errors.append(f"{source.path}: {opened} code blocks open, {out.count('</code></pre>')} close")
        out = out.replace("</code></pre>", "</code></pre></div>")
        out = re.sub(
            r'<(h[23]) id="([^"]+)">(.*?)</\1>',
            r'<\1 id="\2">\3 <a class="anchor" href="#\2" aria-label="Link to this section">#</a></\1>',
            out,
        )
        if any(t.meta.get("mermaid") for t in tokens):
            note = f'<p class="diagram-note">The block above is a diagram. GitHub draws it: <a href="{REPO_URL}/blob/main/{source.path}">open this page on GitHub</a>.</p>'
            out = out.replace("</code></pre></div>\n", "</code></pre></div>\n" + note + "\n", 1) if "erDiagram" in out or "graph " in out or "flowchart" in out else out
        return out, toc

    def page(self, slug: str, title: str, description: str, body: str, toc: list[tuple[str, str]], root: str, here: str) -> str:
        nav = []
        current = ' aria-current="page"'
        for group, pages in NAV:
            items = "".join(
                f'<li><a href="{root}docs/{s}/"{current if s == slug else ""}>{html.escape(t)}</a></li>'
                for s, _, t, _ in pages
            )
            nav.append(f'<p class="nav-group">{html.escape(group)}</p><ul>{items}</ul>')
        toc_html = ""
        if len(toc) > 1:
            links = "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in toc)
            toc_html = f'<aside class="toc" aria-label="On this page"><p>On this page</p><ul>{links}</ul></aside>'
        foot = ""
        if slug:
            order = [s for s, _, _, _ in PAGES]
            i = order.index(slug)
            spec = PAGES[i][1].partition("#")[0]
            nxt = f'<span>Next: <a href="{root}docs/{order[i + 1]}/">{html.escape(PAGES[i + 1][2])}</a></span>' if i + 1 < len(order) else ""
            foot = f'<div class="pagefoot"><a href="{REPO_URL}/blob/main/{spec}">This page on GitHub</a>{nxt}</div>'
        crumbs = ""
        if slug:
            group = next(g for g, pages in NAV if any(s == slug for s, _, _, _ in pages))
            crumbs = f'<p class="crumbs"><a href="{root}docs/">Docs</a> <span class="pill">{html.escape(group)}</span></p>'
        full_title = f"{title} - igel-mcp docs" if slug else "Documentation - igel-mcp"
        nav_html = "".join(nav)
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{SITE_URL}/docs/{here}">
<link rel="icon" href="{root}assets/igel-mcp.svg" type="image/svg+xml">
<meta property="og:site_name" content="igel-mcp">
<meta property="og:title" content="{html.escape(full_title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{SITE_URL}/docs/{here}">
<meta property="og:image" content="{SITE_URL}/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="color-scheme" content="light dark">
<script>
  (function () {{
    var t = null;
    try {{ t = localStorage.getItem("igel-mcp-theme"); }} catch (e) {{}}
    if (t !== "light" && t !== "dark") {{
      t = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }}
    document.documentElement.setAttribute("data-theme", t);
  }})();
</script>
<link rel="stylesheet" href="{root}docs/docs.css">
<script src="{root}search.js" defer></script>
<script src="{root}menu.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="in">
  <a class="brand" href="{root}"><img src="{root}assets/igel-mcp.svg" alt="" width="34" height="34"><span><span class="name">igel-mcp</span><span class="tag">Documentation</span></span></a>
  <nav class="topnav" id="nav" aria-label="Site"><a href="{root}">Home</a><a href="{root}docs/" aria-current="page">Docs</a><a class="ext" href="{REPO_URL}/releases" target="_blank" rel="noopener" aria-label="Download, opens in a new tab">Download{ARROW}</a><a class="ext" href="{REPO_URL}" target="_blank" rel="noopener" aria-label="GitHub, opens in a new tab">GitHub{ARROW}</a></nav>
  <div class="tools">
    <button class="icon" type="button" id="search-open" aria-label="Search" hidden>{LENS}</button>
    <button class="theme" type="button" id="theme" aria-label="Switch to dark mode">Dark mode</button>
    <button class="icon" type="button" id="menu" aria-label="Menu" aria-expanded="false" aria-controls="nav" hidden>{BARS}</button>
  </div>
</div></header>
<div class="shell">
<aside class="side"><details class="menu"><summary>All docs pages</summary></details><nav aria-label="Docs pages">{nav_html}</nav></aside>
<main class="doc" id="main">
{crumbs}{body}
{foot}
</main>
{toc_html}
</div>
<footer><div class="in"><p>{NOT_AFFILIATED}</p></div></footer>
<script>
  (function () {{
    var b = document.getElementById("theme");
    function label() {{
      var to = document.documentElement.getAttribute("data-theme") === "dark" ? "Light mode" : "Dark mode";
      b.textContent = to;
      b.setAttribute("aria-label", "Switch to " + to.toLowerCase());
    }}
    label();
    b.addEventListener("click", function () {{
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {{ localStorage.setItem("igel-mcp-theme", next); }} catch (e) {{}}
      label();
    }});
  }})();
</script>
</body>
</html>
"""

    def overview(self) -> str:
        parts = ["<h1>Documentation</h1>", "<p>igel-mcp is a read-only MCP server for IGEL UMS and IGEL OS 12 devices. New here? Start with <a href=\"get-started/\">Get started</a>.</p>"]
        for group, pages in NAV:
            parts.append(f"<h2>{html.escape(group)}</h2><ul class=\"pagelist\">")
            parts += [f'<li><a href="{s}/">{html.escape(t)}</a><span>{html.escape(d)}</span></li>' for s, _, t, d in pages]
            parts.append("</ul>")
        return "\n".join(parts)

    def build(self, out: Path | None) -> None:
        rendered = {slug: self.body(slug) for slug, _, _, _ in PAGES}
        if self.errors:
            return
        pages = {"index.html": self.page("", "Documentation", "The documentation of igel-mcp, the read-only MCP server for IGEL UMS and IGEL OS 12.", self.overview(), [], "../", "")}
        for slug, _, _, description in PAGES:
            body, toc = rendered[slug]
            pages[f"{slug}/index.html"] = self.page(slug, self.sources[slug].title, description, body, toc, "../../", f"{slug}/")
        for name, text in pages.items():
            problem = nesting_problem(text)
            if problem:
                self.errors.append(f"docs/{name}: broken HTML, {problem}")
        here = Path(__file__).parent
        self.search = landing_entries((here / "index.html").read_text(encoding="utf-8"))
        if len(self.search) < 2:
            self.errors.append("website/index.html: no sections found for the search index")
        self.search.append({"p": "Documentation", "h": "", "w": "Docs", "u": "docs/", "c": plain(self.overview())})
        for slug, _, _, _ in PAGES:
            self.search += page_entries(self.sources[slug].title, f"docs/{slug}/", rendered[slug][0])
        for script in ("search.js", "menu.js"):
            if not (here / script).is_file():
                self.errors.append(f"website/{script} is missing, the pages load it")
        if self.errors or out is None:
            return
        docs = out / "docs"
        docs.mkdir(parents=True, exist_ok=True)
        (out / "search.json").write_text(json.dumps(self.search, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        for script in ("search.js", "menu.js"):
            shutil.copyfile(here / script, out / script)
        css = (here / "docs.css").read_text(encoding="utf-8")
        css += "\n/* code colours, made by Pygments */\n" + HtmlFormatter(style="default").get_style_defs(".code")
        css += "\n" + HtmlFormatter(style="github-dark").get_style_defs(':root[data-theme="dark"] .code') + "\n"
        (docs / "docs.css").write_text(css, encoding="utf-8")
        for name, text in pages.items():
            (docs / name).parent.mkdir(exist_ok=True)
            (docs / name).write_text(text, encoding="utf-8")
        (docs / "img").mkdir(exist_ok=True)
        for image in sorted(self.images):
            shutil.copyfile(self.repo / image, docs / "img" / posixpath.basename(image))
        urls = [f"{SITE_URL}/", f"{SITE_URL}/docs/"] + [f"{SITE_URL}/docs/{slug}/" for slug, _, _, _ in PAGES]
        sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        sitemap += "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n"
        (out / "sitemap.xml").write_text(sitemap, encoding="utf-8")


def check_readme(builder: Builder) -> None:
    """The README is not a page of the site, but its links must hold too."""
    for match in re.finditer(r"\]\(([^)\s]+)\)", builder.readme.text):
        href = match.group(1)
        if re.match(r"^[a-z][a-z0-9+.-]*:", href):
            continue
        target, _, anchor = href.partition("#")
        if not target:
            if anchor not in builder.readme.anchors:
                builder.errors.append(f"README.md: no section '#{anchor}'")
            continue
        path = posixpath.normpath(target)
        if not (builder.repo / path).exists():
            builder.errors.append(f"README.md: link '{href}' points to '{path}', which does not exist")
        elif anchor and path in builder.by_path and anchor not in builder.sources[builder.by_path[path]].anchors:
            builder.errors.append(f"README.md: '{href}' names a section that {path} does not have")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, help="site folder to write into, for example _site")
    parser.add_argument("--check", action="store_true", help="only check links, anchors and pictures")
    parser.add_argument("--repo", type=Path, default=Path("."), help="repository root (default: the current folder)")
    args = parser.parse_args()
    if not args.check and not args.out:
        parser.error("give --out <folder> or --check")
    builder = Builder(args.repo)
    builder.build(None if args.check else args.out)
    check_readme(builder)
    if builder.errors:
        print(f"{len(builder.errors)} problem(s):", file=sys.stderr)
        for error in sorted(set(builder.errors)):
            print("  " + error, file=sys.stderr)
        return 1
    print(f"docs: {len(PAGES)} pages, {len(builder.images)} pictures, {len(builder.search)} search entries, "
          "all links and anchors resolve, HTML nesting is clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
