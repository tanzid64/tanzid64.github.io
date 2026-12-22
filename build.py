"""Build the site into _site/: the repo's files plus one <slug>.html per project,
which GitHub Pages serves at tanzid.dev/<slug>.

    python3 build.py          build only (CI runs this before deploying)
    python3 build.py serve    build, then preview at http://localhost:8000
"""
import functools, html, json, os, re, shutil, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

OUT = "_site"
TITLE = "<title>Project · Md Tanzid Haque</title>"
DESC = 'content="Project documentation by Md Tanzid Haque: features, security protections, technology and screenshots."'
SITE = "https://tanzid.dev"
# project.html itself is only a shell for old ?p=<slug> links; the built /<slug> pages drop this
NOINDEX = '    <meta name="robots" content="noindex" />\n'


def seo(page, path, image, extra=""):
    """Add canonical, Open Graph and Twitter tags, taken from the page's own <title> and description."""
    title = re.search(r"<title>(.*?)</title>", page).group(1)
    desc = re.search(r'name="description"\s+content="(.*?)"', page).group(1)
    raster = image and not image.split("?")[0].endswith(".svg")  # link previews do not show SVG
    tags = [
        f'<link rel="canonical" href="{SITE}{path}" />',
        '<meta property="og:type" content="website" />',
        '<meta property="og:site_name" content="Md Tanzid Haque" />',
        f'<meta property="og:title" content="{title}" />',
        f'<meta property="og:description" content="{desc}" />',
        f'<meta property="og:url" content="{SITE}{path}" />',
        *([f'<meta property="og:image" content="{SITE}/{html.escape(image)}" />'] if raster else []),
        f'<meta name="twitter:card" content="{"summary_large_image" if raster else "summary"}" />',
        *([extra] if extra else []),
    ]
    assert page.count("</head>") == 1
    return page.replace("</head>", "".join(f"  {t}\n  " for t in tags) + "</head>")


shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(".", OUT, ignore=shutil.ignore_patterns(".*", OUT, "build.py"))

data = json.load(open("data.json", encoding="utf-8"))
me = data["profile"]
# shortcut: home and /projects preview with the first project screenshot, until there is a dedicated share image
cover = next(p["image"] for p in data["projects"] if not p["image"].split("?")[0].endswith(".svg"))
person = json.dumps({
    "@context": "https://schema.org", "@type": "Person", "name": me["name"], "jobTitle": me["title"],
    "url": SITE + "/", "sameAs": ["https://" + u for u in me["social"].values()],
    "address": {"@type": "PostalAddress", "addressLocality": "Dhaka", "addressCountry": "BD"},
}, ensure_ascii=False)
urls = ["/", "/projects"]
for name, path, extra in [("index.html", "/", f'<script type="application/ld+json">{person}</script>'), ("projects.html", "/projects", "")]:
    page = open(name, encoding="utf-8").read()
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(seo(page, path, cover, extra))

shell = open("project.html", encoding="utf-8").read()
assert TITLE in shell and DESC in shell and NOINDEX in shell, "project.html <head> changed: update TITLE/DESC/NOINDEX in build.py"
for p in data["projects"]:
    path = os.path.join(OUT, p["slug"] + ".html")
    assert not os.path.exists(path), f"slug '{p['slug']}' clashes with an existing file"
    page = shell.replace(TITLE, f"<title>{html.escape(p['name'])} · Md Tanzid Haque</title>")
    page = page.replace(DESC, f'content="{html.escape(p["subtitle"])}"').replace(NOINDEX, "")
    urls.append("/" + p["slug"])
    with open(path, "w", encoding="utf-8") as f:
        f.write(seo(page, "/" + p["slug"], p["image"]))

with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
print(f"built {OUT}/")

if sys.argv[1:] == ["serve"]:
    class CleanUrls(SimpleHTTPRequestHandler):
        # serve /fbs from fbs.html, like GitHub Pages does
        def translate_path(self, path):
            p = super().translate_path(path)
            return p + ".html" if not os.path.exists(p) and os.path.exists(p + ".html") else p

    print("preview: http://localhost:8000")
    ThreadingHTTPServer(("", 8000), functools.partial(CleanUrls, directory=OUT)).serve_forever()
