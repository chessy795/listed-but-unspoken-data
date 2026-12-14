"""The public release is the integration fixture. No private corpora required."""

import base64
import csv
import json
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from spoken_norms import DATA, LANGUAGES, Corpus, folded
from spoken_norms.build import pack
from spoken_norms.validate import _same


def cli(*args, text=""):
    return subprocess.run(
        [sys.executable, "-m", "spoken_norms", "lookup", *args],
        input=text, capture_output=True, encoding="utf-8"
    )


class PublicLookup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.en = Corpus("en")

    def test_one_count_two_ids(self):
        result = self.en.lookup("at the end of the day")
        self.assertEqual(result.match, "exact")
        form, = result.forms
        self.assertEqual([e.id for e in form.entries],
                         ["at the end of the day", "core:at the end of the day"])
        self.assertEqual((form.count, form.videos), (4551, 3291))

    def test_normalize_spacing_but_keep_original_form(self):
        result = self.en.lookup("  Break\tthe\u00a0ICE  ")
        self.assertEqual(result.match, "normalized")
        form, = result.forms
        self.assertEqual((form.item, form.count, form.rate_pm), ("break the ice", 98, 0.3475))
        self.assertEqual((form.ci_low, form.ci_high), (0.2821, 0.4235))
        self.assertEqual((form.written_pm, form.translated_pm, form.forum_pm), (0.204, 0.5297, None))

    def test_unicode_casefold_and_composition(self):
        self.assertEqual(folded("Straße"), folded("STRASSE"))
        self.assertEqual(folded("cafe\u0301"), folded("café"))
        self.assertNotEqual(folded("後"), folded("后"))
        self.assertNotEqual(folded("un po'"), folded("un po"))

    def test_zero_reviewed_zero_and_absent_are_different(self):
        self.assertEqual(self.en.lookup("super trouper").forms[0].evidence, "unobserved")
        self.assertEqual(self.en.lookup("snap, crackle and pop").forms[0].evidence, "corrected_zero")
        for term in ["", "not a phrase 12738"]:
            self.assertEqual(self.en.lookup(term).match, "missing")
            self.assertEqual(self.en.lookup(term).forms, ())

    def test_french_and_portuguese_collisions(self):
        for lang, first, second, count in [
            ("fr", "mesdames et messieurs", "Mesdames et Messieurs", 147),
            ("pt", "pelo amor de Deus", "pelo amor de deus", 293),
        ]:
            with self.subTest(lang=lang):
                corpus = Corpus(lang)
                self.assertEqual(corpus.lookup(first).forms[0].count, count)
                self.assertEqual(corpus.lookup(second).forms[0].count, 0)
                both = corpus.lookup(first.upper())
                self.assertEqual(both.match, "ambiguous")
                self.assertEqual({f.item: f.count for f in both.forms}, {first: count, second: 0})

    def test_cantonese_units_and_comparison_track(self):
        result = Corpus("yue").lookup("冇理由")
        self.assertEqual((result.units, result.unit), (13503201, "characters"))
        self.assertEqual(result.coverage_unit, "videos_or_clips")
        form, = result.forms
        self.assertEqual((form.count, form.videos, form.forum_pm), (267, 255, 21.0083))
        self.assertIsNone(form.written_pm)

    def test_same_form_in_two_languages(self):
        self.assertEqual(Corpus("ja").lookup("一石二鳥").forms[0].count, 14)
        self.assertEqual(Corpus("zh").lookup("一石二鳥").forms[0].count, 7)

    def test_auxiliary_tables_cannot_be_selected(self):
        for lang in ("zh_emilia_nc", "pt_auto_track", "../en"):
            with self.assertRaisesRegex(ValueError, "unknown language"):
                Corpus(lang)

    def test_public_release_totals(self):
        totals = [0, 0, 0, 0]
        for lang in LANGUAGES:
            corpus = Corpus(lang)
            forms = list(corpus.forms.values())
            totals[0] += corpus.rows
            totals[1] += len(forms)
            totals[2] += sum(len(f.entries) > 1 for f in forms)
            totals[3] += sum(len(f.entries) for f in forms)
        self.assertEqual(totals, [138498, 137768, 730, 138498])

    def test_archive_keeps_source_ids_and_counts(self):
        data = json.loads(zlib.decompress(base64.b64decode(pack(self.en))))
        self.assertEqual(len(data["forms"]), 23620)
        rows = [f for f in data["forms"] if f["item"] == "at the end of the day"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]["entries"]), 2)
        self.assertEqual(rows[0]["count"], 4551)

    def test_utf8_stdin_keeps_order_duplicates_and_missing_rows(self):
        proc = cli("yue", "--stdin", "--jsonl", text="\ufeff冇理由\n\n唔知點算\n冇理由\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        records = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["query"] for r in records], ["冇理由", "", "唔知點算", "冇理由"])
        self.assertEqual(records[1]["match"], "missing")
        self.assertEqual(records[0], records[3])

    def test_cli_rejects_conflicting_input(self):
        self.assertEqual(cli("en", "--stdin", "why").returncode, 2)
        self.assertEqual(cli("en").returncode, 2)

    def test_nullable_parquet_values(self):
        self.assertTrue(_same("", None))
        self.assertTrue(_same("False", False))
        self.assertTrue(_same("0.1000", 0.1))
        self.assertFalse(_same("0", None))
        self.assertFalse(_same("", 0))
        self.assertFalse(_same("1", True))
        self.assertFalse(_same("7", "007"))


class CorruptInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (DATA / "en.csv").open(encoding="utf-8", newline="") as fp:
            cls.rows = [row for row in csv.DictReader(fp) if row["item"] == "at the end of the day"]

    def invalid(self, reason, first=None, second=None, *, single=False):
        rows = [dict(self.rows[0], **(first or {})), dict(self.rows[1], **(second or {}))]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "en.csv"
            with path.open("w", encoding="utf-8", newline="") as fp:
                writer = csv.DictWriter(fp, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows[:1] if single else rows)
            with self.assertRaisesRegex(ValueError, reason):
                Corpus("en", path.parent)

    def test_rejects_repeat_id_and_changed_measurement(self):
        self.invalid("duplicate ID", second={"id": self.rows[0]["id"]})
        self.invalid("conflicting evidence", second={"videos": "3279"})
        self.invalid("mixed corpus sizes", second={"spoken_units": "281983451"})

    def test_rejects_dangling_or_one_sided_shared_flags(self):
        self.invalid("without a partner", single=True)
        self.invalid("shared-display", first={"shared_display": "False"})
        self.invalid("shared-display", second={"shared_display": "False"})

    def test_rejects_inconsistent_evidence(self):
        for key, value, message in [
            ("mined", "no", "invalid flag"), ("videos", "4552", "inconsistent video"),
            ("false_match_zeroed", "True", "corrected zero"), ("ci_low", "nan", "confidence"),
            ("spoken_rate_pm", "16.8", "rate disagrees"), ("spoken_units", "0", "denominator"),
            ("alive_3_videos", "False", "coverage flag"), ("id", " ", "empty display"),
        ]:
            with self.subTest(column=key):
                self.invalid(message, first={key: value})


if __name__ == "__main__":
    unittest.main()
