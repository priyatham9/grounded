"""Checks docs/references-paper.csv against docs/paper.html and the README."""
import csv
from tools import build_paper
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"verified", "corrected", "unreachable", "unsupported-claim", "metadata-only", "unchecked"}


class ReferencesLedger(unittest.TestCase):
    def setUp(self):
        with open(ROOT / "docs" / "references-paper.csv", encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f))

    def test_keys_match_paper(self):
        html = (ROOT / "docs" / "paper.html").read_text(encoding="utf-8")
        i = html.index('<h2 id="references"')
        keys = re.findall(r'<div class="ref" id="ref-([^"]+)"', html[i:])
        self.assertEqual(sorted(keys), sorted(r["key"] for r in self.rows))

    def test_status_values(self):
        for r in self.rows:
            self.assertIn(r["status"], STATUSES, r["key"])

    def test_checked_rows_have_a_source(self):
        for r in self.rows:
            if r["status"] != "unchecked":
                self.assertTrue(r["checked_via"].strip(), r["key"])

    def test_readme_counts(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        n = lambda s: sum(1 for r in self.rows if r["status"] == s)
        self.assertIn("%d of the %d were re-checked" % (len(self.rows) - n("unchecked"), len(self.rows)), readme)
        self.assertIn("%d verified, %d corrected, %d with a reworded sentence" % (n("verified"), n("corrected"), n("unsupported-claim")), readme)


class StandaloneAudit(unittest.TestCase):
    """Check the shipped reader-facing output, not just the paper template."""
    def test_scope_matches_ledger_and_reference_targets(self):
        with (ROOT / "docs/references-osha.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        page = (ROOT / "docs/paper-osha.html").read_text(encoding="utf-8")
        keys = [r["key"] for r in rows]
        self.assertCountEqual(keys, re.findall(r'<div class="ref" id="ref-([^"]+)"', page))
        self.assertEqual(len(keys), len(set(keys)))
        for row in rows:
            self.assertTrue(row["checked_via"].strip() and row["claim_supported"].strip(), row["key"])
        banner = build_paper.status_banner_osha(len(rows), page.count('class="ref-note"'), 0)
        section = banner[banner.index("<li><strong>Citations."):banner.index("</ul>", banner.index("<li><strong>Citations."))]
        self.assertIn(section, page)
        footer = build_paper.PROFILES["OSHA_PAPER.md"]["refs_note"]
        self.assertIn(footer, page[page.index('<footer class="footer">'):])
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("covers %d references" % len(rows), readme)

    def test_indirect_example_and_limitations_are_visible(self):
        with (ROOT / "docs/references-osha.csv").open(encoding="utf-8", newline="") as f:
            rows = {r["key"]: r for r in csv.DictReader(f)}
        self.assertIn("secondary", rows["tucker2000"]["resolves"])
        self.assertIn("WorldCat", rows["tucker2000"]["checked_via"])
        self.assertIn("chapter title", rows["tucker2000"]["claim_supported"])
        self.assertTrue(any("partly" in row["claim_supported"].lower() for row in rows.values()))
        page = (ROOT / "docs/paper-osha.html").read_text(encoding="utf-8")
        self.assertIn('href="#ref-tucker2000"', page)
        self.assertIn("not the chapter text", page)
        self.assertIn("Internal links do not establish", page)
        for path in ("docs/paper-osha.html", "README.md"):
            body = " ".join((ROOT / path).read_text(encoding="utf-8").lower().split())
            for overclaim in ("each checked against a primary", "every reference below was checked against a primary",
                              "the citing sentence matches the source", "the sentence citing it says what the source says",
                              "all 45 references were re-verified"):
                self.assertNotIn(overclaim, body, path)


if __name__ == "__main__":
    unittest.main()
