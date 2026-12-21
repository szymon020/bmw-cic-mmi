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
    label = f' data-lang="{lang}"' if lang else ""
    return f'<div class="code"{label}><pre><code>{body}</code></pre></div>'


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
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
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

CSS = """
:root{--bg:#fff;--fg:#1d2127;--muted:#57606a;--line:#d8dee4;--soft:#f4f6f8;--code:#eff2f5;
--accent:#0a58ca;--accent-fg:#fff;--ok:#1a7f37;--warn:#9a6700;--no:#c62828;--focus:#0a58ca;--nav:220px}
@media (prefers-color-scheme:dark){:root{--bg:#0f1216;--fg:#e6e8eb;--muted:#9aa4ae;--line:#2c333b;
--soft:#171b21;--code:#1c2128;--accent:#6cb0ff;--accent-fg:#0f1216;--ok:#4ac26b;--warn:#d4a72c;--no:#ff7b72;--focus:#6cb0ff}}
*{box-sizing:border-box}
html{scroll-padding-top:4.5rem;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,
"Helvetica Neue",Arial,sans-serif}
a{color:var(--accent)}
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible,.table-wrap:focus-visible{
outline:3px solid var(--focus);outline-offset:2px;border-radius:4px}
code{font:0.9em/1.4 ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",Menlo,monospace;background:var(--code);
padding:.1em .35em;border-radius:4px;overflow-wrap:anywhere}
.skip{position:absolute;left:-999px;top:0;background:var(--accent);color:var(--accent-fg);padding:.5rem 1rem;z-index:20}
.skip:focus{left:.5rem;top:.5rem}
header.hero{border-bottom:1px solid var(--line);background:var(--soft)}
.hero-in{max-width:1100px;margin:0 auto;padding:2rem 1.25rem 1.5rem}
.hero h1{margin:0 0 .5rem;font-size:clamp(1.6rem,4vw,2.3rem);line-height:1.2}
.hero p{margin:.25rem 0 1rem;max-width:70ch;color:var(--fg)}
.links{display:flex;flex-wrap:wrap;gap:.5rem;margin:0;padding:0;list-style:none}
.links a{display:inline-block;padding:.4rem .85rem;border:1px solid var(--line);border-radius:999px;
text-decoration:none;background:var(--bg);font-size:.95rem}
.links a:hover{border-color:var(--accent)}
.links a.primary{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}
.layout{max-width:1100px;margin:0 auto;padding:0 1.25rem;display:grid;grid-template-columns:var(--nav) minmax(0,1fr);gap:2.5rem}
nav.toc{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding:1.5rem 0}
nav.toc summary{display:none}
nav.toc h2{font-size:.8rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 .5rem}
nav.toc ol{list-style:none;margin:0;padding:0}
nav.toc a{display:block;padding:.3rem .6rem;border-left:3px solid transparent;text-decoration:none;color:var(--muted);
font-size:.93rem;line-height:1.35}
nav.toc a:hover{color:var(--fg)}
nav.toc a[aria-current="true"]{color:var(--fg);border-left-color:var(--accent);font-weight:600}
main{min-width:0;padding:1rem 0 3rem}
section{padding-top:1rem;border-bottom:1px solid var(--line);padding-bottom:1rem}
section:last-of-type{border-bottom:0}
h2{font-size:1.45rem;line-height:1.25;margin:1rem 0 .75rem;position:relative}
.anchor{margin-left:.4rem;text-decoration:none;color:var(--muted);opacity:0;font-weight:400}
h2:hover .anchor,.anchor:focus{opacity:1}
p,li{max-width:78ch}
ul{padding-left:1.3rem}
li{margin:.35rem 0}
ol.steps{list-style:none;counter-reset:step;padding:0}
ol.steps>li{counter-increment:step;position:relative;padding:.1rem 0 .4rem 2.6rem;margin:.75rem 0}
ol.steps>li::before{content:counter(step);position:absolute;left:0;top:0;width:1.85rem;height:1.85rem;border-radius:50%;
background:var(--accent);color:var(--accent-fg);font-weight:700;display:grid;place-items:center;font-size:.95rem}
.code{position:relative;margin:.75rem 0}
.code pre{margin:0;background:var(--code);border:1px solid var(--line);border-radius:8px;padding:2.1rem 1rem .9rem;
overflow:auto;line-height:1.5}
.code pre code{background:none;padding:0;font-size:.88rem;overflow-wrap:normal;white-space:pre}
.copy{position:absolute;top:.4rem;right:.4rem;font:inherit;font-size:.8rem;padding:.2rem .6rem;border-radius:6px;
border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}
.copy:hover{border-color:var(--accent)}
.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px;margin:.75rem 0}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{text-align:left;padding:.45rem .7rem;border-bottom:1px solid var(--line);vertical-align:top}
thead th{background:var(--soft);position:sticky;top:0}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:var(--soft)}
td code{white-space:nowrap}
.st{font-size:1.05em}
.filter{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap;margin:.5rem 0 0}
.filter input{font:inherit;padding:.35rem .6rem;border:1px solid var(--line);border-radius:6px;background:var(--bg);
color:var(--fg);min-width:min(100%,18rem)}
.filter output{color:var(--muted);font-size:.9rem}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:.9rem}
footer .in{max-width:1100px;margin:0 auto;padding:1.25rem}
@media (max-width:820px){
 .layout{display:block}
 nav.toc{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line);
  margin:0 -1.25rem;padding:0 1.25rem;max-height:none}
 nav.toc summary{display:block;cursor:pointer;padding:.7rem 0;font-weight:600;list-style-position:inside}
 nav.toc h2{display:none}
 nav.toc ol{max-height:60vh;overflow:auto;padding-bottom:.6rem}
 td code{white-space:normal}
}
@media print{nav.toc,.copy,.filter,.anchor,.skip{display:none}.layout{display:block}}
"""

JS = """
(function(){
  document.querySelectorAll('.code').forEach(function(box){
    var b=document.createElement('button');b.type='button';b.className='copy';b.textContent='Copy';
    b.setAttribute('aria-label','Copy code to clipboard');
    b.addEventListener('click',function(){
      var t=box.querySelector('code').innerText;
      function done(ok){b.textContent=ok?'Copied':'Copy failed';setTimeout(function(){b.textContent='Copy';},1600);}
      if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){done(true);},function(){done(false);});}
      else{var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.position='fixed';
        a.style.opacity='0';document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand('copy');}catch(e){}
        document.body.removeChild(a);done(ok);}
    });
    box.appendChild(b);
  });
  document.querySelectorAll('.table-wrap.builds').forEach(function(w,n){
    var rows=w.querySelectorAll('tbody tr');if(rows.length<10)return;
    var f=document.createElement('div');f.className='filter';
    var id='filter-'+n;
    f.innerHTML='<label for="'+id+'">Find a build:</label><input id="'+id+'" type="search" placeholder="e.g. 1107 or 2363004" autocomplete="off"><output aria-live="polite"></output>';
    w.parentNode.insertBefore(f,w);
    var inp=f.querySelector('input'),out=f.querySelector('output');
    inp.addEventListener('input',function(){
      var q=inp.value.trim().toLowerCase(),shown=0;
      rows.forEach(function(r){var hit=!q||r.textContent.toLowerCase().indexOf(q)>=0;r.hidden=!hit;if(hit)shown++;});
      out.textContent=q?shown+' of '+rows.length+' rows':'';
    });
  });
  var links=[].slice.call(document.querySelectorAll('nav.toc a'));
  var toc=document.querySelector('nav.toc details');
  links.forEach(function(a){a.addEventListener('click',function(){if(toc&&window.matchMedia('(max-width:820px)').matches)toc.open=false;});});
  if('IntersectionObserver' in window){
    var map={};links.forEach(function(a){map[a.getAttribute('href').slice(1)]=a;});
    var obs=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){
      links.forEach(function(a){a.removeAttribute('aria-current');});
      var a=map[e.target.id];if(a)a.setAttribute('aria-current','true');}});},{rootMargin:'-10% 0px -80% 0px'});
    document.querySelectorAll('main section').forEach(function(s){obs.observe(s);});
  }
  var mq=window.matchMedia('(max-width:820px)');
  function sync(){if(toc)toc.open=!mq.matches;}
  sync();if(mq.addEventListener)mq.addEventListener('change',sync);
})();
"""


def render(md):
    read_legend(md)
    title, intro, sections = parse(md)
    used = set()
    ids = [slug(t, used) for t, _ in sections]
    toc = "".join(f'<li><a href="#{i}">{inline(t)}</a></li>' for (t, _), i in zip(sections, ids))
    body = []
    for (t, lines), i in zip(sections, ids):
        body.append(
            f'<section id="{i}" aria-labelledby="h-{i}"><h2 id="h-{i}">{inline(t)}'
            f'<a class="anchor" href="#{i}" aria-label="Link to this section">#</a></h2>'
            f"{blocks(lines)}</section>")
    plain_title = re.sub(r"<[^>]+>", "", inline(title))
    readme_url = f"{REPO}/blob/{BRANCH}/cpl/README.md"
    links = [
        (f"{REPO}/releases", "Releases", True),
        (REPO, "Repository", False),
        (f"{REPO}/tree/{BRANCH}/cpl", "cpl/ sources", False),
        (f"{REPO}/issues", "Issues", False),
        (f"{REPO}/blob/{BRANCH}/FAQ.md", "FAQ", False),
        (readme_url, "README on GitHub", False),
    ]
    primary = ' class="primary"'
    link_html = "".join(
        f'<li><a href="{u}"{primary if p else ""}>{t}</a></li>' for u, t, p in links)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{html.escape(plain_title)}</title>
<meta name="description" content="{html.escape(re.sub(r'<[^>]+>', '', blocks(intro)), quote=True)}">
<!-- Generated from cpl/README.md by cpl/tools/build_readme_page.py. Do not edit: change the README and rerun the script. -->
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="hero"><div class="hero-in">
<h1>{inline(title)}</h1>
{blocks(intro)}
<ul class="links">{link_html}</ul>
</div></header>
<div class="layout">
<nav class="toc" aria-label="Sections"><details open><summary>Contents</summary><h2>On this page</h2><ol>{toc}</ol></details></nav>
<main id="content">
{"".join(body)}
</main>
</div>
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
