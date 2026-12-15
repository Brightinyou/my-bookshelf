# -*- coding: utf-8 -*-
"""머리말·서론·부록에는 번호가 없고 책의 1장이 01이어야 한다 — 실제 책 제목들로."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unicodedata
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import config as cfg
import chapter_wiki as cw
from services import epub_export, numbering, wiki


def H(*stems):
    return numbering.headings([(numbering.file_number(s), s.split("_", 1)[1]) for s in stems])


class Headings(unittest.TestCase):
    def test_front_and_back_matter(self):
        self.assertEqual(
            H("01_머리말", "02_Einleitung - Unterwegs zur Identität",
              "03_Stellvertretung und Ersatz - Das Vorverständnis", "04_Zwischen Magie und Ersatz",
              "05_Der Stellvertreter", "06_Leseratschläge"),
            ["머리말", "Einleitung - Unterwegs zur Identität",
             "01. Stellvertretung und Ersatz - Das Vorverständnis", "02. Zwischen Magie und Ersatz",
             "03. Der Stellvertreter", "Leseratschläge"])
        self.assertEqual(
            H("00_머리말", "01_옮긴이의 말", "02_서문", "03_제1강", "07_해설 - 레비나스의 철학 (강영안)", "08_관계문헌"),
            ["머리말", "옮긴이의 말", "서문", "01. 제1강", "해설 - 레비나스의 철학 (강영안)", "관계문헌"])
        self.assertEqual(
            H("00_머리말", "01_한글판 출판에 즈음하여", "02_머리말", "03_AI란 무엇인가", "04_공동 저자"),
            ["머리말", "한글판 출판에 즈음하여", "머리말", "01. AI란 무엇인가", "공동 저자"])

    def test_doubled_file_numbers(self):
        self.assertEqual(
            H("01_1. 서론 · 기술을 묻다", "02_2. 1장 · 기술철학의 정체성 찾기", "03_3. 2장 · 고전적 기술철학", "04_4. 결론 · 인간의 자리"),
            ["서론 · 기술을 묻다", "01. 기술철학의 정체성 찾기", "02. 고전적 기술철학", "결론 · 인간의 자리"])
        self.assertEqual(
            H("01_1. 서론  디지털 교회론", "02_2. 1. 미디어화된 에클레시아", "03_3. 2. 교회의 온라인 활동"),
            ["서론  디지털 교회론", "01. 미디어화된 에클레시아", "02. 교회의 온라인 활동"])
        self.assertEqual(H("01_1. 왜 인공지능윤리인가", "02_2. 로봇은"), ["01. 왜 인공지능윤리인가", "02. 로봇은"])

    def test_introduction_numbered_by_the_book_is_a_chapter(self):
        self.assertEqual(H("01_1. 1 Introduction", "02_2. 2 Three challenges", "03_3. 3 Conclusion"),
                         ["01. Introduction", "02. Three challenges", "03. Conclusion"])
        self.assertEqual(H("01_I. 서론", "02_II. 본회퍼의 교회"), ["01. 서론", "02. 본회퍼의 교회"])

    def test_real_chapter_titles_are_kept(self):
        for t in ("Introduction to Ethics", "Notes from Underground", "서문시장의 역사", "해설이 있는 설교",
                  "후기 스콜라철학", "Register-based machines", "Schlussfolgerungen der KI"):
            self.assertFalse(numbering.is_unnumbered(t), t)


class Titles(unittest.TestCase):
    def test_bilingual(self):
        b = numbering.bilingual
        self.assertEqual(b("02. Zwischen Magie und Ersatz", "주술과 대체 사이"), "02. Zwischen Magie und Ersatz (주술과 대체 사이)")
        self.assertEqual(b("Appropriating World", "04_세계 전유(Appropriating World)"), "Appropriating World (세계 전유)")
        self.assertEqual(b("머리말", ""), "머리말")
        self.assertEqual(b("01. Things", "Things"), "01. Things")
        self.assertEqual(b("01. Things (사물들)", "사물들"), "01. Things (사물들)")

    def test_sidecar(self):
        with tempfile.TemporaryDirectory() as d:
            ch = Path(d) / "03_Things and Their Makers.txt"
            numbering.save_translated_title(ch, " 사물과\n제작자 ")
            self.assertEqual(numbering.translated_title(ch), "사물과 제작자")
            numbering.save_translated_title(ch, "다른 번역")
            self.assertEqual(numbering.translated_title(ch), "사물과 제작자")
            self.assertEqual(numbering.translated_title(Path(d) / "02_Things and Their Makers.txt"), "사물과 제작자")
            self.assertEqual(numbering.translated_title(Path(d) / "02_Their Makers.txt"), "")
            ko = Path(d) / "01_첫째 장.txt"
            for bad in ("번역", None, 3):
                numbering.save_translated_title(ko, bad)
            self.assertEqual(numbering.translated_title(ko), "")

    def test_epub(self):
        with tempfile.TemporaryDirectory() as d:
            book = Path(d) / "ch" / "Buch"
            book.mkdir(parents=True)
            (book / "01_Der Stellvertreter.txt").write_text("Ein Kapitel Theologie. " * 40, encoding="utf-8")
            (book / "01_Der Stellvertreter_title_ko.txt").write_text("대리자", encoding="utf-8")
            with mock.patch.object(cfg, "CHAPTERS_DIR", Path(d) / "ch"):
                ok, msg = epub_export.build_epub_from_chapters("default", "Buch", Path(d) / "out")
            self.assertTrue(ok, msg)
            with zipfile.ZipFile(next((Path(d) / "out").glob("*.epub"))) as z:
                for name in ("OEBPS/nav.xhtml", "OEBPS/toc.ncx", "OEBPS/text/chap001.xhtml"):
                    self.assertIn("Der Stellvertreter (대리자)", z.read(name).decode("utf-8"))


class Notes(unittest.TestCase):
    def test_wiki_note(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d) / "ch", Path(d) / "out"
            (root / "책").mkdir(parents=True)
            for s in ("00_머리말", "01_첫 장", "02_Das Ende", "03_부록"):
                (root / "책" / f"{s}.txt").write_text("본문", encoding="utf-8")
                (root / "책" / f"{s}_wiki.md").write_text(f"> **요약:** {s} 요약\n\n## 개요\n글\n", encoding="utf-8")
            (root / "책" / "02_Das Ende_title_ko.txt").write_text("끝", encoding="utf-8")
            (root / "책" / "책_전체요약.md").write_text("---\nbook: 책\n---\n> **요약:** 전체\n\n소개\n", encoding="utf-8")
            with mock.patch.object(cfg, "CHAPTERS_DIR", root), \
                 mock.patch.object(cw.gw, "mark_done"), \
                 mock.patch("services.book_diagram.generate", return_value=""), \
                 mock.patch.object(cw, "generate_overview", return_value={"summary": "전체", "intro": "소개"}):
                ok, msg = wiki.build_wiki_from_chapter_summaries("default", "책", wiki_dir=out)
            self.assertTrue(ok, msg)
            self.assertIn("\nsource: 책.txt\n", Path(msg).read_text(encoding="utf-8"))       # 원본이 없으면 TXT 그대로
            heads = [ln for ln in Path(msg).read_text(encoding="utf-8").splitlines()
                     if ln in ("## 머리말", "## 01. 첫 장", "## 02. Das Ende (끝)", "## 부록")]
            self.assertEqual(heads, ["## 머리말", "## 01. 첫 장", "## 02. Das Ende (끝)", "## 부록"])

    def test_source_is_the_original_file_not_the_converted_txt(self):
        import source_metadata as smeta
        with tempfile.TemporaryDirectory() as d, mock.patch.object(cfg, "PDF_DIR", Path(d)):
            self.assertEqual(smeta.original_name("책_저자"), "책_저자.txt")
            (Path(d) / "책_저자.docx").write_bytes(b"x")
            self.assertEqual(smeta.original_name("책_저자"), "책_저자.docx")
            (Path(d) / "하위").mkdir()
            (Path(d) / "하위" / unicodedata.normalize("NFD", "책_저자.pdf")).write_bytes(b"x")      # 맥에서 온 이름
            self.assertEqual(smeta.original_name("책_저자"), "책_저자.pdf")


if __name__ == "__main__":
    unittest.main()
