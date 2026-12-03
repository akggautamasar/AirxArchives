"""Regression tests for the static Hindi reader; run build_site.py first."""
import json
import unittest
from pathlib import Path
from html.parser import HTMLParser
from hindi_reader import interactive_line

POETRY = Path(__file__).resolve().parents[1] / "dist/poetry"

class Buttons(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.words = []
        self.feed(markup)
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and attrs.get("class") == "word":
            self.words.append(attrs)

class HindiReaderTests(unittest.TestCase):
    def test_unaligned_text_does_not_get_shifted_glosses(self):
        result, count = interactive_line("other", 0, ["دل", "ہے"], "दिल", "Dil", ["हृदय", "है"])
        self.assertEqual((result, count), ("दिल", 0))

    def test_hindi_punctuation_and_izafat_preserved(self):
        result, total = interactive_line("other", 0, ["دلِ","ناداں"], "दिल-ए-नादाँ?", "Dil-e-naadaan?", ["हृदय", "भोला"])
        self.assertEqual(total, 2)
        self.assertIn("</button>-ए-<button", result)
        self.assertTrue(result.endswith("?"))
        self.assertEqual(Buttons(result).words[1]["data-roman"], "naadaan")

    def test_every_complete_draft_has_interactive_glosses(self):
        report = json.loads((POETRY / "coverage.json").read_text())
        complete = [x for x in report["entries"] if x["complete_draft"]]
        self.assertGreaterEqual(len(complete), 15)
        for row in complete:
            with self.subTest(row["id"]):
                self.assertEqual(row["expected_words"], row["contextual_words"])
                self.assertEqual(row["expected_words"], row["interactive_words"])
                markup = (POETRY / row["id"] / "index.html").read_text()
                self.assertIn('<html lang="hi">', markup)
                self.assertNotIn('data-script=', markup)
                self.assertNotIn('lang="ur"', markup)
                self.assertNotIn('id="meaning-en"', markup)
                words = Buttons(markup).words
                self.assertTrue(words)
                self.assertTrue(all(w["data-hi"] and w["data-roman"] for w in words))

    def test_exact_glosses_for_repeated_word(self):
        markup = (POETRY / "ghalib-8b037f2243e27acd/index.html").read_text()
        words = Buttons(markup).words
        glosses = {w["data-hi"] for w in words if w["data-roman"]=="nikle"}
        self.assertTrue({"पूरे हुए","प्राण छूट जाएँ"}.issubset(glosses))

    def test_faraz_reading_guides_are_link_only_and_discoverable(self):
        data = json.loads((POETRY.parents[1] / "data/poetry/collections/ahmad-faraz.json").read_text())
        root = POETRY / "ahmad-faraz"
        catalogue = (root / "index.html").read_text()
        search = (POETRY.parent / "discovery/search.json").read_text()
        self.assertIn("/poetry/ahmad-faraz/", (POETRY / "index.html").read_text())
        self.assertEqual({w["kind"] for w in data["works"]}, {"ghazal", "nazm"})
        self.assertGreaterEqual(len(data["works"]), 12)
        for entry in data["works"]:
            with self.subTest(entry["id"]):
                path = f"/poetry/ahmad-faraz/{entry['id']}/"
                self.assertIn(path, catalogue)
                self.assertIn(path, search)
                markup = (root / entry["id"] / "index.html").read_text()
                self.assertIn('<html lang="hi">', markup)
                self.assertIn(entry["source"], markup)
                self.assertNotIn('class="verse-line"', markup)
                self.assertEqual(len(Buttons(markup).words), len(entry["words"]))

    def test_pending_record_does_not_pretend_to_be_hindi(self):
        markup = (POETRY / "ghalib-e837ba0a537f80d2/index.html").read_text()
        self.assertNotIn('class="verse-line"', markup)
        self.assertNotIn('lang="ur"', markup)
        self.assertIn('अभी तैयार नहीं हैं', markup)

if __name__ == "__main__":
    unittest.main()
