"""Send new or updated sitemap URLs to IndexNow (Bing, Yandex, Seznam, Naver, Yep).

Compares <lastmod> in sitemap.xml with the previous commit and sends only URLs that are new or whose
lastmod changed. `--all` sends every URL. The key file <key>.txt sits at the site root.
"""
import glob, json, os, re, subprocess, sys, urllib.request

HOST = "gptranker.com"
key = os.path.basename(next(f for f in glob.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(f))))[:-4]


def urls(xml):
    return {m.group(1): (m.group(2) or "") for m in re.finditer(r"<loc>(.*?)</loc>(?:<lastmod>(.*?)</lastmod>)?", xml)}


now = urls(open("sitemap.xml").read())
if "--all" in sys.argv:
    todo = list(now)
else:
    before = os.environ.get("BEFORE_SHA", "HEAD~1")
    try:
        old = urls(subprocess.run(["git", "show", f"{before}:sitemap.xml"], capture_output=True, text=True, check=True).stdout)
    except Exception:
        old = {}
    todo = [u for u, lm in now.items() if old.get(u) != lm]
if not todo:
    print("indexnow: nothing changed"); sys.exit(0)
body = json.dumps({"host": HOST, "key": key, "keyLocation": f"https://{HOST}/{key}.txt", "urlList": todo}).encode()
r = urllib.request.urlopen(urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                           headers={"Content-Type": "application/json; charset=utf-8"}), timeout=30)
print(f"indexnow: sent {len(todo)} urls, status {r.status}")
for u in todo:
    print(" ", u)
