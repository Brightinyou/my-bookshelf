"""제목은 파일 이름이 아니라 글의 원래 제목으로 (2026-12-15 연구자 요청).

연구자 결정: 원제를 쓰고, 원서(외국어 글)면 괄호에 한글 번역을 붙인다 —
«Technique and the Opening Chapters of Genesis(기술과 창세기의 첫 장들)».
못 박는 것: 원문 첫머리에 실제로 적힌 제목만 받는다, 확인되지 않으면 파일 이름으로
돌아간다, 결과는 전체요약에 적어 두어 한 번만 묻는다.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from services import work_title as wt

EN = ("ESSAY 8\nTechnique\nand the Opening Chapters of Genesis\nJacques Ellul\n"
      + "It is always unsettling to discover the influence exercised by sociological trends. " * 12)
KO = "기술 시대의 교회와 신앙\n홍길동 지음\n" + "기술은 인간의 삶을 바꾸어 놓았고 교회도 그 영향을 받는다. " * 30
REAL = "Technique and the Opening Chapters of Genesis"


class WorkTitleTest(unittest.TestCase):
    def test_foreign_work_original_first_then_korean_in_parentheses(self):
        got = wt.find("기술과 창세기 서두_자크 엘륄_1984", EN,
                      ask=lambda s, h, t: {"original": REAL, "translated": "기술과 창세기의 첫 장들"})
        self.assertEqual(got, REAL + "(기술과 창세기의 첫 장들)")

    def test_title_broken_over_lines_in_the_source_is_still_found(self):
        self.assertTrue(wt.verified(REAL, EN))          # 원문에서는 두 줄로 나뉘어 있다

    def test_korean_work_keeps_its_title_without_parentheses(self):
        got = wt.find("파일이름_홍길동", KO,
                      ask=lambda s, h, t: {"original": "기술 시대의 교회와 신앙", "translated": "Church in the Age of Technique"})
        self.assertEqual(got, "기술 시대의 교회와 신앙")

    def test_title_not_printed_in_the_source_is_rejected(self):
        for bad in ("Technology and the Book of Genesis", "The Technological Society", "", "기술과 창세기 서두"):
            self.assertEqual(wt.find("x", EN, ask=lambda s, h, t, b=bad: {"original": b, "translated": "번역"}), "", bad)

    def test_ai_failure_or_garbage_falls_back_to_file_name(self):
        def boom(s, h, t):
            raise RuntimeError("AI not connected")
        self.assertEqual(wt.find("x", EN, ask=boom), "")
        self.assertEqual(wt.find("x", EN, ask=lambda s, h, t: "not json"), "")
        self.assertEqual(wt.find("x", "too short", ask=lambda s, h, t: {"original": "too short"}), "")

    def test_ensure_remembers_in_the_overview_and_asks_once(self):
        with tempfile.TemporaryDirectory() as d:
            ov = Path(d) / "책_전체요약.md"
            ov.write_text("---\nbook: 파일이름\nauthor: 자크 엘륄\ncategory: 신학자\n---\n> **요약:** 본문\n", encoding="utf-8")
            ask = mock.Mock(return_value={"original": REAL, "translated": "기술과 창세기의 첫 장들"})
            with mock.patch.object(wt, "_source_head", return_value=EN):
                first = wt.ensure("ws", "파일이름", "", ov, ask=ask)
            self.assertEqual(first, REAL + "(기술과 창세기의 첫 장들)")
            from services.chapters import load_overview_file
            saved = load_overview_file(ov)
            self.assertEqual(saved["title"], first)
            self.assertEqual(saved["author"], "자크 엘륄")          # 다른 줄은 그대로
            again = mock.Mock()
            self.assertEqual(wt.ensure("ws", "파일이름", saved["title"], ov, ask=again), first)
            again.assert_not_called()

    def test_exports_prefer_the_work_title_over_the_file_name(self):
        base = Path(wt.__file__).parent
        for name in ("hwpx_export.py", "docx_export.py"):
            self.assertIn('fm.get("work_title") or fm.get("title")', (base / name).read_text(encoding="utf-8"))
        wiki = (base / "wiki.py").read_text(encoding="utf-8")
        self.assertIn('f"# {shown_title}"', wiki)
        self.assertIn('f"title: {stem}"', wiki)           # 노트 이름·링크가 기대는 값은 그대로
        prompt = (base.parent / "chapter_wiki.py").read_text(encoding="utf-8")
        self.assertIn("«원제({tgt} 번역)»", prompt)

    def test_quotes_inside_the_title_are_kept(self):
        src = "Dorothee Sölle\nStellvertretung\nEin Kapitel Theologie nach dem „Tode Gottes“\n" + "Wer bin ich, fragt der Mensch. " * 12
        real = "Stellvertretung. Ein Kapitel Theologie nach dem „Tode Gottes“"
        for given in (real, f'"{real}"', f"«{real}»"):
            self.assertEqual(wt.find("s", src, ask=lambda s, h, t: {"original": given, "translated": "“대리”"}), real + "(대리)")

    def test_long_title_does_not_hide_the_lines_after_it(self):
        """제목 줄이 길어도 저자·출판사·모델을 놓치지 않는다 (앞 400자만 보던 자리)."""
        from services import author_name
        from services.chapters import load_overview_file
        with tempfile.TemporaryDirectory() as d:
            ov = Path(d) / "책_전체요약.md"
            ov.write_text("---\ntitle: " + "Long Title " * 18 + "\nbook: " + "긴 파일 이름 " * 24
                          + "\nauthor: 자크 엘륄\ncategory: 신학자\npublished: 1984\npublisher: \"뉴욕: 어떤 출판사\""
                          "\nmodel: opus\n---\n> **요약:** 요약\n\nauthor: 본문 줄\n", encoding="utf-8")
            author_name._remember(ov, "자크 엘륄", "자크 엘륄(Jacques Ellul)")
            got = load_overview_file(ov)
            self.assertEqual((got["author"], got["category"], got["published_date"], got["publisher"], got["model"]),
                             ("자크 엘륄(Jacques Ellul)", "신학자", "1984", "뉴욕: 어떤 출판사", "opus"))
            self.assertIn("author: 본문 줄", ov.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
