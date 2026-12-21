"""Enforce the 12/21/2026 recovery rules on every push (William OK via Chief). Plain Python 3, no packages.
1) Every page in .github/seo/noindex_pages.txt keeps <meta name="robots" content="noindex, follow">.
2) Every page in .github/seo/merges.txt ("old hub") stays an instant-redirect page to /hub.
3) sitemap.xml never lists a page that is noindexed, merged, or carries a noindex tag.
4) Internal links never point at a merged page (they point to the hub; towers -> the hub card anchor).
Run from the repo root: python3 .github/scripts/enforce_seo.py   (prints what it fixed; exit 0)
Edit the two lists to change which pages are hidden/merged. Undo everything: git tag pre-noindex-1221."""
import os, re, html, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEO = os.path.join(ROOT, ".github", "seo")
def lines(fn):
    return [l.strip() for l in open(os.path.join(SEO, fn), encoding="utf-8") if l.strip() and not l.startswith("#")]
NOINDEX = [l.strip("/") for l in lines("noindex_pages.txt")]
MERGES = dict(l.split()[:2] for l in lines("merges.txt"))
HUB_CARDS = "las-vegas-high-rise-condos"
META = '<meta name="robots" content="noindex, follow">'
fixed = []
def rd(p): return open(p, encoding="utf-8", newline="").read()
def wr(p, s): open(p, "w", encoding="utf-8", newline="").write(s)

for sl in NOINDEX:
    p = os.path.join(ROOT, sl + ".html")
    if not os.path.exists(p): continue
    s = rd(p)
    if not re.search(r'<meta name="robots" content="noindex', s):
        t = re.sub(r"(<head[^>]*>)", r"\1\n" + META, s, count=1)
        if t != s: wr(p, t); fixed.append("noindex " + sl)

for old, hub in MERGES.items():
    p = os.path.join(ROOT, old + ".html"); url = "https://williamcluxury.com/" + hub
    page = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>Moved: {html.escape(hub)}</title><meta http-equiv="refresh" content="0; url=/{hub}">'
            f'<link rel="canonical" href="{url}"><meta name="robots" content="noindex, follow">'
            f'<script>location.replace("/{hub}"+location.hash)</script></head>'
            f'<body><p>This page moved to <a href="/{hub}">{url}</a>.</p></body></html>\n')
    if not os.path.exists(p) or rd(p) != page: wr(p, page); fixed.append(f"redirect {old} -> {hub}")

for fn in os.listdir(ROOT):
    if not fn.endswith(".html") or fn[:-5] in MERGES: continue
    p = os.path.join(ROOT, fn); s = rd(p); t = s
    for old, hub in MERGES.items():
        new = f"/{hub}#{old}" if hub == HUB_CARDS else f"/{hub}"
        if fn[:-5] == HUB_CARDS and hub == HUB_CARDS: new = f"#{old}"
        t = t.replace(f'href="/{old}"', f'href="{new}"').replace(f'href="https://williamcluxury.com/{old}"', f'href="https://williamcluxury.com{new}"')
    if t != s: wr(p, t); fixed.append("links " + fn)

sm = os.path.join(ROOT, "sitemap.xml")
if os.path.exists(sm):
    x = rd(sm); y = x
    hidden = set(NOINDEX) | set(MERGES)
    for fn in os.listdir(ROOT):   # any page that carries a noindex tag must not be in the sitemap
        if fn.endswith(".html") and re.search(r'<meta name="robots" content="noindex', rd(os.path.join(ROOT, fn))[:5000]):
            hidden.add(fn[:-5])
    for sl in hidden:
        y = re.sub(r"\s*<url>\s*<loc>https://williamcluxury\.com/" + re.escape(sl) + r"/?</loc>.*?</url>", "", y, flags=re.S)
    if y != x: wr(sm, y); fixed.append(f"sitemap {x.count('<url>')} -> {y.count('<url>')}")

print("enforce_seo: " + ("; ".join(fixed[:20]) + (f" (+{len(fixed)-20} more)" if len(fixed) > 20 else "") if fixed else "nothing to fix"))
