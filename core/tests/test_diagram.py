# -*- coding: utf-8 -*-
"""장별 도식 — AI 답이 부실해도 요약은 남고, Mermaid 는 깨지지 않아야 한다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import chapter_wiki as cw
import note_retrofit
from services import chapters, diagram, docx_export, hwpx_export

DATA = {"nodes": [
    {"id": "환경", "label": "사회·문화·기술 환경의 변화", "role": "start"},
    {"id": "b", "label": '1. 신앙생활의 "개인화" #1 <b>', "role": "point"},
    {"id": "end", "label": "크리스천 디커플링", "role": "key"},
    {"id": "d", "label": "교회 소속의 약화", "role": "모름"},
    {"id": "alone", "label": "외딴 상자", "role": "limit"}],
    "edges": [{"from": "환경", "to": "b"}, {"from": "b", "to": "end", "label": "심화"},
              {"from": "end", "to": "d", "weak": True}, {"from": "end", "to": "없음"},
              {"from": "d", "to": "d"}, {"from": "환경", "to": "b"}]}
BODY = "## 개요\n문제의식.\n\n## 주요 내용\n### 소제목\n본문.\n\n## 핵심 인용\n| 주제 | 인용 |\n|---|---|\n\n## 핵심 키워드\n#신앙 — 해설"


class Mermaid(unittest.TestCase):
    def test_builds_safe_code(self):
        code = diagram.to_mermaid(DATA)
        self.assertIn('n2["신앙생활의 #quot;개인화#quot; #35;1 #lt;b#gt;"]:::point', code)
        self.assertIn('n2 -->|"심화"| n3', code)
        self.assertIn("n3 -.-> n4", code)
        self.assertIn('n4["교회 소속의 약화"]:::point', code)
        self.assertNotIn("외딴", code)
        self.assertEqual(code.count("n1 --> n2"), 1)

    def test_poor_answers_give_no_diagram(self):
        for bad in (None, "x", [], {}, {"nodes": [], "edges": []}, {"nodes": "a", "edges": 1},
                    {"nodes": [None, {"id": "a", "label": None, "role": []}], "edges": [3]},
                    {"nodes": DATA["nodes"], "edges": []}):
            self.assertEqual(diagram.to_mermaid(bad), "")

    def test_insert_before_main(self):
        code = diagram.to_mermaid(DATA)
        body = diagram.insert(BODY, code)
        self.assertLess(body.index("## 개요"), body.index("## 내용 흐름도"))
        self.assertLess(body.index("## 내용 흐름도"), body.index("## 주요 내용"))
        self.assertEqual(diagram.insert(BODY, ""), BODY)

    def test_heading_gets_the_chapter_number(self):
        body = diagram.insert(BODY, diagram.to_mermaid(DATA))
        self.assertIn("## 3장 내용 흐름도\n\n```mermaid", diagram.titled(body, "03. Der Stellvertreter (대리자)"))
        self.assertIn("## 내용 흐름도\n\n```mermaid", diagram.titled(body, "머리말"))
        old = body.replace("## 내용 흐름도", "## 한눈에 보기")                    # 예전 요약 파일
        self.assertIn("## 12장 내용 흐름도\n\n```mermaid", diagram.titled(old, "12. 끝 장"))
        self.assertNotIn("한눈에 보기", diagram.titled(old, "12. 끝 장"))
        self.assertEqual(diagram.titled(BODY, "03. 장"), BODY)

    def test_hide_and_restore_around_a_rewrite(self):
        code = diagram.to_mermaid(DATA)
        one = diagram.insert(BODY, code, "**용어 풀이**\n\n- **개인화** — 각자 따로 함")
        pic = "## 2장\n\n![[책 흐름도 02.png|600]]\n\n## 주요 내용\n글"
        for body, n in ((one, 1), (pic, 1), (one + "\n\n" + pic, 2), (BODY, 0)):
            hidden, kept = diagram.hide(body)
            self.assertEqual(len(kept), n)
            self.assertNotIn("mermaid", hidden)
            self.assertNotIn("개인화", hidden)
            self.assertEqual(diagram.restore(hidden, kept), body)
        hidden, kept = diagram.hide(one)
        self.assertEqual(diagram.find(diagram.restore(BODY, kept)), code)         # 하나뿐이면 다시 넣는다
        hidden, kept = diagram.hide(one + "\n\n" + pic)
        self.assertIsNone(diagram.restore(hidden.replace("⟦도식 2⟧", ""), kept))    # 여럿 중 빠지면 원본 유지

    def test_terms(self):
        data = {**DATA, "terms": [
            {"term": "크리스천 디커플링", "meaning": "신앙은 지키되 교회와는 거리를 두는 현상"},
            {"term": "도식에 없는 말", "meaning": "빼야 한다"}, {"term": "심화", "meaning": ""}, None,
            {"term": "크리스천디커플링", "meaning": "겹침"}, {"term": "개인화", "meaning": "각자 따로 함 (일반적 뜻)"}]}
        terms = diagram.terms_md(data)
        self.assertEqual(terms, "**용어 풀이**\n\n- **크리스천 디커플링** — 신앙은 지키되 교회와는 거리를 두는 현상\n"
                                "- **개인화** — 각자 따로 함 (일반적 뜻)")
        for bad in (None, {}, DATA, {**DATA, "terms": "x"}, {"nodes": [], "edges": [], "terms": data["terms"]}):
            self.assertEqual(diagram.terms_md(bad), "")
        body = diagram.insert(BODY, diagram.to_mermaid(data), terms)
        self.assertIn(terms + "\n\n## 주요 내용", body)
        self.assertIn("- **개인화**", diagram.flow_text(body))

    def test_flow_text(self):
        txt = diagram.flow_text(diagram.insert(BODY, diagram.to_mermaid(DATA)))
        self.assertNotIn("mermaid", txt)
        self.assertIn('- 신앙생활의 "개인화" #1 <b> → 크리스천 디커플링 (심화)', txt)
        hand = "```mermaid\nflowchart LR\n  A --> B\n```"
        self.assertEqual(diagram.flow_text(hand), hand)


class Pipeline(unittest.TestCase):
    def generate(self, on, data=DATA):
        with mock.patch.object(diagram, "enabled", return_value=on), \
             mock.patch.object(cw, "_gen_json", return_value={"summary": "요약", "body": BODY, "diagram": data}) as call:
            return cw.generate_chapter("책", "장", "본문 문장이다. " * 60), call.call_args[0][0]

    def test_on_off_and_bad_answer(self):
        on, prompt = self.generate(True)
        self.assertIn("```mermaid", on["body"])
        self.assertIn('"diagram": {"nodes"', prompt)
        off, prompt = self.generate(False)
        self.assertNotIn("```mermaid", off["body"])
        self.assertNotIn("diagram", prompt)
        bad, _ = self.generate(True, "엉터리")
        self.assertIn("## 주요 내용", bad["body"])
        self.assertNotIn("mermaid", bad["body"])

    def test_summary_file_round_trip(self):
        body = self.generate(True)[0]["body"]
        _, back = chapters.parse_summary_md(chapters._format_summary_md("책", "장", "요약", body))
        self.assertEqual(diagram.find(back), diagram.to_mermaid(DATA))

    def test_word_and_hwpx_get_text(self):
        md = "---\ntitle: 책\n---\n" + diagram.insert(BODY, diagram.to_mermaid(DATA))
        with tempfile.TemporaryDirectory() as d:
            for out in (docx_export.note_md_to_docx(md, Path(d) / "a.docx"),
                        hwpx_export.note_md_to_hwpx(md, Path(d) / "a.hwpx")):
                with zipfile.ZipFile(out) as z:
                    xml = "".join(z.read(n).decode("utf-8") for n in z.namelist()
                                  if n.endswith(("document.xml", "section0.xml")))
                self.assertNotIn("classDef", xml)
                # 한글 글꼴이 있으면 그림으로, 없으면 화살표 글 목록으로 들어간다
                # (2026-12-15 — services/diagram_image, tests/test_diagram_image.py).
                from services import diagram_image
                if diagram_image.find_font():
                    with zipfile.ZipFile(out) as z:
                        self.assertTrue(any(n.lower().endswith(".png") and "Prv" not in n for n in z.namelist()))
                    self.assertNotIn("크리스천 디커플링 → 교회 소속의 약화", xml)
                else:
                    self.assertIn("크리스천 디커플링 → 교회 소속의 약화", xml)

    def test_retrofit_keeps_diagram(self):
        body = diagram.insert(BODY.replace("본문.", "본문 문장. " * 150), diagram.to_mermaid(DATA))
        rewritten = BODY.replace("본문.", "다듬은 문장. " * 150)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "n.md"
            f.write_text("---\ntitle: 책\nmodel: x\n---\n" + body, encoding="utf-8")
            with mock.patch.object(note_retrofit.llm, "complete_json",
                                   return_value={"body": rewritten, "keywords": "#신앙 — 해설"}):
                self.assertEqual(note_retrofit.improve(f), "OK")
            self.assertEqual(diagram.find(f.read_text(encoding="utf-8")), diagram.to_mermaid(DATA))


if __name__ == "__main__":
    unittest.main()
