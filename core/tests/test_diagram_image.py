"""Word·한글에 도식을 그림으로 넣기 (2026-12-15 연구자 요청).

못 박는 것: to_mermaid() 가 만든 도식은 PNG 로 그려진다 · 손으로 고쳐 모르는 문법이
섞였거나 한글 글꼴이 없으면 그리지 않고 예전처럼 글 목록으로 나간다 · 그림은 본문 폭을
넘지 않는다 · 다른 상자를 가로지르는 화살표는 비켜 간다.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import io
import random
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
MD = "---\ntitle: 책\n---\n# 책\n\n## 내용 흐름도\n\n```mermaid\n" + CODE + "\n```\n\n## 주요 내용\n본문이다.\n"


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
        rows, depth, _back = di._layers(nodes, edges)
        self.assertTrue(all(depth[a] < depth[b] for a, b, *_ in edges))
        self.assertLess(depth["n3"], depth["n4"])
        self.assertLess(depth["n4"], depth["n5"])
        rows2, _, back = di._layers(nodes, edges + [("n5", "n1", "", False)])   # 되돌아오는 화살표
        self.assertEqual(sum(len(r) for r in rows2), 5)

    def test_source_sits_right_above_what_it_points_to(self):
        nodes = {k: (k, "point") for k in "abcd"}
        _rows, depth, back = di._layers(nodes, [(*p, "", False) for p in ("ab", "bc", "dc")])
        self.assertEqual((depth["a"], depth["b"], depth["c"], depth["d"], back), (0, 1, 2, 1, set()))

    def test_arrows_never_run_behind_boxes_and_labels_never_overlap(self):
        """화살표가 남의 상자 뒤로 지나가면 엉뚱한 상자와 이어진 것처럼 읽힌다 (2026-12-15)."""
        class Font:                                                   # 글꼴 없이도 자리는 잴 수 있다
            def __init__(self, px): self.px = px
            def getlength(self, t): return len(t) * self.px * 0.9
        rnd = random.Random(7)
        for case in range(300):
            n = rnd.randint(3, 12)
            nodes = {f"n{i}": ("글" * rnd.randint(2, 40), "point") for i in range(n)}
            pairs = {tuple(rnd.sample(sorted(nodes), 2)) for _ in range(rnd.randint(2, n + 4))}
            edges = [(a, b, "말" * rnd.choice((0, 0, 2, 8, 16)), rnd.random() < 0.2) for a, b in sorted(pairs)]
            g = di.layout(nodes, edges, Font(di.FONT_PX), Font(di.LABEL_PX))
            boxes = list(g["rect"].items())
            wide = lambda ts: max(Font(di.LABEL_PX).getlength(t) for t in ts) / 2
            tags = [(x - wide(ts), y - di.LABEL_PX * 0.6 * len(ts), x + wide(ts), y + di.LABEL_PX * 0.6 * len(ts))
                    for x, y, ts in g["labels"]]
            areas = [r for _, r in boxes] + tags
            for i, p in enumerate(areas):
                self.assertTrue(p[0] >= 0 and p[1] >= 0 and p[2] <= g["width"] and p[3] <= g["height"], case)
                for q in areas[i + 1:]:
                    self.assertFalse(p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3], case)
            for (path, _weak), (a, b, *_) in zip(g["paths"], edges):
                for p0, p1 in (path[:2], path[-2:]):
                    self.assertEqual(p0[0], p1[0], case)                           # 상자에서는 곧게 나가고 들어온다
                path = di._rounded(path)
                for p0, p1 in zip(path, path[1:]):
                    for t in range(21):
                        x, y = (p0[c] + (p1[c] - p0[c]) * t / 20 for c in (0, 1))
                        for k, (x0, y0, x1, y1) in boxes:
                            self.assertFalse(k not in (a, b) and x0 < x < x1 and y0 < y < y1, (case, a, b, k))
            # 두 화살표가 같은 자리에 포개져 한 선처럼 보이지 않는다(엇갈리는 한 점은 괜찮다)
            lines = [p for p, _w in g["paths"]]
            for n, one in enumerate(lines):
                for two in lines[n + 1:]:
                    for p0, p1 in zip(one, one[1:]):
                        near = [di._apart((p0[0] + (p1[0] - p0[0]) * t / 10, p0[1] + (p1[1] - p0[1]) * t / 10), two) < 2 * di.S
                                for t in range(11)]
                        self.assertLess(sum(near), 6, case)

    def test_wide_diagram_is_narrowed_by_wrapping_up_to_three_lines(self):
        class Font:
            def __init__(self, px): self.px = px
            def getlength(self, t): return len(t) * self.px * 0.9
        font, small = Font(di.FONT_PX), Font(di.LABEL_PX)
        long = "대체 불가능한 인간의 정체성과 책임"
        nodes = {"top": ("대리", "key"), **{f"n{i}": (f"{long} {i}", "point") for i in range(4)}}
        edges = [(f"n{i}", "top", "그 자리에 잠시 서 주는 사람", False) for i in range(4)]
        wide = di._layout(nodes, edges, font, small, *di._LEVELS[0])
        got = di.layout(nodes, edges, font, small)
        self.assertLess(got["width"], wide["width"] * 0.85)
        texts = [b[0] for b in got["box"].values()] + [ts for *_, ts in got["labels"]]
        self.assertTrue(all(1 <= len(ts) <= 3 for ts in texts))
        self.assertIn(long, {" ".join(b[0])[:-2] for b in got["box"].values()})      # 낱말은 쪼개지 않는다
        few = {"a": ("짧은 글", "point"), "b": ("또 하나", "point")}
        self.assertEqual(len(di.layout(few, [("a", "b", "", False)], font, small)["box"]["a"][0]), 1)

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

    def test_a_drawing_error_falls_back_to_the_text_list(self):
        with mock.patch.object(di, "render_png", side_effect=ValueError("x")):
            body, images = di.extract(MD)
        self.assertEqual((body, images), (MD, []))

    def test_obsidian_gets_the_very_same_picture(self):
        with tempfile.TemporaryDirectory() as d:
            out = di.embed(MD, Path(d) / "책", "책: 제목 #1 [부]")
            self.assertIn("![[책 제목 1 부 흐름도 01.png|", out)
            self.assertNotIn("mermaid", out)
            self.assertEqual((Path(d) / "책" / "책 제목 1 부 흐름도 01.png").read_bytes(), di.extract(MD)[1][0][0])
            with mock.patch.object(di, "render_png", return_value=None):
                self.assertEqual(di.embed(MD, Path(d) / "x", "책"), MD)      # 못 그리면 Mermaid 그대로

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
