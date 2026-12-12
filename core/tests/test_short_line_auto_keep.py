"""짧은 줄 자동 원문 유지 + 부분완료 문구 (2026-12-12).

실측(Sölle 『Stellvertretung』 3장, claude_cli:opus): 175단락 가운데 OCR 찌꺼기 «I 11»
하나가 실패로 남아 장이 «부분완료»에 갇혔다. AI 가 그 줄을 그대로 돌려줬고, 다시 해도
같았다. 문구는 «다시 시작하면 성공한 문단은 재사용합니다»뿐이라 풀 길을 알려 주지 않았다.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from services import translate as tr


class WordlessFragmentTest(unittest.TestCase):
    def test_letters_and_roman_numerals_are_preserved_without_asking_ai(self):
        for s in ("I 11", "IV 3", "a)", "II.", "7^", "§ 4 b", "X"):
            self.assertEqual(tr.skip_reason(s), "숫자·기호 보존", s)

    def test_real_words_are_still_translated(self):
        for s in ("Einleitung", "I. Einleitung", "Maya.", "序", "Der Stellvertreter", "Mix 3"):
            self.assertIsNone(tr.skip_reason(s), s)


class ShortEchoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "01_Test.txt"
        for p in (patch.object(tr, "target_language", return_value="ko"),
                  patch.object(tr, "needs_translation", return_value=True),
                  patch.object(tr, "should_drop_paragraph", return_value=False),
                  patch.object(tr, "should_skip_translation", return_value=False),
                  patch.object(tr, "_split_paragraphs_robust", side_effect=lambda text: text.split("\n\n")),
                  patch.object(tr, "translate_title", return_value="시험"),
                  patch.object(tr, "append_log")):
            p.start()
            self.addCleanup(p.stop)

    def _run(self, text, answers):
        self.path.write_text(text, encoding="utf-8")
        with patch.object(tr, "translate", side_effect=lambda p, *a, **k: answers(p)):
            return tr.translate_one_chapter(self.path, "claude_cli:opus")

    def test_short_line_echoed_by_ai_is_kept_and_chapter_completes(self):
        ok, msg = self._run("First complete sentence here.\n\nSdileiermacher",
                            lambda p: p if p == "Sdileiermacher" else "첫 번째 완성된 문장이다.")
        self.assertTrue(ok, msg)
        self.assertIn("짧은 줄 1개", msg)
        self.assertEqual(tr.translation_status(self.path)["state"], "complete")
        self.assertIn("Sdileiermacher", tr.find_translation(self.path).read_text(encoding="utf-8"))

    def test_short_line_with_no_answer_is_still_a_failure(self):
        # 연결이 끊겨 답이 없는 것까지 «원문 유지»로 넘기면 안 된다.
        ok, msg = self._run("First complete sentence here.\n\nSdileiermacher",
                            lambda p: None if p == "Sdileiermacher" else "첫 번째 완성된 문장이다.")
        self.assertFalse(ok)
        self.assertIn("부분완료", msg)
        self.assertIn("문제 도우미", msg)
        self.assertIn("짧은 줄 1개만 남았습니다", msg)
        self.assertIn("번역 1 · 원문 유지 0 · 실패 1 (전체 2단락)", msg)
        self.assertNotIn("다시 시작하면", msg)

    def test_long_paragraph_echoed_is_a_failure_with_retry_hint(self):
        long_src = "This long paragraph is returned untouched by the model and must not be accepted."
        ok, msg = self._run("First complete sentence here.\n\n" + long_src,
                            lambda p: p if p == long_src else "첫 번째 완성된 문장이다.")
        self.assertFalse(ok)
        self.assertIn("다시 시작하면 성공한 문단은 재사용합니다", msg)
        self.assertIn("문제 도우미", msg)


if __name__ == "__main__":
    unittest.main()
