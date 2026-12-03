"""Checks the portfolio page. Usage: python tests/check_site.py [--online]"""
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEATURED = [
    "urban-expansion-green-loss-tvm",
    "ernakulam-flood-webgis",
    "lunar-south-pole-ice",
    "weather_gpt",
    "Hyperspectral-and-Thermal",
    "Real-Time-Financial-Fraud-Detection",
]


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.featured_links, self.hrefs, self.bad_imgs = [], [], []
        self._in_featured = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag == "article" and "project" in cls.split() and "featured" in cls.split():
            self._in_featured = 1
        if tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
            if self._in_featured == 1 and "github.com/sebin-droid/" in a["href"]:
                self.featured_links.append(a["href"].rstrip("/").split("/")[-1])
                self._in_featured = 2  # first repo link of the card only
        if tag == "img" and not (a.get("alt") or "").strip():
            self.bad_imgs.append(a.get("src"))

    def handle_endtag(self, tag):
        if tag == "article":
            self._in_featured = 0


def main(online):
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    p = Page()
    p.feed(html)

    assert '<meta name="viewport"' in html, "no viewport meta"
    for text in ("Sebin George", "Data Science", "GIS"):
        assert text in html, f"missing text: {text}"
    n = len(re.findall(r'class="project featured"', html))
    assert n == 6, f"expected 6 featured projects, found {n}"
    assert p.featured_links == FEATURED, f"featured order wrong: {p.featured_links}"
    assert not p.bad_imgs, f"img without alt: {p.bad_imgs}"
    for bad in ("mailto:", "linkedin", "Claude", "Co-Authored"):
        assert bad.lower() not in html.lower(), f"forbidden text: {bad}"
    assert "prefers-color-scheme" in css, "no dark-mode rule"

    if online:
        for url in sorted({h for h in p.hrefs if h.startswith("https://github.com/")}):
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "site-check"})
            code = urllib.request.urlopen(req, timeout=20).status
            assert code == 200, f"{url} -> {code}"
    print("OK")


if __name__ == "__main__":
    main("--online" in sys.argv)
