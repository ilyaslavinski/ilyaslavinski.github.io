"""Build the portfolio site from content/ into site/.

Usage:  python build.py
Needs:  pip install -r requirements.txt   (markdown, pyyaml)

Content lives in content/ (site.yaml + one Markdown file per case study).
How a case study's "## Section" headings are rendered is described in CLAUDE.md.
"""
import html
import re
import shutil
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "site"

esc = html.escape
FONTS = ("https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,600;"
         "8..60,800&family=Inter:wght@400;500;600;700&display=swap")
HOME_FONTS = ("https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500"
              "&family=Source+Sans+3:wght@400;600&display=swap")


def md(text):
    return markdown.markdown(text.strip(), extensions=["smarty"])


def md_inline(text):
    return re.sub(r"^<p>(.*)</p>$", r"\1", md(text), flags=re.S)


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def read_case(path):
    raw = path.read_text(encoding="utf-8")
    _, front, body = raw.split("---", 2)
    meta = yaml.safe_load(front)
    sections = []
    for chunk in re.split(r"^## ", body, flags=re.M)[1:]:
        title, _, text = chunk.partition("\n")
        items = []
        for sub in re.split(r"^### ", text, flags=re.M)[1:]:
            t, _, b = sub.partition("\n")
            items.append((t.strip(), b.strip()))
        sections.append({"title": title.strip(), "id": slugify(title), "text": text.strip(), "items": items})
    meta["sections"] = sections
    return meta


# ---------- shared page parts ----------

def nav(site, cases, current=None):
    links = [f'<li><a href="index.html#work">Work</a></li>', '<li><a href="index.html#about">About</a></li>']
    for c in cases:
        cur = ' aria-current="page"' if c["slug"] == current else ""
        links.append(f'<li class="opt"><a href="{c["slug"]}.html"{cur}>{esc(c["short"])}</a></li>')
    links.append('<li><a href="#contact">Contact</a></li>')
    return f"""<a class="skip" href="#content">Skip to content</a>
<nav class="nav" aria-label="Main"><div class="wrap">
  <a class="me" href="index.html">{esc(site["name"])}</a>
  <ul>{''.join(links)}</ul>
</div></nav>"""


ICON_DL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 4v11m-5-5 5 5 5-5M5 20h14"/></svg>'


def contact(site):
    return f"""<section class="contact band" id="contact" aria-labelledby="contact-h"><div class="wrap">
  <h2 id="contact-h">{esc(site["contact_title"])}</h2>
  <p>{esc(site["contact_text"])}</p>
  <div class="cta">
    <a class="btn pri" href="mailto:{esc(site["email"])}">Email me</a>
    <a class="btn sec" href="{esc(site["linkedin"])}" rel="noopener">LinkedIn</a>
    <a class="btn sec" href="{esc(site["pdf"])}" download>{ICON_DL}Download PDF</a>
  </div>
  <p class="addr">{esc(site["email"])} · {esc(site["linkedin"].split("//")[-1].removeprefix("www."))}</p>
</div></section>
<footer>© {site.get("year", 2026)} {esc(site["name"])}</footer>"""


def page(site, title, desc, body, script="", css="case.css", fonts=FONTS, body_class=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<link rel="stylesheet" href="{css}">
</head>
<body{f' class="{body_class}"' if body_class else ""}>
{body}
{script}
</body>
</html>
"""


# ---------- home ----------

def build_home(site, cases):
    h = site["home"]
    li_url = esc(site["linkedin"]); mail = esc(site["email"]); pdf = esc(site["pdf"])
    eyebrow = esc(site["role"]) + (f' · {esc(site["location"])}' if site.get("location") else "")
    rows = "".join(f"""<li><a class="row" href="{c["slug"]}.html">
      <span class="num" aria-hidden="true">{i:02d}</span>
      <span class="main">
        <span class="title">{esc(c["title"])}</span>
        <span class="sum">{esc(c["summary"])}</span>
        <span class="meta">{esc(c["meta"])}</span>
      </span>
      <span class="key"><span class="val">{esc(str(c["key"]["value"]))}</span><span class="lbl">{esc(c["key"]["label"])}</span></span>
    </a></li>""" for i, c in enumerate(cases, 1))
    about = "".join(f"<p>{esc(p)}</p>" for p in site.get("about", []))
    body = f"""<a class="skip" href="#content">Skip to content</a>
<header class="site-head"><div class="wrap">
  <a class="name" href="index.html">{esc(site["name"])}</a>
  <nav aria-label="Main"><ul>
    <li><a href="#work">Work</a></li>
    <li><a href="#about">About</a></li>
    <li><a href="#contact">Contact</a></li>
    <li><a href="{pdf}" download>Portfolio PDF</a></li>
  </ul></nav>
</div></header>
<main id="content">
<section class="hero" aria-labelledby="hero-h"><div class="wrap">
  <p class="eyebrow">{eyebrow}</p>
  <h1 id="hero-h">{esc(h["headline"])}</h1>
  <p class="dek">{esc(h["dek"])}</p>
  {f'<p class="creds">{esc(site["credentials"])}</p>' if site.get("credentials") else ""}
  <ul class="links">
    <li><a href="#work">Selected work <span aria-hidden="true">↓</span></a></li>
    <li><a href="mailto:{mail}">Email</a></li>
    <li><a href="{li_url}" rel="noopener">LinkedIn</a></li>
  </ul>
</div></section>
<section class="sec" id="work" aria-labelledby="work-h"><div class="wrap">
  <h2 class="label" id="work-h">Selected work</h2>
  <ol class="rows">{rows}</ol>
</div></section>
<section class="sec about" id="about" aria-labelledby="about-h"><div class="wrap">
  <h2 class="label" id="about-h">About</h2>
  <div class="txt">{about}</div>
</div></section>
<section class="sec contact" id="contact" aria-labelledby="contact-h"><div class="wrap">
  <h2 id="contact-h">{esc(h["contact_title"])}</h2>
  <p class="line">{esc(h["contact_line"])}</p>
  <ul class="links">
    <li><a href="mailto:{mail}">{mail}</a></li>
    <li><a href="{li_url}" rel="noopener">LinkedIn</a></li>
    <li><a href="{pdf}" download>Portfolio PDF</a></li>
  </ul>
</div></section>
</main>
<footer class="site-foot"><div class="wrap">© {site.get("year", 2026)} {esc(site["name"])}</div></footer>"""
    desc = f'{site["name"]}, {site["role"]}. {h["headline"]} {h["dek"]}'
    return page(site, f'{site["name"]}, {site["role"]}', desc, body,
                css="style.css", fonts=HOME_FONTS, body_class="home")


# ---------- case study ----------

REFL_ICON = {"went well": "✓", "could improve": "↻", "differently": "→"}


def render_section(s):
    kind = s["title"].lower()
    h = f'<h2 id="{s["id"]}-h">{esc(s["title"])}</h2>'
    attrs = f'id="{s["id"]}" aria-labelledby="{s["id"]}-h"'
    if kind == "research questions":
        return f'<section class="rq" {attrs}>{h}{md(s["text"])}</section>'
    if kind == "methodology details":
        rows = "".join(f"<div><dt>{esc(t)}</dt><dd>{md_inline(b)}</dd></div>" for t, b in s["items"])
        hint = ", ".join(t.lower() for t, _ in s["items"])
        return f"""<section {attrs}>{h}<details><summary><span>{esc(hint[0].upper() + hint[1:])}</span></summary>
<dl class="specs">{rows}</dl></details></section>"""
    if kind in ("main insights", "insights"):
        lis = "".join(f"<li><h3>{esc(t)}</h3>{md(b)}</li>" for t, b in s["items"])
        return f'<section class="ins" {attrs}>{h}<ul class="grid">{lis}</ul></section>'
    if kind == "impact":
        lis = "".join(f"<li><h3>{esc(t)}</h3>{md(b)}</li>" for t, b in s["items"])
        return f'<section class="impact" {attrs}>{h}<ul class="grid">{lis}</ul></section>'
    if kind == "reflections":
        lis = []
        for t, b in s["items"]:
            label, _, name = t.partition(": ")
            icon = next((v for k, v in REFL_ICON.items() if k in label.lower()), "")
            lis.append(f'<li><small><span aria-hidden="true">{icon}</span> {esc(label)}</small>'
                       f'<h3>{esc(name or label)}</h3>{md(b)}</li>')
        return f'<section class="refl" {attrs}>{h}<ul class="grid">{"".join(lis)}</ul></section>'
    return f'<section class="prose" {attrs}>{h}{md(s["text"])}</section>'


TOC_JS = """<script>{
const links=[...document.querySelectorAll('.toc a')];
const byId=new Map(links.map(a=>[a.hash.slice(1),a]));
const tocObserver=new IntersectionObserver(es=>{for(const e of es){if(!e.isIntersecting)continue;
  for(const l of links){l.classList.remove('on');l.removeAttribute('aria-current')}
  const a=byId.get(e.target.id);if(a){a.classList.add('on');a.setAttribute('aria-current','location')}}},
  {rootMargin:'-25% 0px -65% 0px'});
document.querySelectorAll('.main>section[id]').forEach(s=>tocObserver.observe(s));
}</script>"""


def build_case(site, cases, i):
    c = cases[i]
    tags = "".join(f"<li>{esc(str(t))}</li>" for t in c.get("tags", []))
    glance = "".join(f"<div><dt>{esc(k)}</dt><dd>{md_inline(v)}</dd></div>" for k, v in c["glance"].items())
    toc = "".join(f'<li><a href="#{s["id"]}">{esc(s["title"])}</a></li>' for s in c["sections"])
    sections = "".join(render_section(s) for s in c["sections"])
    others = [o for o in cases if o is not c]
    more = "".join(f"""<li><a class="pc p{o["project"]}" href="{o["slug"]}.html">
      <small>Project {o["project"]} · {esc(o["kicker"])}</small><h3>{esc(o["title"])}</h3>
      <p>{esc(o["card"])}</p><em>Read case study <span aria-hidden="true">→</span></em></a></li>""" for o in others)
    facts = " · ".join(esc(str(c[k])) for k in ("type", "company", "date") if c.get(k))
    body = f"""{nav(site, cases, c["slug"])}
<main id="content" class="p{c["project"]}">
<header class="cs-head band" id="top"><div class="wrap">
  <p class="crumb"><a href="index.html#work">Work</a> / Project {c["project"]} · {esc(c["kicker"])}</p>
  <h1>{esc(c["title"])}</h1>
  <p>{esc(c["subtitle"])}</p>
  {f'<p class="facts">{facts}</p>' if facts else ""}
  <ul class="tags" aria-label="Study facts">{tags}</ul>
</div></header>
<section class="glance band" aria-labelledby="glance-h"><div class="wrap">
  <h2 id="glance-h">At a glance</h2>
  <dl>{glance}</dl>
</div></section>
<div class="cs-body band"><div class="wrap">
  <nav class="toc" aria-labelledby="toc-h"><h2 id="toc-h">On this page</h2><ol>{toc}</ol></nav>
  <div class="main">{sections}<p class="totop"><a href="#top">Back to top <span aria-hidden="true">↑</span></a></p></div>
</div></div>
<section class="more band" aria-labelledby="more-h"><div class="wrap">
  <h2 id="more-h">More case studies</h2>
  <ul class="cards">{more}</ul>
</div></section>
</main>
{contact(site)}"""
    title = f'{c["title"]}: {site["name"]}, {site["role"]}'
    return page(site, title, c["subtitle"], body, TOC_JS)


def main():
    site = yaml.safe_load((CONTENT / "site.yaml").read_text(encoding="utf-8"))
    cases = [read_case(p) for p in sorted((CONTENT / "case-studies").glob("*.md"))]
    # The downloadable PDF lives in the project root (named by `pdf:` in site.yaml),
    # so replacing that one file updates every "Download PDF" link.
    pdf = ROOT / site["pdf"]
    if not pdf.is_file():
        raise SystemExit(f"Missing {pdf.name} in the project root: the site's PDF links point to it. "
                         f"Add the file, or change `pdf:` in content/site.yaml.")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for f in (ROOT / "static").iterdir():
        shutil.copy(f, OUT / f.name)
    shutil.copy(pdf, OUT / pdf.name)
    (OUT / "index.html").write_text(build_home(site, cases), encoding="utf-8")
    for i, c in enumerate(cases):
        (OUT / f'{c["slug"]}.html').write_text(build_case(site, cases, i), encoding="utf-8")
    print(f"Built {1 + len(cases)} pages into {OUT}/")


if __name__ == "__main__":
    main()
