"""외국인 저자 이름에 원어 표기 붙이기 (2026-12-15).

연구자 요청: 한글 문서의 저자 줄에 «자크 엘륄(Jacques Ellul)»처럼 알파벳 이름까지.
못 박는 것: 원문에 실제로 적힌 철자만 받는다(지어낸 이름 금지), 한국어 책에는 묻지
않는다, 이미 원어가 붙은 이름은 건드리지 않는다, 물어본 결과는 전체요약에 적어 둔다.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from services import author_name as an

EN = ("ESSAY 8\nTechnique\nand the Opening Chapters of Genesis\nJacques Ellul\n"
      + "It is always unsettling to discover the influence exercised by sociological trends. " * 12)
DE = ("Stellvertretung\nEin Kapitel Theologie nach dem Tode Gottes\nDorothee Sölle\nKreuz-Verlag\n"
      + "Wer bin ich? Diese Frage stellt sich dem Menschen immer wieder aufs Neue. " * 12)
KO = "기술과 창세기\n홍길동 지음\n" + "기술은 인간의 삶을 바꾸어 놓았고 교회도 그 영향을 받는다. " * 30


class AuthorOriginalTest(unittest.TestCase):
    def test_spelling_found_in_the_source_is_appended(self):
        self.assertEqual(an.find_original("자크 엘륄", EN, ask=lambda a, h: "Jacques Ellul"), "Jacques Ellul")
        self.assertEqual(an.join("자크 엘륄", "Jacques Ellul"), "자크 엘륄(Jacques Ellul)")

    def test_accents_and_case_do_not_block_a_real_name(self):
        self.assertEqual(an.find_original("도로테 죌레", DE, ask=lambda a, h: "Dorothee Sölle"), "Dorothee Sölle")
        self.assertTrue(an.verified("DOROTHEE SOELLE".replace("OE", "Ö"), DE))

    def test_a_name_the_source_does_not_contain_is_rejected(self):
        # AI 가 그럴듯하게 지어낸 철자 — 원문에 없으면 싣지 않는다.
        self.assertEqual(an.find_original("자크 엘륄", EN, ask=lambda a, h: "Jacques Elul"), "")
        self.assertEqual(an.find_original("자크 엘륄", EN, ask=lambda a, h: "Jacques Ellul, 1912-1994 (French)"), "")
        self.assertEqual(an.find_original("자크 엘륄", EN, ask=lambda a, h: ""), "")

    def test_korean_book_is_never_asked(self):
        ask = mock.Mock(return_value="Hong Gildong")
        self.assertEqual(an.find_original("홍길동", KO, ask=ask), "")
        ask.assert_not_called()

    def test_name_that_already_has_latin_letters_is_left_alone(self):
        ask = mock.Mock()
        self.assertEqual(an.find_original("도로테 죌레(Dorothee Sölle)", DE, ask=ask), "")
        self.assertEqual(an.find_original("Jacques Ellul", EN, ask=ask), "")
        ask.assert_not_called()

    def test_ai_failure_keeps_the_export_going(self):
        def boom(a, h):
            raise RuntimeError("AI not connected")
        self.assertEqual(an.find_original("자크 엘륄", EN, ask=boom), "")

    def test_ensure_writes_the_result_back_so_it_is_asked_once(self):
        with tempfile.TemporaryDirectory() as d:
            ov = Path(d) / "책_전체요약.md"
            ov.write_text("---\nbook: 책\nauthor: 자크 엘륄\ncategory: 신학자\n---\n> **요약:** 본문\n", encoding="utf-8")
            ask = mock.Mock(return_value="Jacques Ellul")
            with mock.patch.object(an, "_source_head", return_value=EN):
                self.assertEqual(an.ensure("ws", "책", "자크 엘륄", ov, ask=ask), "자크 엘륄(Jacques Ellul)")
            self.assertIn("author: 자크 엘륄(Jacques Ellul)\n", ov.read_text(encoding="utf-8"))
            self.assertIn("> **요약:** 본문", ov.read_text(encoding="utf-8"))
            # 다음 번에는 이미 원어가 붙어 있어 묻지 않는다.
            from services.chapters import load_overview_file
            again = mock.Mock()
            with mock.patch.object(an, "_source_head", return_value=EN):
                self.assertEqual(an.ensure("ws", "책", load_overview_file(ov)["author"], ov, ask=again),
                                 "자크 엘륄(Jacques Ellul)")
            again.assert_not_called()

    def test_prompts_ask_for_the_original_spelling(self):
        src = (Path(an.__file__).parent.parent / "chapter_wiki.py").read_text(encoding="utf-8")
        self.assertEqual(src.count("자크 엘륄(Jacques Ellul)"), 2)      # 장 요약·전체요약 지시문 둘 다


if __name__ == "__main__":
    unittest.main()
