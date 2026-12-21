"""Build the site into _site/: the repo's files plus one <slug>.html per project,
which GitHub Pages serves at tanzid.dev/<slug>.

    python3 build.py          build only (CI runs this before deploying)
    python3 build.py serve    build, then preview at http://localhost:8000
"""
import functools, html, json, os, shutil, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

OUT = "_site"
TITLE = "<title>Project · Md Tanzid Haque</title>"
DESC = 'content="Project documentation by Md Tanzid Haque: features, security protections, technology and screenshots."'

shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(".", OUT, ignore=shutil.ignore_patterns(".*", OUT, "build.py"))

shell = open("project.html", encoding="utf-8").read()
assert TITLE in shell and DESC in shell, "project.html <head> changed: update TITLE/DESC in build.py"
for p in json.load(open("data.json", encoding="utf-8"))["projects"]:
    path = os.path.join(OUT, p["slug"] + ".html")
    assert not os.path.exists(path), f"slug '{p['slug']}' clashes with an existing file"
    page = shell.replace(TITLE, f"<title>{html.escape(p['name'])} · Md Tanzid Haque</title>")
    page = page.replace(DESC, f'content="{html.escape(p["subtitle"])}"')
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
print(f"built {OUT}/")

if sys.argv[1:] == ["serve"]:
    class CleanUrls(SimpleHTTPRequestHandler):
        # serve /fbs from fbs.html, like GitHub Pages does
        def translate_path(self, path):
            p = super().translate_path(path)
            return p + ".html" if not os.path.exists(p) and os.path.exists(p + ".html") else p

    print("preview: http://localhost:8000")
    ThreadingHTTPServer(("", 8000), functools.partial(CleanUrls, directory=OUT)).serve_forever()
