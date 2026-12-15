"""Word·한글에 도식을 그림으로 넣기 (2026-12-15 연구자 요청).

못 박는 것: to_mermaid() 가 만든 도식은 PNG 로 그려진다 · 손으로 고쳐 모르는 문법이
섞였거나 한글 글꼴이 없으면 그리지 않고 예전처럼 글 목록으로 나간다 · 그림은 본문 폭을
넘지 않는다 · 다른 상자를 가로지르는 화살표는 비켜 간다.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from services import diagram, diagram_image as di

DATA = {"nodes": [{"id": "a", "label": "근대 이원론과 도구적 기술관", "role": "start"},
                  {"id": "b", "label": "시몽동의 발생적 기술 이해", "role": "point"},
                  {"id": "c", "label": "만물신학", "role": "point"},
                  {"id": "d", "label": "기술신학의 정립", "role": "key"},
                  {"id": "e", "label": "인간과 기술의 상호협력", "role": "result"}],
        "edges": [{"from": "a", "to": "d", "label": "필요하게 함"}, {"from": "b", "to": "c", "weak": True},
                  {"from": "b", "to": "d"}, {"from": "c", "to": "d", "label": "뒷받침"}, {"from": "d", "to": "e"}]}
CODE = diagram.to_mermaid(DATA)
FONT = di.find_font()
MD = "---\ntitle: 책\n---\n# 책\n\n## 한눈에 보기\n\n```mermaid\n" + CODE + "\n```\n\n## 주요 내용\n본문이다.\n"


class ParseTest(unittest.TestCase):
    def test_reads_what_to_mermaid_writes(self):
        nodes, edges = di.parse(CODE)
        self.assertEqual(len(nodes), 5)
        self.assertEqual(nodes["n1"], ("근대 이원론과 도구적 기술관", "start"))
        self.assertIn(("n2", "n3", "", True), edges)                 # 점선(약한 관계)
        self.assertIn(("n1", "n4", "필요하게 함", False), edges)

    def test_hand_edited_or_unknown_syntax_is_not_drawn(self):
        self.assertIsNone(di.parse(CODE + "\n    subgraph 묶음\n    end"))
        self.assertIsNone(di.parse("flowchart TD\n    A --> B"))
        self.assertIsNone(di.parse(""))

    def test_layers_flow_top_down_and_survive_a_cycle(self):
        nodes, edges = di.parse(CODE)
        rows, depth = di._layers(nodes, edges)
        self.assertEqual(rows[0], ["n1", "n2"])
        self.assertLess(depth["n3"], depth["n4"])
        self.assertLess(depth["n4"], depth["n5"])
        rows2, _ = di._layers(nodes, edges + [("n5", "n1", "", False)])   # 되돌아오는 화살표
        self.assertEqual(sum(len(r) for r in rows2), 5)

    def test_arrow_detours_around_a_box_in_its_way(self):
        rect = {"a": (0, 0, 100, 40), "mid": (20, 100, 120, 140), "b": (0, 200, 100, 240)}
        path = di._route((50, 40), (50, 200), rect, ("a", "b"))
        self.assertEqual(len(path), 3)
        self.assertFalse(20 <= path[1][0] <= 120)                     # 꺾이는 점은 상자 밖
        self.assertEqual(len(di._route((50, 40), (50, 200), {"a": rect["a"], "b": rect["b"]}, ("a", "b"))), 2)

    def test_size_never_exceeds_the_text_area(self):
        self.assertEqual(di.size_mm(1734, 929)[0], 150.0)
        w, h = di.size_mm(600, 6000)
        self.assertLessEqual(h, di.MAX_H_MM)
        self.assertAlmostEqual(w / h, 0.1, places=2)
        small = di.size_mm(300, 200)
        self.assertLess(small[0], 60)                                 # 작은 그림은 늘리지 않는다


class NoFontTest(unittest.TestCase):
    def test_without_a_korean_font_the_text_list_is_kept(self):
        with mock.patch.object(di, "find_font", return_value=None):
            self.assertIsNone(di.render_png(CODE))
            body, images = di.extract(MD)
        self.assertEqual(images, [])
        self.assertIn("```mermaid", body)                             # flow_text 가 글 목록으로 바꾼다
        self.assertIn("근대 이원론과 도구적 기술관 → 기술신학의 정립 (필요하게 함)", diagram.flow_text(body))


@unittest.skipUnless(FONT, "한글 글꼴이 없는 환경")
class RenderTest(unittest.TestCase):
    def test_png_is_drawn_with_role_colours(self):
        from PIL import Image
        png, w, h = di.render_png(CODE)
        im = Image.open(io.BytesIO(png)).convert("RGB")
        self.assertEqual(im.size, (w, h))
        colours = {c for _, c in im.getcolors(maxcolors=1 << 20)}
        for hexa in ("#1b3a57", "#a33a32", "#e5f2fd", "#d9eee4"):      # start·key·point·result
            self.assertIn(tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5)), colours, hexa)
        self.assertEqual(im.getpixel((2, 2)), (255, 255, 255))         # 흰 바탕

    def test_extract_replaces_the_fence_with_a_marker(self):
        body, images = di.extract(MD)
        self.assertEqual(len(images), 1)
        self.assertNotIn("```mermaid", body)
        self.assertTrue(any(di.MARK_RE.match(ln) for ln in body.splitlines()))
        self.assertLessEqual(images[0][1], di.MAX_W_MM)

    def test_word_and_hangul_embed_the_picture(self):
        from services import docx_export, hwpx_export
        with tempfile.TemporaryDirectory() as d:
            for out, part in ((docx_export.note_md_to_docx(MD, Path(d) / "a.docx"), "word/document.xml"),
                              (hwpx_export.note_md_to_hwpx(MD, Path(d) / "a.hwpx"), "Contents/section0.xml")):
                with zipfile.ZipFile(out) as z:
                    pics = [n for n in z.namelist() if n.lower().endswith(".png") and "Prv" not in n]
                    xml = z.read(part).decode("utf-8")
                self.assertEqual(len(pics), 1, out.name)
                self.assertNotIn("diagram:", xml)                     # 자리 표시가 글로 새지 않는다
                self.assertNotIn("flowchart", xml)
                self.assertIn("본문이다.", xml)


if __name__ == "__main__":
    unittest.main()
