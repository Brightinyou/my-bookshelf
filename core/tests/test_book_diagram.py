# -*- coding: utf-8 -*-
"""«전체 내용 흐름도» — 모든 장이 들어가야 하고, 장별 흐름도보다 앞에 온다 (2026-12-15)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import chapter_wiki as cw
import config as cfg
from services import book_diagram as bd
from services import diagram, wiki

SECTIONS = [{"head": h, "summary": f"{h} 요약"} for h in ("머리말", "01. 신호", "02. 환경", "03. 반복", "부록")]


def answer(*labels):
    nodes = [{"id": str(i), "label": x, "role": "point"} for i, x in enumerate(labels)]
    return {"nodes": nodes, "edges": [{"from": str(i), "to": str(i + 1)} for i in range(len(labels) - 1)],
            "terms": [{"term": "신호", "meaning": "행동을 떠올리게 하는 것이다"}]}


FULL = answer("습관은 어디서 오는가", "1장 신호가 행동을 부른다", "2~3장 환경이 반복을 만든다", "의지에 덜 기대는 삶")


class Generate(unittest.TestCase):
    def test_chapters_found_in_labels(self):
        code = diagram.to_mermaid(answer("1장 가", "3~5장 나", "Chapter 7: x", "Chapters 8-9: y", "1970년의 물음"))
        self.assertEqual(bd.covered(code), {1, 3, 4, 5, 7, 8, 9})

    def test_asks_again_when_a_chapter_is_missing(self):
        with mock.patch.object(bd.llm, "complete_json", side_effect=[answer("1장 가", "2장 나", "결론"), FULL]) as ai:
            block = bd.generate("책", SECTIONS)
        self.assertTrue(block.startswith("## 전체 내용 흐름도\n\n```mermaid\n"))
        self.assertIn("**용어 풀이**", block)
        self.assertIn("3장이 빠졌다", ai.call_args_list[1][0][3])
        self.assertIn("(1, 2, 3)", ai.call_args_list[0][0][3])

    def test_prompt_carries_overviews_and_asks_for_detail_only_when_there_is_room(self):
        short = [{**s, "body": "## 개요\n개요 글이다.\n\n## 주요 내용\n본문 글"} for s in SECTIONS]
        many = [{"head": f"{n:02d}. 장", "summary": "요약", "body": ""} for n in range(1, 15)]
        with mock.patch.object(bd.llm, "complete_json", return_value={}) as ai:
            bd.generate("책", short)
            bd.generate("책", many)
        first, last = ai.call_args_list[0][0][3], ai.call_args_list[-1][0][3]
        self.assertIn("개요 글이다.", first)
        self.assertNotIn("본문 글", first)
        self.assertIn("장마다 그 장의 핵심 개념이나 논거를", first)
        self.assertIn("그 밖의 상자는 두지 않는다", last)

    def test_an_incomplete_diagram_is_never_used(self):
        with mock.patch.object(bd.llm, "complete_json", return_value=answer("1장 가", "2장 나", "결론")) as ai:
            self.assertEqual(bd.generate("책", SECTIONS), "")
        self.assertEqual(ai.call_count, 2)
        with mock.patch.object(bd.llm, "complete_json") as ai:
            self.assertEqual(bd.generate("글", SECTIONS[:2]), "")             # 장이 하나뿐인 글
        ai.assert_not_called()


class Note(unittest.TestCase):
    def build(self, d, reply):
        root = Path(d) / "ch"
        (root / "책").mkdir(parents=True, exist_ok=True)
        code = diagram.to_mermaid(FULL)
        for s in ("00_머리말", "01_신호", "02_환경", "03_반복"):
            (root / "책" / f"{s}.txt").write_text("본문", encoding="utf-8")
            (root / "책" / f"{s}_wiki.md").write_text(
                f"> **요약:** {s} 요약\n\n" + diagram.insert("## 개요\n글\n\n## 주요 내용\n글", code if s[1] != "0" else ""), encoding="utf-8")
        ov = root / "책" / "책_전체요약.md"
        if not ov.exists():
            ov.write_text("---\ntitle: 원제\nbook: 책\n---\n> **요약:** 전체\n\n책의 소개이다.\n\n## 핵심 키워드\n#습관 — 뜻\n", encoding="utf-8")
        with mock.patch.object(cfg, "CHAPTERS_DIR", root), mock.patch.object(cw.gw, "mark_done"), \
             mock.patch.object(bd.llm, "complete_json", **reply) as ai:
            ok, msg = wiki.build_wiki_from_chapter_summaries("default", "책", wiki_dir=Path(d) / "out", pictures=False)
        self.assertTrue(ok, msg)
        return Path(msg).read_text(encoding="utf-8"), ov.read_text(encoding="utf-8"), ai.call_count

    def test_comes_before_every_chapter_and_is_drawn_once(self):
        with tempfile.TemporaryDirectory() as d:
            note, ov, calls = self.build(d, {"return_value": FULL})
            order = [note.index(x) for x in ("책의 소개이다.", "## 전체 내용 흐름도", "## 핵심 키워드", "## 01. 신호", "## 1장 내용 흐름도")]
            self.assertEqual(order, sorted(order))
            self.assertEqual(note.count("## 전체 내용 흐름도"), 1)
            self.assertEqual(calls, 1)
            again, ov2, calls = self.build(d, {"return_value": FULL})
            self.assertEqual((again, ov2, calls), (note, ov, 0))

    def test_ai_trouble_does_not_stop_the_export(self):
        with tempfile.TemporaryDirectory() as d:
            note, ov, _ = self.build(d, {"side_effect": RuntimeError("AI 없음")})
            self.assertNotIn("전체 내용 흐름도", note)
            self.assertNotIn(bd.NONE_MARK, ov)                                   # 다음에 다시 해 본다
            note, ov, _ = self.build(d, {"return_value": answer("1장 가", "2장 나", "끝")})
            self.assertNotIn("전체 내용 흐름도", note)
            self.assertIn(bd.NONE_MARK, ov)
            self.assertIn("title: 원제", ov)


if __name__ == "__main__":
    unittest.main()
