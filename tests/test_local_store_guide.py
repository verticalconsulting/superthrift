"""Structural checks for the Jackson-metro / Flowood local store guide."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path: Path):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.links = []
        self._anchor = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self._anchor = [attrs.get("href", ""), ""]

    def handle_data(self, data):
        self.text.append(data)
        if self._anchor is not None:
            self._anchor[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._anchor is not None:
            self.links.append(tuple(self._anchor))
            self._anchor = None


class LocalStoreGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "jackson-thrift-stores.html"
        cls.html = cls.path.read_text(encoding="utf-8")
        cls.page = Page(cls.path)

    def test_local_search_target_and_canonical(self):
        self.assertIn("<title>Thrift Stores Near Flowood, MS | SuperThrift</title>", self.html)
        self.assertIn('href="https://superthriftdeals.org/jackson-thrift-stores"', self.html)
        self.assertEqual(len(re.findall(r"<h1\b", self.html, re.I)), 1)
        self.assertIn("Looking for a thrift store near Flowood?", self.html)
        self.assertIn("Thrift Stores Near Flowood and Jackson, MS", self.html)

    def test_only_confirms_real_stores_and_warns_not_flowood(self):
        for fact in (
            "434 N Bierdeman Rd", "Pearl, MS 39208",
            "6787 S Siwell Rd STE D", "Byram, MS 39272",
            "Monday–Saturday, 8:00 AM–6:00 PM", "Sunday: Closed",
            "The listed store addresses are not in Flowood",
        ):
            self.assertIn(fact, self.html)
        self.assertNotRegex(self.html, r"Flowood[^<]{0,80}(?:Rd|Road|St|Street|Suite|MS 39\d{3})")
        self.assertIn("a specific piece, price, or in-stock item is not guaranteed", self.html)

    def test_store_details_map_phone_and_next_steps(self):
        links = [href for href, _ in self.page.links]
        for href in (
            "/pearl-thrift-store", "/byram-thrift-store", "/donate",
            "tel:6017683532",
            "https://maps.google.com/?q=434+N+Bierdeman+Rd+Pearl+MS+39208",
            "https://maps.google.com/?q=6787+S+Siwell+Rd+STE+D+Byram+MS+39272",
        ):
            self.assertIn(href, links)

    def test_homepage_and_sitemap_discover_the_guide(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/jackson-thrift-stores"', home)
        sitemap = ET.parse(ROOT / "sitemap.xml")
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        urls = [el.text for el in sitemap.findall("sm:url/sm:loc", ns)]
        target = "https://superthriftdeals.org/jackson-thrift-stores"
        self.assertEqual(urls.count(target), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
