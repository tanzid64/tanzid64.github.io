"""Build the site into _site/: every page written out as full HTML from data.json, plus one
<slug>.html per project, which GitHub Pages serves at tanzid.dev/<slug>. The .html files in the
repo are templates: build.py fills their empty id="..." elements, app.js only adds behaviour.

    python3 build.py          build only (CI runs this before deploying)
    python3 build.py serve    build, then preview at http://localhost:8000
    python3 images.py         after adding project images: resized copies and share images
"""
import datetime, functools, html, json, os, re, shutil, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

OUT = "_site"
TITLE = "<title>Project · Tanzid Haque</title>"
DESC = 'content="Project documentation by Tanzid Haque: features, security protections, technology and screenshots."'
SITE = "https://tanzid.dev"
# project.html is the template of the /<slug> pages, which drop this
NOINDEX = '    <meta name="robots" content="noindex" />\n'

data = json.load(open("data.json", encoding="utf-8"))
me, jobs, projects = data["profile"], data["experience"], data["projects"]
HOME_PROJECTS = 4
esc = html.escape


def seo(page, path, image, extra=""):
    """Add canonical, Open Graph and Twitter tags, taken from the page's own <title> and description."""
    title = re.search(r"<title>(.*?)</title>", page).group(1)
    desc = re.search(r'name="description"\s+content="(.*?)"', page).group(1)
    raster = image and not image.split("?")[0].endswith(".svg")  # link previews do not show SVG
    tags = [
        f'<link rel="canonical" href="{SITE}{path}" />',
        '<meta property="og:type" content="website" />',
        f'<meta property="og:site_name" content="{esc(me["name"])}" />',
        f'<meta property="og:title" content="{title}" />',
        f'<meta property="og:description" content="{desc}" />',
        f'<meta property="og:url" content="{SITE}{path}" />',
        *([f'<meta property="og:image" content="{SITE}/{esc(image)}" />'] if raster else []),
        f'<meta name="twitter:card" content="{"summary_large_image" if raster else "summary"}" />',
        *([extra] if extra else []),
    ]
    assert page.count("</head>") == 1
    return page.replace("</head>", "".join(f"  {t}\n  " for t in tags) + "</head>")


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


# ---- pieces of HTML ----

SERVICE_ICONS = [
    '<path d="M12 3 3 7.5l9 4.5 9-4.5L12 3z"/><path d="m3 12 9 4.5 9-4.5"/><path d="m3 16.5 9 4.5 9-4.5"/>',  # layers: ERP
    '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 6.5h.01M10 6.5h.01M8 13h8M8 16h5"/>',  # app window: SaaS
    '<path d="M3 4h2l2.4 10.2a1 1 0 0 0 1 .8h8.9a1 1 0 0 0 1-.8L20 8H6.2"/><circle cx="9" cy="19" r="1.3"/><circle cx="17" cy="19" r="1.3"/>',  # cart
    '<path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 18 4-5"/><path d="M8 18h.01M16 18h.01"/>',  # gauge: performance
]
STEP_ICONS = [
    '<path d="M4 7h16M4 12h10M4 17h7"/><path d="m16 15 2 2 3-4"/>',
    '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>',
    '<path d="M5 12h12M13 6l6 6-6 6"/>',
    '<path d="M12 3v3M12 18v3M3 12h3M18 12h3M6 6l2 2M16 16l2 2M6 18l2-2M16 8l2-2"/><circle cx="12" cy="12" r="3"/>',
]
LOCK = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.75" stroke-linecap="round" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'
SHIELD = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 4 6v6c0 4.5 3.4 8.2 8 9 4.6-.8 8-4.5 8-9V6l-8-3z"/><path d="m9 12 2 2 4-4"/></svg>'


def icon(d):
    return f'<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>'


def pad(i):
    return f"{i + 1:02d}"


def tags(items):
    return "".join(f'<span class="tag">{esc(s)}</span>' for s in items)


def points(items):
    return '<ul class="points">' + "".join(f"<li>{esc(h)}</li>" for h in items) + "</ul>"


def img(src, alt="", sizes="100vw", load="lazy"):
    """<img> with a srcset of the 600w/900w copies images.py made, when they exist."""
    base = src.split("?")[0].rsplit(".", 1)[0]
    small = [f"{base}-{w}.webp {w}w" for w in (600, 900) if os.path.exists(f"{base}-{w}.webp")]
    srcset = ' srcset="' + ", ".join(small + [src + " 1200w"]) + f'" sizes="{sizes}"' if small else ""
    how = {"lazy": ' loading="lazy"', "eager": "", "high": ' fetchpriority="high"'}[load]
    return f'<img src="{esc(src)}"{srcset} alt="{esc(alt)}" width="1200" height="625"{how} />'


def visit(p):
    # projects without a public site (private client work) get no outbound link
    if not p["link"]:
        return f'<span class="visit private"><i>{LOCK}</i>Private client project</span>'
    host = re.sub(r"^www\.", "", urlparse(p["link"]).hostname)
    return f'<a class="visit" href="{esc(p["link"])}" target="_blank" rel="noopener">Visit {esc(host)} <i aria-hidden="true">↗</i></a>'


def doc_link(p):
    return f'<a class="doc-link" href="/{p["slug"]}">Read the project doc</a>'


def shots_of(p):
    return [(s, f'{p["name"]} screenshot {k + 1}') for k, s in enumerate(p.get("gallery") or [p["image"]])]


def media(p, shots, cls, alt, sizes, load, label=""):
    """Main screenshot plus the thumbnails that swap it (app.js). shots: [(src, alt)]."""
    main = img(shots[0][0], alt, sizes, load)
    if p["link"]:
        main = f'<a class="shot-main" href="{esc(p["link"])}" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true">{main}</a>'
    else:
        main = f'<div class="shot-main">{main}</div>'
    thumbs = "".join(
        f'<button type="button" class="thumb" aria-pressed="{str(k == 0).lower()}" aria-label="Show screenshot {k + 1}" data-src="{esc(s)}" data-alt="{esc(a)}">'
        + img(s, sizes="180px") + "</button>"
        for k, (s, a) in enumerate(shots))
    thumbs = f'<div class="thumbs"{label}>{thumbs}</div>' if len(shots) > 1 else ""
    return f'<div class="{cls}">{main}{thumbs}</div>'


def co_parts(c):
    # "Data Limited (Savoy Icecream Factory Ltd)" -> ("Data Limited", "Savoy Icecream Factory Ltd")
    m = re.match(r"^(.*?)\s*\((.*)\)$", c)
    return (m[1], m[2]) if m else (c, "")


def period(j):
    return j["period"].replace(" — ", " to ")


def job_meta(j):
    return f'<span>{esc(j["role"])}</span><span>' + esc(re.sub(r" \d{4}", lambda y: " ’" + y[0][-2:], period(j))) + "</span>"


def job_body(j):
    co, parent = co_parts(j["company"])
    name = f'<a href="{esc(j["href"])}" target="_blank" rel="noopener">{esc(co)} ↗</a>' if j.get("href") else esc(co)
    parent = f"<small>({esc(parent)})</small>" if parent else ""
    return f'<p class="job-co">{name} {parent} <small class="loc">{esc(j["location"])}</small></p>' + points(j["highlights"])


def service(i, s):
    return f"""
    <div class="service">
      <span class="ico">{icon(SERVICE_ICONS[i % len(SERVICE_ICONS)])}</span>
      <div><h3>{esc(s["title"])}</h3><p>{esc(s["body"])}</p></div>
    </div>"""


def job_tab(i, j):
    return f"""
    <button class="job-tab" role="tab" type="button" id="job-tab-{i}" aria-controls="job-panel" aria-selected="{str(i == 0).lower()}" data-i="{i}">
      <span class="n">{pad(i)}</span>
      <b>{esc(co_parts(j["company"])[0])}</b>
      <small>{job_meta(j)}</small>
    </button>"""


def job_card(i, j):
    # every job is in the HTML; app.js shows the one whose tab is selected
    now = '<span class="chip-now">Current role</span>' if j["current"] else ""
    return f"""
    <article class="job-card"{"" if i == 0 else " hidden"}>
      <div class="job-top">
        <span class="chip-date">{esc(period(j))}</span>
        {now}
      </div>
      <h3>{esc(j["role"])}</h3>{job_body(j)}
    </article>"""


def job_item(j):
    # phones: same jobs as an accordion, current role open
    return f"""
    <details class="job-item"{" open" if j["current"] else ""}>
      <summary><span><b>{esc(co_parts(j["company"])[0])}</b><small>{job_meta(j)}</small></span></summary>
      <div class="job-body">{job_body(j)}</div>
    </details>"""


def project_card(i, p):
    return f"""
    <article class="project">
      <div class="shot">{img(p["image"], sizes="(max-width: 860px) 100vw, 546px")}</div>
      <p class="meta"><span>{pad(i)}</span><span>{esc(p["year"])}</span></p>
      <h3><a class="card-link" href="/{p["slug"]}">{esc(p["name"])}</a></h3>
      <p class="sub">{esc(p["subtitle"])}</p>
      <div class="tags">{tags(p["stack"][:5])}</div>
      <div class="links">{visit(p)}{doc_link(p)}</div>
    </article>"""


def project_row(i, p):
    alt = f'{p["name"]} {"screenshot" if p["link"] else "illustration"} 1'
    load = "high" if i == 0 else "eager" if i == 1 else "lazy"
    return f"""
    <article class="row" id="{esc(p["slug"])}">
      {media(p, shots_of(p), "media", alt, "(max-width: 900px) 100vw, 550px", load, f' aria-label="{esc(p["name"])} screenshots"')}
      <div class="row-body">
        <p class="meta"><span>{pad(i)}</span><span>{esc(p["year"])}</span><span>{esc(p["category"])}</span></p>
        <h2>{esc(p["name"])}</h2>
        <p class="sub">{esc(p["subtitle"])}</p>
        <div class="row-links">{visit(p)}{doc_link(p)}</div>
        <h3 class="row-label">What I built</h3>
        {points(p["highlights"])}
        <h3 class="row-label">Tech stack</h3>
        <div class="tags">{tags(p["stack"])}</div>
      </div>
    </article>"""


def step(i, s):
    return f"""
    <li>
      <span class="ico">{icon(STEP_ICONS[i % len(STEP_ICONS)])}</span>
      <h3>{esc(s["title"])}</h3><p>{esc(s["body"])}</p>
    </li>"""


def post(w):
    return f"""
    <a class="post" href="{esc(w["link"])}" target="_blank" rel="noopener">
      <h3>{esc(w["title"])}</h3>
      <p>{esc(w["summary"])}</p>
      <span class="post-foot"><span class="visit">Read on Medium <i aria-hidden="true">↗</i></span><span class="topic">{esc(w["topic"])}</span></span>
    </a>"""


def doc_parts(i, p):
    """One project written up as a doc: the hero and the body of its /<slug> page."""
    doc = p["doc"]
    screens = [(s["src"], s["caption"]) for s in doc["screens"]]
    shots = shots_of(p) + screens
    sections = [("overview", "Overview"), ("features", "What it does"), ("security", "Security"), ("technology", "Technology"),
                *([("screenshots", "Screenshots")] if screens else []), ("built", "What I built")]
    toc = "".join(f'<li><a href="#{id}">{t}</a></li>' for id, t in sections)
    feats = "".join(f'<div class="feat"><h3>{esc(f["title"])}</h3><p>{esc(f["body"])}</p></div>' for f in doc["features"])
    security = "".join(f'<li><span class="ico">{SHIELD}</span>{esc(s)}</li>' for s in doc["security"])
    tech = "".join(f'<div><dt>{esc(t["layer"])}</dt><dd class="tags">{tags(t["items"])}</dd></div>' for t in doc["tech"])
    figures = "".join(f'<figure>{img(s, c, "(max-width: 640px) 100vw, 420px")}<figcaption>{esc(c)}</figcaption></figure>' for s, c in screens)
    figures = f'<section id="screenshots"><h2>Screenshots</h2><div class="screens">{figures}</div></section>' if screens else ""
    return {
        "doc-hero-body": f"""
          <a href="/projects" class="back-link">All projects</a>
          <p class="meta"><span>{pad(i)}</span><span>{esc(p["year"])}</span><span>{esc(p["category"])}</span></p>
          <h1>{esc(p["name"])}</h1>
          <p class="lede">{esc(p["subtitle"])}</p>
          {visit(p)}
          {media(p, shots, "media doc-media", shots[0][1], "(max-width: 1180px) 100vw, 1100px", "high")}
        """,
        "doc": f"""
          <nav class="doc-toc" aria-label="On this page">
            <p class="label">On this page</p>
            <ol>{toc}</ol>
          </nav>
          <div class="doc-body">
            <section id="overview"><h2>Overview</h2><p class="doc-lede">{esc(doc["overview"])}</p></section>
            <section id="features"><h2>What it does</h2><div class="feat-grid">{feats}</div></section>
            <section id="security"><h2>Security protections</h2><ul class="sec-list">{security}</ul></section>
            <section id="technology"><h2>Technology</h2><dl class="tech">{tech}</dl></section>
            {figures}
            <section id="built"><h2>What I built</h2>{points(p["highlights"])}</section>
          </div>
        """,
    }


edu = data["education"]
parts = {  # id of an empty element in the templates -> its HTML
    "year": str(datetime.date.today().year),
    "mail-link": esc(me["email"]),
    "foot-mail": esc(me["email"]),
    "services-list": "".join(service(i, s) for i, s in enumerate(data["services"])),
    "job-tabs": "".join(job_tab(i, j) for i, j in enumerate(jobs)),
    "job-panel": "".join(job_card(i, j) for i, j in enumerate(jobs)),
    "job-acc": "".join(job_item(j) for j in jobs),
    "edu": f'<p class="label">Education</p><b>{esc(edu["degree"])}</b>{esc(edu["school"])}<br>GPA {esc(edu["gpa"])}<br>'
           + ", ".join(f'{esc(l["name"])} ({esc(l["level"])})' for l in data["languages"]),
    "stats": "".join(f'<div><dt>{esc(s["value"])}</dt><dd>{esc(s["label"])}</dd></div>' for s in data["stats"]),
    "projects-list": "".join(project_card(i, p) for i, p in enumerate(projects[:HOME_PROJECTS])),
    "principles-list": "".join(step(i, s) for i, s in enumerate(data["principles"])),
    "tools": "".join(f'<div><dt>{esc(g["category"])}</dt><dd class="tags">{tags(g["items"])}</dd></div>' for g in data["skills"]),
    "writing-list": "".join(post(w) for w in data["writing"]),
    "project-count": f"<span>{len(projects)} projects</span><span>" + ", ".join(dict.fromkeys(p["year"] for p in projects)) + "</span>",
    "all-projects": "".join(project_row(i, p) for i, p in enumerate(projects)),
}


def write(name, page, parts):
    """Fill the template's empty id="..." elements and data-bind="profile.x" texts, then save it."""
    for id, inner in parts.items():
        page = re.sub(rf'(<(\w+)\b[^>]*\bid="{id}"[^>]*>)\s*(</\2>)', lambda m: m[1] + inner + m[3], page)
    page = re.sub(r'\s*data-bind="profile\.(\w+)"([^>]*>)', lambda m: m[2] + esc(me[m[1]]), page)
    page = page.replace('href="#"', f'href="mailto:{esc(me["email"])}"')
    # the page must be complete without JavaScript: one h1 and nothing left for a script to fill
    left = re.search(r'<(\w+)\b[^>]*\bid="[^"]+"[^>]*>\s*</\1>', page)
    assert len(re.findall(r"<h1[ >]", page)) == 1 and not left, f"{name}: {left and left[0]}"
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(page)


# ---- build ----

shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(".", OUT, ignore=shutil.ignore_patterns(".*", OUT, "*.py", "__pycache__", "data.json"))

cover = "images/og.png"  # 1200x630 screenshot of the home page hero; retake it when the hero changes
author = {"@type": "Person", "name": me["name"], "url": SITE + "/"}
org = lambda j: {"@type": "Organization", "name": co_parts(j["company"])[0], **({"url": j["href"]} if j.get("href") else {})}
person = ld({
    "@context": "https://schema.org", **author, "jobTitle": me["title"], "description": me["summary"],
    # services name the business side (ERP, payments), skills the tools
    "knowsAbout": [s["title"] for s in data["services"]] + [t for g in data["skills"] for t in g["items"]],
    "worksFor": [org(j) for j in jobs if j["current"]],
    "alumniOf": {"@type": "CollegeOrUniversity", "name": edu["school"]},
    "sameAs": ["https://" + u for u in me["social"].values()],
    "address": {"@type": "PostalAddress", "addressLocality": "Dhaka", "addressCountry": "BD"},
})
urls = ["/", "/projects"]
for name, path, extra in [("index.html", "/", person), ("projects.html", "/projects", "")]:
    write(name, seo(open(name, encoding="utf-8").read(), path, cover, extra), parts)

shell = open("project.html", encoding="utf-8").read()
assert TITLE in shell and DESC in shell and NOINDEX in shell, "project.html <head> changed: update TITLE/DESC/NOINDEX in build.py"
for i, p in enumerate(projects):
    name, path = p["slug"] + ".html", "/" + p["slug"]
    assert not os.path.exists(os.path.join(OUT, name)), f"slug '{p['slug']}' clashes with an existing file"
    desc = p.get("description", p["subtitle"])  # for search results and link previews; the page itself shows the subtitle
    og = f"images/og/{p['slug']}.jpg"  # made by images.py
    og = og if os.path.exists(og) else p["image"]
    work = ld({"@context": "https://schema.org", "@type": "CreativeWork", "name": p["name"], "description": desc,
               "url": SITE + path, "image": f"{SITE}/{og}", "author": author})
    page = shell.replace(TITLE, f"<title>{esc(p['name'])} · {esc(me['name'])}</title>")
    page = page.replace(DESC, f'content="{esc(desc)}"').replace(NOINDEX, "")
    urls.append(path)
    write(name, seo(page, path, og, work), {**parts, **doc_parts(i, p)})

# old project.html?p=<slug> links go to /<slug>, anything else to the list (the check stops ?p=/evil.com redirects)
with open(os.path.join(OUT, "project.html"), "w", encoding="utf-8") as f:
    f.write('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Project</title>\n'
            '<script>const p = new URLSearchParams(location.search).get("p"); location.replace("/" + (/^[\\w-]+$/.test(p) ? p : "projects"));</script>\n'
            '<a href="/projects">See all projects</a>\n')

with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
# llms.txt (llmstxt.org): a plain Markdown summary for AI tools, from the same data as the pages
link = lambda t, u, note: f"- [{t}]({u}): {note}"
llms = [f"# {me['name']}", "", f"> {me['tagline']}", "", me["summary"], "",
        f"{me['title']} in {me['location']}. {me['availability']}. Email: {me['email']}", "",
        "## Projects", "", *[link(p["name"], f"{SITE}/{p['slug']}", p["subtitle"]) for p in projects], "",
        "## Experience", "", *[f"- {j['role']}, {j['company']} ({period(j)})" for j in jobs], "",
        "## Writing", "", *[link(w["title"], w["link"], w["summary"]) for w in data["writing"]], "",
        "## Links", "", link("Home", SITE + "/", "services, experience and contact"),
        link("All projects", SITE + "/projects", "every project with what I built and the stack"),
        *[link({"github": "GitHub", "linkedin": "LinkedIn"}.get(k, k.title()), "https://" + u, "profile") for k, u in me["social"].items()]]
with open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(llms) + "\n")
print(f"built {OUT}/")

if sys.argv[1:] == ["serve"]:
    class CleanUrls(SimpleHTTPRequestHandler):
        # serve /fbs from fbs.html, like GitHub Pages does
        def translate_path(self, path):
            p = super().translate_path(path)
            return p + ".html" if not os.path.exists(p) and os.path.exists(p + ".html") else p

    print("preview: http://localhost:8000")
    ThreadingHTTPServer(("", 8000), functools.partial(CleanUrls, directory=OUT)).serve_forever()
