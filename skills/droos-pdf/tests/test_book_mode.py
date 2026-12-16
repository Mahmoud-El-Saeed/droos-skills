#!/usr/bin/env python3
"""Unit tests for book-mode helpers. Run: python3 -m unittest discover -s tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from arabic_quality import classify_text, garble_report, is_garbled  # noqa: E402
import build as build_mod  # noqa: E402
import assemble_book  # noqa: E402
import resolve_toc  # noqa: E402

CLEAN = "الحمد لله رب العالمين والصلاة والسلام على رسول الله ثم أما بعد فإن العلم نافع لصاحبه في دنياه وآخرته " * 3
VOCALIZED = "﴿ٱلْحَمْدُ لِلَّهِ رَبِّ ٱلْعَٰلَمِينَ﴾ قال رسول الله ﷺ العلم نور يهدي صاحبه إلى الحق المبين " * 3
# Broken-encoding style: presentation forms + rare combining marks dominate.
GARBLED = ("اﺣﻟ\u0657مد ﷲ\u065e و\u065fا\u0653\u0655\u0656ص\u0658لا\u0659ة و\u065aا\u065bلس\u065cلا\u065dم "
           "ﻋﻟﯽ رﺳ\u065eو\u065fل ﷲ\u0657 ﺛم أ\u0653ﻣا ﺑﻌد ﻓﺈن اﻟﻌﻟم ﻧاﻓﻊ ﻟﺻﺎﺣﺑﻪ ") * 4


class TestGarbleDetection(unittest.TestCase):
    def test_clean_text_is_clean(self):
        self.assertEqual(classify_text(CLEAN), "TEXT_LAYER_CLEAN")
        self.assertFalse(is_garbled(CLEAN))

    def test_vocalized_text_is_not_garbled(self):
        self.assertEqual(classify_text(VOCALIZED), "TEXT_LAYER_CLEAN")

    def test_broken_encoding_is_garbled(self):
        self.assertEqual(classify_text(GARBLED), "TEXT_LAYER_GARBLED")
        self.assertTrue(is_garbled(GARBLED))
        self.assertGreater(garble_report(GARBLED)["suspicious_chars"], 0)

    def test_scanned_empty_is_scanned(self):
        self.assertEqual(classify_text(""), "SCANNED")
        self.assertEqual(classify_text("قصير"), "SCANNED")


class TestAidStripping(unittest.TestCase):
    BODY = ("<p>أصل</p>\n<!-- @aid:table --><div class=\"table-wrap\">إيضاح</div><!-- /@aid -->\n"
            "<p>أصل ثانٍ</p>\n<!-- @aid:mindmap --><div class=\"mindmap\">خريطة</div><!-- /@aid -->")

    def test_count_and_strip(self):
        self.assertEqual(build_mod.count_aid_blocks(self.BODY), 2)
        stripped = build_mod.strip_aid_blocks(self.BODY)
        self.assertNotIn("إيضاح", stripped)
        self.assertNotIn("خريطة", stripped)
        self.assertIn("أصل ثانٍ", stripped)


class TestBookPaginationDefaults(unittest.TestCase):
    def test_lesson_defaults_force_breaks(self):
        css = build_mod.options_css({}, 3, book=False)
        self.assertIn(".section{break-before:page", css)

    def test_book_defaults_flow_continuously(self):
        css = build_mod.options_css({}, 3, book=True)
        self.assertNotIn(".section{break-before:page", css)
        self.assertIn(".title-page{break-after:page", css)
        self.assertIn("orphans:2", css)
        self.assertIn(".table-wrap{break-inside:auto", css)

    def test_book_meta_detection(self):
        self.assertTrue(build_mod.is_book_meta({"output_mode": "book"}))
        self.assertTrue(build_mod.is_book_meta({"length_profile": "book"}))
        self.assertFalse(build_mod.is_book_meta({"length_profile": "standard"}))


class TestAssembleBook(unittest.TestCase):
    def test_missing_fragment_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = {"fragments": ["nope.html"]}
            with self.assertRaises(SystemExit):
                assemble_book.assemble(manifest, Path(tmp))

    def test_collection_inserts_part_titles_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.html").write_text("<p>أول</p>", encoding="utf-8")
            (base / "b.html").write_text("<p>ثانٍ</p>", encoding="utf-8")
            manifest = {"mode": "collection", "books": [
                {"id": "b1", "title": "الكتاب الأول", "fragments": ["a.html"]},
                {"id": "b2", "title": "الكتاب الثاني", "fragments": ["b.html"]},
            ]}
            out = assemble_book.assemble(manifest, base)
            self.assertLess(out.index("الكتاب الأول"), out.index("<p>أول</p>"))
            self.assertLess(out.index("<p>أول</p>"), out.index("الكتاب الثاني"))


class TestResolveToc(unittest.TestCase):
    def test_heading_page_skips_toc_pages(self):
        toc_pages = resolve_toc.norm_ar("فهرس الكتاب المقدمة تعريف السلفية نشأة المصطلح")
        body = resolve_toc.norm_ar("مقدمة بعد الحمد لله والصلاة والسلام")
        pages = [toc_pages, toc_pages, body]
        start = resolve_toc.heading_search_start(
            pages, [resolve_toc.norm_ar("المقدمة"), resolve_toc.norm_ar("تعريف السلفية")])
        self.assertEqual(start, 2)
        self.assertEqual(resolve_toc.find_heading_page("المقدمة", pages, start), 3)


if __name__ == "__main__":
    unittest.main()
