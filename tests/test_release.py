"""Validate the actual production build, all internal links and release integrity."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

def read(path):
    return json.loads((DIST / path).read_text(encoding="utf-8"))

def file_for(path):
    f = DIST / path.lstrip("/")
    return f / "index.html" if path.endswith("/") or f.is_dir() else f

class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href","src","action") and value and value.startswith("/") and not value.startswith("//"):
                self.links.append(urlsplit(value).path)

class Release(unittest.TestCase):
    def test_all_links_and_assets(self):
        destinations=set()
        for p in DIST.rglob("*.html"):
            parser=LocalLinks()
            parser.feed(p.read_text(encoding="utf-8"))
            destinations.update(parser.links)
        broken=sorted(p for p in destinations if not file_for(p).is_file())
        self.assertEqual(broken,[])

    def test_public_counts_have_matching_pages(self):
        manifest=read("discovery/manifest.json")
        docs=read("discovery/search.json")["entries"]
        self.assertEqual(len({x["path"] for x in docs}),len(docs))
        self.assertTrue(all(file_for(x["path"]).is_file() for x in docs))
        self.assertEqual(sum(x["path"].startswith("/ideas/") for x in docs),manifest["knowledge_entries"])
        self.assertGreaterEqual(manifest["knowledge_entries"],90)
        self.assertEqual(manifest["sections"],18)
        self.assertEqual(set(manifest["by_section"]),set(map(str,range(2,19))))
        self.assertGreaterEqual(min(manifest["by_section"].values()),5)
        self.assertEqual(manifest["poet_profiles"],36)
        self.assertEqual(len(list((DIST/"authors").glob("*/index.html"))),manifest["poet_profiles"])
        self.assertIn("<h1>Relationships</h1>",file_for("/sections/14/").read_text())
        self.assertIn("<h1>Intellectual Concepts</h1>",file_for("/sections/15/").read_text())
        self.assertIn("<h1>Paradoxes</h1>",file_for("/sections/16/").read_text())

    def test_graph_public_routes(self):
        graph=read("discovery/graph.json")
        nodes={x["path"] for x in graph["nodes"]}
        self.assertTrue(all(file_for(p).is_file() for p in nodes))
        edges=[(e["from"],e["to"],e["label"]) for e in graph["edges"]]
        self.assertEqual(len(set(edges)),len(edges))
        self.assertTrue(all(a in nodes and b in nodes and a!=b and label for a,b,label in edges))
        self.assertIn(("/poetry/ghalib-8b037f2243e27acd/","/ideas/stoicism/","contrasts with"),edges)
        self.assertEqual(read("discovery/manifest.json")["typed_edges"],len(edges))

    def test_poetry_statistics_and_hindi_view(self):
        meta=read("discovery/manifest.json"); inventory=read("poetry/coverage.json")
        complete=[r for r in inventory["entries"] if r["complete_draft"]]
        self.assertEqual(meta["complete_poetry_drafts"],len(complete))
        self.assertGreaterEqual(len(complete),35)
        self.assertEqual(meta["interactive_word_occurrences"],sum(r["interactive_words"] for r in inventory["entries"]))
        self.assertEqual(meta["pending_poetry_records"], inventory["records"]-len(complete))
        self.assertTrue(all(x["interactive_words"] == x["expected_words"] for x in complete))

    def test_learning_and_private_tools_are_wired(self):
        learn=file_for("/learn/").read_text()
        self.assertEqual(learn.count('class="rt-quiz card"'),4)
        self.assertEqual(learn.count('class="rt-choice"'),36)
        self.assertIn('data-rt-export',file_for("/saved/").read_text())
        self.assertIn('id="save-vocabulary"',file_for("/poetry/ghalib-8b037f2243e27acd/").read_text())

if __name__=="__main__":
    unittest.main()
