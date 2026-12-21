#!/usr/bin/env python3
"""Build docs/cpl/index.html, the web page of cpl/README.md.

    python3 cpl/tools/build_readme_page.py            # write docs/cpl/index.html
    python3 cpl/tools/build_readme_page.py --check    # exit 1 if the page is out of date

The page is generated from the README alone: edit cpl/README.md, then run this script and
commit both. Python standard library only; the page has no external CSS, fonts or scripts.

Only the Markdown the README uses is understood: # and ## headings, paragraphs, - and 1.
lists (with indented continuation lines and fenced code inside items), pipe tables, fenced
code, `code`, **bold** and [links](url). Relative links are pointed at the repository on GitHub.
"""

import argparse
import html
import re
import sys
from pathlib import Path

REPO = "https://github.com/wdijahah/bmw-cic-mmi"
BRANCH = "main"
PAGE_URL = "https://wdijahah.github.io/bmw-cic-mmi/cpl/"

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "cpl" / "README.md"
OUT = ROOT / "docs" / "cpl" / "index.html"

# The marks in "Supported HmiMain builds": mark -> [style, words]. read_legend() takes the words from the
# legend under the table.
STATUS = {
    "\u2705": ["ok", ""],
    "\U0001f7e2": ["untested", ""],
    "\U0001f7e1": ["old", ""],
    "\u274c": ["no", ""],
}


def read_legend(md):
    """Take each mark's words from the README's legend ("<mark> words · <mark> words: more")."""
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", md)]
    legend = next((p for p in paras if p[:1] in STATUS and "\u00b7" in p), "")
    for sym, entry in STATUS.items():
        m = re.search(sym + r" ([^\u00b7:]+)", legend)
        if sym in md and not m:
            raise SystemExit(f"build_readme_page: no words for {ascii(sym)} in the README's legend")
        entry[1] = m.group(1).strip() if m else ""


# ---------------------------------------------------------------- inline Markdown

def repo_link(target, base="cpl/"):
    """Point a README-relative link at the repository on GitHub."""
    if re.match(r"^[a-z]+:", target) or target.startswith("#"):
        return target
    path = (base + target).split("/")
    out = []
    for part in path:
        if part == "..":
            if out:
                out.pop()
        elif part and part != ".":
            out.append(part)
    return f"{REPO}/blob/{BRANCH}/" + "/".join(out)


def inline(text):
    """Render one line or paragraph of inline Markdown to HTML."""
    codes = []

    def keep_code(m):
        codes.append("<code>" + html.escape(m.group(1), quote=False) + "</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    def link(m):
        href = html.escape(repo_link(html.unescape(m.group(2))), quote=True)
        return f'<a href="{href}">{m.group(1)}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    for sym, (cls, label) in STATUS.items():
        text = text.replace(
            sym, f'<span class="st st-{cls}" role="img" aria-label="{label}" title="{label}">{sym}</span>')
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


# ---------------------------------------------------------------- blocks

def slug(title, used):
    s = re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")
    s = re.sub(r"-+", "-", s) or "section"
    base, n = s, 1
    while s in used:
        n += 1
        s = f"{base}-{n}"
    used.add(s)
    return s


def dedent(lines, n):
    return [ln[n:] if ln[:n].strip() == "" else ln.lstrip() for ln in lines]


LIST_RE = re.compile(r"^( {0,3})([-*]|\d+\.) +")
FENCE_RE = re.compile(r"^(\s*)```(\w*)\s*$")


def code_block(lines, lang):
    body = html.escape("\n".join(lines), quote=False)
    label = html.escape(lang or "shell")
    return (f'<div class="code"><div class="code-bar"><span class="lang">{label}</span></div>'
            f'<pre><code>{body}</code></pre></div>')


def cell(text):
    """A table cell; a cell holding only a status mark becomes a badge with the legend's words."""
    if text in STATUS:
        cls, label = STATUS[text]
        return (f'<span class="pill pill-{cls}" title="{label}"><span aria-hidden="true">{text}</span>'
                f'{label[0].upper() + label[1:]}</span>')
    return inline(text)


def table(rows):
    def cells(row):
        return [c.strip() for c in row.strip().strip("|").split("|")]

    head, body = cells(rows[0]), [cells(r) for r in rows[2:]]
    # The table of builds, the one with status marks, gets the search box (see JS).
    cls = "table-wrap builds" if any(c in STATUS for r in body for c in r) else "table-wrap"
    out = [f'<div class="{cls}" tabindex="0"><table>', "<thead><tr>"]
    out += [f'<th scope="col">{inline(c)}</th>' for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def blocks(lines):
    """Render a list of Markdown lines (no headings) to HTML."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        m = FENCE_RE.match(line)
        if m:
            indent, lang, body = len(m.group(1)), m.group(2), []
            i += 1
            while i < len(lines) and not FENCE_RE.match(lines[i]):
                body.append(lines[i][indent:] if lines[i][:indent].strip() == "" else lines[i])
                i += 1
            out.append(code_block(body, lang))
            i += 1
            continue
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(lines[i])
                i += 1
            out.append(table(rows))
            continue
        m = LIST_RE.match(line)
        if m:
            ordered = m.group(2)[0].isdigit()
            items = []
            while i < len(lines):
                if items and not lines[i].strip():
                    # Blank lines between two items of the same list.
                    j = i
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    m = LIST_RE.match(lines[j]) if j < len(lines) else None
                    if not m or m.group(2)[0].isdigit() != ordered:
                        break
                    i = j
                m = LIST_RE.match(lines[i])
                if not m or m.group(2)[0].isdigit() != ordered:
                    break
                width = len(m.group(0))
                item = [lines[i][width:]]
                i += 1
                while i < len(lines):
                    ln = lines[i]
                    if ln.strip() and not ln.startswith(" "):
                        break
                    if not ln.strip():
                        # A blank line ends the item unless indented text follows.
                        j = i
                        while j < len(lines) and not lines[j].strip():
                            j += 1
                        if j >= len(lines) or not lines[j].startswith(" "):
                            break
                    item.append(ln)
                    i += 1
                items.append(dedent(item, width))
            tag = "ol" if ordered else "ul"
            cls = ' class="steps"' if ordered else ""
            out.append(f"<{tag}{cls}>")
            for item in items:
                inner = blocks(item)
                if inner.count("<p>") == 1 and inner.startswith("<p>") and inner.endswith("</p>"):
                    inner = inner[3:-4]
                out.append(f"<li>{inner}</li>")
            out.append(f"</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not FENCE_RE.match(lines[i]) \
                and not LIST_RE.match(lines[i]) and not lines[i].lstrip().startswith("|"):
            para.append(lines[i].strip())
            i += 1
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        else:
            out.append("<p>" + inline(lines[i].strip()) + "</p>")
            i += 1
    return "".join(out)


def parse(md):
    """Split the README into its title, intro and ## sections."""
    lines = [ln.rstrip() for ln in md.splitlines() if PAGE_URL not in ln]
    title, intro, sections, cur = "", [], [], None
    in_fence = False
    for ln in lines:
        if FENCE_RE.match(ln):
            in_fence = not in_fence
        if not in_fence and ln.startswith("# ") and not title:
            title = ln[2:].strip()
        elif not in_fence and ln.startswith("## "):
            cur = (ln[3:].strip(), [])
            sections.append(cur)
        elif not in_fence and ln.startswith("#"):
            raise SystemExit(f"build_readme_page: heading level not supported: {ln!r}")
        elif cur is None:
            intro.append(ln)
        else:
            cur[1].append(ln)
    return title, intro, sections


# ---------------------------------------------------------------- page

# Quick facts in the hero: (title, text, phrase). A card is shown only while its phrase is still
# in the README's intro, so the cards cannot drift from the README.
FACTS = [
    ("Wired + wireless", "Apple CarPlay", "wired and wireless Apple CarPlay"),
    ("CIC HIGH", "QNX 6.3.2, SH4", "CIC HIGH head unit (QNX 6.3.2, SH4)"),
    ("Own USB stick", "with its installer and the stick's settings", "installed by its own USB stick"),
    ("Android Auto", "left alone (../aa/)", "leaves Android Auto (../aa/) alone"),
]

MARK = """<svg class="mark" viewBox="0 0 32 32" aria-hidden="true" focusable="false"><defs>
<linearGradient id="mk" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6366f1"/>
<stop offset="1" stop-color="#06b6d4"/></linearGradient></defs><rect width="32" height="32" rx="8" fill="url(#mk)"/>
<rect x="6" y="8" width="20" height="13" rx="2.5" fill="none" stroke="#fff" stroke-width="2"/>
<path d="M14 11.8v5.4l4.6-2.7z" fill="#fff"/><path d="M11 25h10" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>"""

ICON_SEARCH = ('<svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><circle cx="8.5" cy="8.5" r="5.5" '
               'fill="none" stroke="currentColor" stroke-width="2"/><path d="m13 13 4 4" stroke="currentColor" '
               'stroke-width="2" stroke-linecap="round"/></svg>')

CSS = """
:root{--bg:#f6f7fb;--surface:#fff;--surface-2:#f1f3f9;--fg:#141822;--muted:#596273;--line:#e2e6ef;
--accent:#4f46e5;--accent-2:#0891b2;--accent-soft:#eef0ff;--on-accent:#fff;--code-bg:#0f172a;--code-fg:#e2e8f0;
--code-bar:#1e293b;--code-muted:#94a3b8;--inline-code:#eef0f7;--ok:#166534;--ok-bg:#dcfce7;--warn:#854d0e;
--warn-bg:#fef3c7;--no:#991b1b;--no-bg:#fee2e2;--shadow:0 1px 2px rgba(16,24,40,.05),0 8px 24px -12px rgba(16,24,40,.12);
--radius:16px;--head:60px;--nav:240px;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#0a0c12;--surface:#11141c;--surface-2:#171b25;--fg:#e8eaf0;
--muted:#9ba3b4;--line:#242a37;--accent:#a5b4fc;--accent-2:#67e8f9;--accent-soft:#1c2040;--on-accent:#0a0c12;
--code-bg:#0b0e15;--code-fg:#e2e8f0;--code-bar:#151a24;--code-muted:#8b95a8;--inline-code:#1d2230;--ok:#86efac;
--ok-bg:#12301f;--warn:#fcd34d;--warn-bg:#33270b;--no:#fca5a5;--no-bg:#3a1414;
--shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px -14px rgba(0,0,0,.7);color-scheme:dark}}
*{box-sizing:border-box}
html{scroll-padding-top:calc(var(--head) + 16px);-webkit-text-size-adjust:100%}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.65 ui-sans-serif,system-ui,-apple-system,"Segoe UI",
Roboto,"Helvetica Neue",Arial,sans-serif;text-rendering:optimizeLegibility;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-underline-offset:.18em;text-decoration-thickness:1px}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:6px}
code{font:.88em/1.45 ui-monospace,SFMono-Regular,"Cascadia Code",Consolas,"Liberation Mono",Menlo,monospace;
background:var(--inline-code);padding:.12em .4em;border-radius:6px;overflow-wrap:anywhere}
strong{font-weight:650}
.skip{position:absolute;left:-999px;top:0;background:var(--accent);color:var(--on-accent);padding:.6rem 1rem;z-index:60;border-radius:8px}
.skip:focus{left:.75rem;top:.75rem}
/* header */
.topbar{position:sticky;top:0;z-index:40;height:var(--head);display:flex;align-items:center;gap:.75rem;padding:0 1.25rem;
background:color-mix(in srgb,var(--bg) 78%,transparent);-webkit-backdrop-filter:saturate(1.6) blur(14px);
backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid var(--line)}
@supports not (background:color-mix(in srgb,red,blue)){.topbar{background:var(--bg)}}
.brand{display:flex;align-items:center;gap:.6rem;font-weight:700;color:var(--fg);text-decoration:none;letter-spacing:-.01em;
min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mark{width:30px;height:30px;flex:none}
.topbar .spacer{flex:1}
.toplinks{display:flex;gap:.25rem}
.toplinks a{color:var(--muted);text-decoration:none;font-size:.92rem;padding:.4rem .7rem;border-radius:8px}
.toplinks a:hover{color:var(--fg);background:var(--surface-2)}
.menu-btn{display:none;font:inherit;font-size:.92rem;align-items:center;gap:.4rem;padding:.4rem .75rem;border-radius:10px;
border:1px solid var(--line);background:var(--surface);color:var(--fg);cursor:pointer}
.menu-btn svg{width:18px;height:18px}
.progress{position:absolute;left:0;bottom:-1px;height:2px;width:100%;transform-origin:0 50%;transform:scaleX(0);
background:linear-gradient(90deg,var(--accent),var(--accent-2))}
/* hero */
.hero{position:relative;overflow:hidden;border-bottom:1px solid var(--line);
background:radial-gradient(60rem 26rem at 8% -10%,color-mix(in srgb,var(--accent) 22%,transparent),transparent 60%),
radial-gradient(44rem 24rem at 95% 0%,color-mix(in srgb,var(--accent-2) 18%,transparent),transparent 60%),var(--bg)}
.hero-in{max-width:1180px;margin:0 auto;padding:3.5rem 1.25rem 2.75rem}
.eyebrow{display:inline-flex;align-items:center;gap:.5rem;font-size:.8rem;font-weight:600;letter-spacing:.06em;
text-transform:uppercase;color:var(--accent);background:var(--accent-soft);padding:.3rem .7rem;border-radius:999px}
.hero h1{margin:.9rem 0 .6rem;font-size:clamp(2rem,5vw,3.25rem);line-height:1.08;letter-spacing:-.03em;font-weight:800;max-width:28ch}
.hero .lede p{margin:0;max-width:62ch;font-size:clamp(1.02rem,1.6vw,1.15rem);color:var(--muted)}
.hero .lede code{color:var(--fg)}
.actions{display:flex;flex-wrap:wrap;gap:.6rem;margin:1.6rem 0 .6rem;padding:0;list-style:none}
.btn{display:inline-flex;align-items:center;gap:.45rem;padding:.65rem 1.1rem;border-radius:12px;font-weight:600;
font-size:.95rem;text-decoration:none;border:1px solid var(--line);background:var(--surface);color:var(--fg);box-shadow:var(--shadow)}
.btn:hover{border-color:var(--accent);text-decoration:none}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.btn.primary:hover{filter:brightness(1.08)}
.btn svg{width:16px;height:16px}
.sublinks{display:flex;flex-wrap:wrap;gap:.25rem 1.1rem;margin:0;padding:0;list-style:none;font-size:.92rem}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:.85rem;margin:2rem 0 0;padding:0;list-style:none}
.fact{background:color-mix(in srgb,var(--surface) 82%,transparent);border:1px solid var(--line);border-radius:14px;
padding:1rem 1.1rem;box-shadow:var(--shadow)}
.fact b{display:block;font-size:1.02rem;letter-spacing:-.01em}
.fact span{color:var(--muted);font-size:.9rem}
/* layout */
.layout{max-width:1180px;margin:0 auto;padding:0 1.25rem;display:grid;grid-template-columns:var(--nav) minmax(0,1fr);gap:2.75rem}
.toc{position:sticky;top:var(--head);align-self:start;max-height:calc(100vh - var(--head));overflow:auto;padding:2rem 0 2rem}
.toc .toc-title{font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:0 0 .6rem .75rem}
.toc ol{list-style:none;margin:0;padding:0;border-left:1px solid var(--line)}
.toc a{display:block;padding:.38rem .75rem;margin-left:-1px;border-left:2px solid transparent;text-decoration:none;
color:var(--muted);font-size:.9rem;line-height:1.35}
.toc a:hover{color:var(--fg)}
.toc a.active{color:var(--accent);border-left-color:var(--accent);font-weight:600}
.toc code{font-size:.8em}
.backdrop{display:none}
main{min-width:0;padding:2rem 0 max(4rem,calc(60vh - 12rem))}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:1.6rem 1.9rem;
margin:0 0 1.25rem;box-shadow:var(--shadow)}
.card h2{display:flex;align-items:baseline;gap:.5rem;margin:0 0 1rem;font-size:1.45rem;line-height:1.25;letter-spacing:-.02em}
.card h2 .num{font-size:.8rem;font-weight:700;color:var(--accent);font-variant-numeric:tabular-nums;min-width:1.6rem}
.anchor{margin-left:auto;padding:0 .3rem;text-decoration:none;color:var(--muted);opacity:0;font-weight:400;font-size:1rem}
.card h2:hover .anchor,.anchor:focus-visible{opacity:1}
.card p,.card li{max-width:76ch}
.card > :last-child{margin-bottom:0}
ul{padding-left:1.25rem}
ul li::marker{color:var(--accent)}
li{margin:.45rem 0}
ol.steps{list-style:none;counter-reset:step;padding:0;margin:1rem 0;position:relative}
ol.steps>li{counter-increment:step;position:relative;padding:.15rem 0 .6rem 3rem;margin:0}
ol.steps>li::before{content:counter(step);position:absolute;left:0;top:0;width:2rem;height:2rem;border-radius:50%;
background:linear-gradient(135deg,var(--accent),var(--accent-2));color:#fff;font-weight:700;display:grid;place-items:center;
font-size:.9rem}
@media (prefers-color-scheme:dark){ol.steps>li::before{color:#0a0c12}}
ol.steps>li:not(:last-child)::after{content:"";position:absolute;left:calc(1rem - 1px);top:2.3rem;bottom:.2rem;width:2px;
background:var(--line)}
/* code */
.code{margin:1rem 0;border-radius:12px;overflow:hidden;border:1px solid var(--line);background:var(--code-bg)}
.code-bar{display:flex;align-items:center;justify-content:space-between;gap:.5rem;padding:.35rem .5rem .35rem .9rem;
background:var(--code-bar);border-bottom:1px solid rgba(255,255,255,.06)}
.lang{font:600 .72rem/1 ui-monospace,SFMono-Regular,Consolas,monospace;text-transform:uppercase;letter-spacing:.08em;color:var(--code-muted)}
.code pre{margin:0;padding:1rem 1.1rem;overflow:auto;color:var(--code-fg)}
.code pre code{background:none;padding:0;color:inherit;font-size:.86rem;line-height:1.6;white-space:pre-wrap;
overflow-wrap:anywhere;display:block}
.copy{display:inline-flex;align-items:center;gap:.35rem;font:inherit;font-size:.78rem;font-weight:600;padding:.3rem .6rem;
border-radius:8px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.06);color:#e2e8f0;cursor:pointer}
.copy:hover{background:rgba(255,255,255,.12)}
.copy.done{color:#86efac;border-color:rgba(134,239,172,.45)}
.copy svg{width:14px;height:14px}
/* tables */
.table-wrap{overflow:auto;max-height:75vh;border:1px solid var(--line);border-radius:12px;margin:1rem 0;background:var(--surface)}
table{border-collapse:separate;border-spacing:0;width:100%;font-size:.9rem}
th,td{text-align:left;padding:.6rem .85rem;border-bottom:1px solid var(--line);vertical-align:middle}
thead th{position:sticky;top:0;z-index:1;background:var(--surface-2);font-size:.78rem;text-transform:uppercase;
letter-spacing:.05em;color:var(--muted);font-weight:700;white-space:nowrap}
tbody tr:nth-child(even) td{background:color-mix(in srgb,var(--surface-2) 60%,var(--surface))}
tbody tr:hover td{background:var(--accent-soft)}
tbody tr:last-child td{border-bottom:0}
td code{white-space:nowrap;background:transparent;padding:0}
td{font-variant-numeric:tabular-nums}
.pill{display:inline-flex;align-items:center;gap:.35rem;white-space:nowrap;font-size:.8rem;font-weight:600;
padding:.18rem .6rem;border-radius:999px}
.pill-ok{background:var(--ok-bg);color:var(--ok)}
.pill-untested{box-shadow:inset 0 0 0 1px currentColor;color:var(--ok)}
.pill-old{background:var(--warn-bg);color:var(--warn)}
.pill-no{background:var(--no-bg);color:var(--no)}
.pill .dot{width:.5rem;height:.5rem;border-radius:50%;background:currentColor}
.filter{display:flex;align-items:center;gap:.75rem;flex-wrap:wrap;margin:.25rem 0 0}
.search{position:relative;flex:1 1 18rem;max-width:26rem}
.search svg{position:absolute;left:.8rem;top:50%;width:18px;height:18px;transform:translateY(-50%);color:var(--muted);pointer-events:none}
.search input{width:100%;font:inherit;font-size:.95rem;padding:.6rem .9rem .6rem 2.4rem;border:1px solid var(--line);
border-radius:12px;background:var(--surface-2);color:var(--fg)}
.search input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 22%,transparent);
background:var(--surface)}
.filter output{color:var(--muted);font-size:.88rem}
.empty td{text-align:center;color:var(--muted);padding:1.2rem}
/* back to top, footer */
.to-top{position:fixed;right:1.25rem;bottom:1.25rem;z-index:30;width:2.75rem;height:2.75rem;border-radius:50%;
border:1px solid var(--line);background:var(--surface);color:var(--fg);box-shadow:var(--shadow);cursor:pointer;
display:grid;place-items:center;opacity:0;visibility:hidden;transform:translateY(8px)}
.to-top.show{opacity:1;visibility:visible;transform:none}
.to-top svg{width:18px;height:18px}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:.9rem}
footer .in{max-width:1180px;margin:0 auto;padding:1.75rem 1.25rem}
@media (prefers-reduced-motion:no-preference){
 .btn,.toc a,.copy,.to-top,.search input,.toplinks a,tbody tr td,.anchor{transition:all .18s ease}
 .toc-panel{transition:transform .25s ease}
}
/* phone */
@media (max-width:900px){
 .layout{display:block}
 .menu-btn{display:inline-flex}
 .toplinks{display:none}
 .toc{position:fixed;top:0;left:0;bottom:0;z-index:50;width:min(84vw,320px);max-height:none;align-self:stretch;height:100vh;height:100dvh;padding:1.25rem 1rem;
  background:var(--surface);border-right:1px solid var(--line);box-shadow:var(--shadow);transform:translateX(-105%)}
 .toc.open{transform:none}
 .backdrop{position:fixed;inset:0;z-index:45;background:rgba(5,8,15,.45)}
 .backdrop.open{display:block}
 .card{padding:1.25rem 1.1rem;border-radius:14px}
 .hero-in{padding:2.25rem 1.25rem 2rem}
 main{padding-top:1.25rem}
}
@media (prefers-reduced-motion:no-preference) and (max-width:900px){.toc{transition:transform .25s ease}}
@media print{.topbar,.toc,.copy,.filter,.anchor,.skip,.to-top{display:none}.layout{display:block}.card{box-shadow:none}}
"""

JS = r"""
(function(){
  var reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
  function behave(){return reduce.matches?'auto':'smooth';}
  var COPY='<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="5" y="5" width="9" height="9" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M11 3.5V3a1.5 1.5 0 0 0-1.5-1.5h-6A1.5 1.5 0 0 0 2 3v6a1.5 1.5 0 0 0 1.5 1.5H4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';
  var OK='<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3 8.5 3 3 7-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function fallback(t){
    return new Promise(function(res,rej){var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');
      a.style.position='fixed';a.style.opacity='0';document.body.appendChild(a);a.select();var ok=false;
      try{ok=document.execCommand('copy');}catch(e){}document.body.removeChild(a);ok?res():rej();});
  }
  function copyText(t){
    if(navigator.clipboard&&window.isSecureContext){return navigator.clipboard.writeText(t).catch(function(){return fallback(t);});}
    return fallback(t);
  }
  document.querySelectorAll('.code').forEach(function(box){
    var b=document.createElement('button');b.type='button';b.className='copy';b.innerHTML=COPY+'<span>Copy</span>';
    b.setAttribute('aria-label','Copy code to clipboard');
    var label=b.querySelector('span'),timer;
    b.addEventListener('click',function(){
      copyText(box.querySelector('pre code').textContent).then(function(){
        b.classList.add('done');b.innerHTML=OK+'<span>Copied</span>';b.setAttribute('aria-label','Copied');
      },function(){b.innerHTML='<span>Copy failed</span>';}).then(function(){
        clearTimeout(timer);timer=setTimeout(function(){b.classList.remove('done');b.innerHTML=COPY+'<span>Copy</span>';
        b.setAttribute('aria-label','Copy code to clipboard');},1800);});
    });
    box.querySelector('.code-bar').appendChild(b);
  });
  document.querySelectorAll('.table-wrap.builds').forEach(function(w,n){
    var rows=[].slice.call(w.querySelectorAll('tbody tr'));if(rows.length<10)return;
    var f=document.createElement('div');f.className='filter';var id='filter-'+n;
    f.innerHTML='<label class="search" for="'+id+'"><span class="sr">Find a build</span>'+document.getElementById('icon-search').innerHTML+
      '<input id="'+id+'" type="search" placeholder="Find a build, e.g. 1107 or 2363004" autocomplete="off" spellcheck="false"></label>'+
      '<output aria-live="polite">'+rows.length+' builds</output>';
    w.parentNode.insertBefore(f,w);
    var inp=f.querySelector('input'),out=f.querySelector('output'),tb=w.querySelector('tbody');
    var empty=document.createElement('tr');empty.className='empty';empty.hidden=true;
    empty.innerHTML='<td colspan="'+rows[0].children.length+'">No build matches.</td>';tb.appendChild(empty);
    inp.addEventListener('input',function(){
      var q=inp.value.trim().toLowerCase(),shown=0;
      rows.forEach(function(r){var hit=!q||r.textContent.toLowerCase().indexOf(q)>=0;r.hidden=!hit;if(hit)shown++;});
      empty.hidden=shown>0;out.textContent=q?shown+' of '+rows.length+' builds':rows.length+' builds';
    });
  });
  // drawer
  var toc=document.getElementById('toc'),btn=document.querySelector('.menu-btn'),bd=document.querySelector('.backdrop');
  var mq=window.matchMedia('(max-width:900px)');
  function setDrawer(o){toc.classList.toggle('open',o);bd.classList.toggle('open',o);btn.setAttribute('aria-expanded',o?'true':'false');
    if(mq.matches){if(o){toc.removeAttribute('inert');var a=toc.querySelector('a.active')||toc.querySelector('a');a&&a.focus();}else{toc.setAttribute('inert','');}}}
  function syncMq(){if(mq.matches){toc.setAttribute('inert','');}else{toc.removeAttribute('inert');}setDrawer(false);}
  btn.addEventListener('click',function(){setDrawer(!toc.classList.contains('open'));});
  bd.addEventListener('click',function(){setDrawer(false);btn.focus();});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&toc.classList.contains('open')){setDrawer(false);btn.focus();}});
  syncMq();if(mq.addEventListener)mq.addEventListener('change',syncMq);
  // active section
  var links=[].slice.call(toc.querySelectorAll('a')),byId={};
  links.forEach(function(a){byId[a.getAttribute('href').slice(1)]=a;a.addEventListener('click',function(){if(mq.matches)setDrawer(false);});});
  var secs=[].slice.call(document.querySelectorAll('main section')),visible={};
  function setActive(id){links.forEach(function(a){var on=a===byId[id];a.classList.toggle('active',on);
    if(on)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});}
  function pick(){var head=document.querySelector('.topbar').offsetHeight+24,cur=secs[0];
    secs.forEach(function(s){if(s.getBoundingClientRect().top<=head)cur=s;});
    if(window.innerHeight+window.scrollY>=document.documentElement.scrollHeight-2)cur=secs[secs.length-1];
    if(cur)setActive(cur.id);}
  if('IntersectionObserver' in window){var io=new IntersectionObserver(function(){pick();},
    {rootMargin:'-60px 0px -60% 0px',threshold:[0,1]});secs.forEach(function(s){io.observe(s);});}
  // progress, back to top
  var bar=document.querySelector('.progress'),top=document.querySelector('.to-top'),ticking=false;
  function onScroll(){ticking=false;var h=document.documentElement.scrollHeight-window.innerHeight;
    bar.style.transform='scaleX('+(h>0?Math.min(1,window.scrollY/h):0)+')';top.classList.toggle('show',window.scrollY>600);pick();}
  window.addEventListener('scroll',function(){if(!ticking){ticking=true;requestAnimationFrame(onScroll);}},{passive:true});
  top.addEventListener('click',function(){window.scrollTo({top:0,behavior:behave()});
    var t=document.getElementById('top');t&&t.focus({preventScroll:true});});
  onScroll();
})();
"""


def render(md):
    read_legend(md)
    title, intro, sections = parse(md)
    used = set()
    ids = [slug(t, used) for t, _ in sections]
    toc = "".join(f'<li><a href="#{i}">{inline(t)}</a></li>' for (t, _), i in zip(sections, ids))
    body = []
    for n, ((t, lines), i) in enumerate(zip(sections, ids), 1):
        body.append(
            f'<section class="card" id="{i}" aria-labelledby="h-{i}"><h2 id="h-{i}">'
            f'<span class="num" aria-hidden="true">{n:02d}</span><span>{inline(t)}</span>'
            f'<a class="anchor" href="#{i}" aria-label="Link to this section">#</a></h2>'
            f"{blocks(lines)}</section>")
    plain_title = re.sub(r"<[^>]+>", "", inline(title))
    intro_html = blocks(intro)
    intro_text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", intro_html)))
    facts = "".join(
        f"<li class=\"fact\"><b>{html.escape(t)}</b><span>{html.escape(s)}</span></li>"
        for t, s, phrase in FACTS if phrase in intro_text)
    readme_url = f"{REPO}/blob/{BRANCH}/cpl/README.md"
    gh = ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path fill="currentColor" d="M8 0a8 8 0 0 0-2.53 '
          '15.59c.4.07.55-.17.55-.38v-1.34c-2.23.48-2.7-1.07-2.7-1.07-.36-.92-.89-1.17-.89-1.17-.73-.5.05-.49.05-.49.8.06 1.23.83 '
          '1.23.83.72 1.22 1.87.87 2.33.66.07-.52.28-.87.5-1.07-1.78-.2-3.65-.89-3.65-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08'
          '-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.28.82 2.15 0 '
          '3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8 8 0 0 0 8 0Z"/></svg>')
    dl = ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M8 2v8m0 0 3.5-3.5M8 10 4.5 6.5M2.5 13.5h11" '
          'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{html.escape(plain_title)}</title>
<meta name="description" content="{html.escape(intro_text.strip(), quote=True)}">
<!-- Generated from cpl/README.md by cpl/tools/build_readme_page.py. Do not edit: change the README and rerun the script. -->
<style>{CSS}.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}</style>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<template id="icon-search">{ICON_SEARCH}</template>
<header class="topbar">
<button class="menu-btn" type="button" aria-controls="toc" aria-expanded="false"><svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>Sections</button>
<a class="brand" href="#top">{MARK}<span>{inline(title)}</span></a>
<span class="spacer"></span>
<nav class="toplinks" aria-label="Project"><a href="{REPO}/releases">Releases</a><a href="{REPO}/blob/{BRANCH}/FAQ.md">FAQ</a><a href="{REPO}/issues">Issues</a><a href="{REPO}">GitHub</a></nav>
<div class="progress" aria-hidden="true"></div>
</header>
<div class="hero" id="top" tabindex="-1"><div class="hero-in">
<span class="eyebrow">CarPlay plugin · cpl/</span>
<h1>{inline(title)}</h1>
<div class="lede">{intro_html}</div>
<ul class="actions">
<li><a class="btn primary" href="{REPO}/releases">{dl}Releases</a></li>
<li><a class="btn" href="{REPO}">{gh}Repository</a></li>
<li><a class="btn" href="{REPO}/blob/{BRANCH}/FAQ.md">FAQ</a></li>
</ul>
<ul class="sublinks"><li><a href="{REPO}/issues">Issues</a></li><li><a href="{REPO}/tree/{BRANCH}/cpl">cpl/ sources</a></li><li><a href="{readme_url}">README on GitHub</a></li></ul>
<ul class="facts" aria-label="At a glance">{facts}</ul>
</div></div>
<div class="layout">
<nav class="toc" id="toc" aria-label="Sections"><p class="toc-title">On this page</p><ol>{toc}</ol></nav>
<div class="backdrop" aria-hidden="true"></div>
<main id="content" tabindex="-1">
{"".join(body)}
</main>
</div>
<button class="to-top" type="button" aria-label="Back to top"><svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M10 16V4m0 0-5 5m5-5 5 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
<footer><div class="in">This page is generated from <a href="{readme_url}">cpl/README.md</a>
by <code>cpl/tools/build_readme_page.py</code>. Problems or questions: <a href="{REPO}/issues">issues</a>
(read the <a href="{REPO}/blob/{BRANCH}/FAQ.md">FAQ</a> first).</div></footer>
<script>{JS}</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if docs/cpl/index.html is out of date")
    ap.add_argument("--readme", type=Path, default=README)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    page = render(args.readme.read_text(encoding="utf-8"))
    if args.check:
        current = args.out.read_text(encoding="utf-8") if args.out.exists() else ""
        if current != page:
            print(f"{args.out} is out of date: run python3 cpl/tools/build_readme_page.py", file=sys.stderr)
            return 1
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
