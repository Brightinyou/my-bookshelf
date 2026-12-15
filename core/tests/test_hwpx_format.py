"""한글(.hwpx) 출력 모양 (2026-12-15).

연구자가 한글에서 직접 고친 본(«수정_기술과 창세기 서두_자크 엘륄…hwpx»)을 기준으로 삼는다.
원본 출력과 견주어 달라진 것만 여기 못 박는다:
  · 제목 13pt 굵게 가운데 · 저자 줄 오른쪽(기울임 없음), 그 아래 빈 줄
  · 제목류는 수준과 상관없이 13pt 굵게, 위 간격 4pt
  · 제목류 앞에 빈 줄, 제목 다음이 줄글이면 뒤에도 빈 줄
  · «#키워드 — 풀이» 줄은 굵게 하지 않는다
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import hwpx  # noqa: F401
    HAVE_HWPX = True
except Exception:
    HAVE_HWPX = False

HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HC = "{http://www.hancom.co.kr/hwpml/2011/core}"

MD = """---
title: 기술과 창세기 서두
author: 자크 엘륄
---
# 기술과 창세기 서두

첫 줄글 문단이다.

## 핵심 키워드
#기술 — 타락 이후의 수단이다.
#자유 — 에덴의 노동을 설명한다.

**요약:** 요약 줄글이다.

## 챕터 목차
- [[01 첫 장]]

## 주요 내용
### 1. 첫 소제목
소제목 아래 줄글 하나.
둘째 줄글.

### 2. 둘째 소제목
또 줄글.

## 핵심 인용
| 주제 | 인용 |
|---|---|
| 가 | 나 |
"""


@unittest.skipUnless(HAVE_HWPX, "python-hwpx 가 없는 환경")
class HwpxFormatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from services import hwpx_export as hx
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name) / "t.hwpx"
        hx.note_md_to_hwpx(MD, out)
        with zipfile.ZipFile(out) as z:
            head = ET.fromstring(z.read("Contents/header.xml"))
            sec = ET.fromstring(z.read("Contents/section0.xml"))
        cls.char = {c.get("id"): (int(c.get("height")) // 100, c.find(HH + "bold") is not None,
                                  c.find(HH + "italic") is not None) for c in head.iter(HH + "charPr")}
        cls.para = {}
        for p in head.iter(HH + "paraPr"):
            prev = next(p.iter(HC + "prev"), None)
            cls.para[p.get("id")] = (p.find(HH + "align").get("horizontal"),
                                     int(prev.get("value")) if prev is not None else 0)
        style = {x.get("id"): x.get("name") for x in head.iter(HH + "style")}
        cls.rows = []
        for p in sec.findall(HP + "p"):
            runs = [(r.get("charPrIDRef"), "".join(t.text or "" for t in r.findall(HP + "t")))
                    for r in p.findall(HP + "run")]
            cls.rows.append({
                "style": style[p.get("styleIDRef")], "align": cls.para[p.get("paraPrIDRef")][0],
                "before": cls.para[p.get("paraPrIDRef")][1], "text": "".join(t for _, t in runs),
                "chars": [cls.char[c] for c, t in runs if t], "runs": len(runs),
                "table": p.find(f".//{HP}tbl") is not None,
            })
        cls.rows = cls.rows[1:]          # 맨 앞은 쪽 설정이 든 문단

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def idx(self, text):
        return next(i for i, r in enumerate(self.rows) if r["text"].startswith(text))

    def test_title_is_13pt_bold_centered(self):
        r = self.rows[0]
        self.assertEqual((r["text"], r["align"], r["chars"]), ("기술과 창세기 서두", "CENTER", [(13, True, False)]))

    def test_author_line_is_right_aligned_then_a_blank_line(self):
        self.assertEqual((self.rows[1]["text"], self.rows[1]["align"], self.rows[1]["chars"]),
                         ("자크 엘륄", "RIGHT", [(10, False, False)]))      # 기울임 없음
        self.assertEqual(self.rows[2]["text"], "")

    def test_every_heading_is_13pt_bold_with_4pt_before(self):
        heads = [r for r in self.rows if r["style"].startswith("개요")]
        self.assertEqual(len(heads), 6)      # 본문 첫 제목(#)은 맨 위 제목과 같아 빠진다
        self.assertEqual(sum(r["text"] == "기술과 창세기 서두" for r in self.rows), 1)
        for r in heads:
            self.assertEqual(r["chars"], [(13, True, False)], r["text"])
            self.assertEqual(r["before"], 400, r["text"])

    def test_blank_line_before_headings_except_after_another_heading(self):
        for text in ("핵심 키워드", "챕터 목차", "주요 내용", "2. 둘째 소제목", "핵심 인용"):
            self.assertEqual(self.rows[self.idx(text) - 1]["text"], "", text)
        # «주요 내용» 바로 아래 소제목은 제목이 잇달아 오는 자리 — 빈 줄 없이 붙는다.
        self.assertEqual(self.rows[self.idx("1. 첫 소제목") - 1]["text"], "주요 내용")

    def test_blank_line_after_heading_only_before_prose(self):
        for text in ("1. 첫 소제목", "2. 둘째 소제목"):
            self.assertEqual(self.rows[self.idx(text) + 1]["text"], "", text)
        self.assertTrue(self.rows[self.idx("핵심 키워드") + 1]["text"].startswith("#기술"))
        self.assertTrue(self.rows[self.idx("챕터 목차") + 1]["text"].startswith("[[01"))
        self.assertTrue(self.rows[self.idx("핵심 인용") + 1]["table"])

    def test_keyword_lines_are_not_bold_and_summary_gets_a_blank_line_above(self):
        for text in ("#기술", "#자유"):
            self.assertEqual(self.rows[self.idx(text)]["chars"], [(10, False, False)])
        i = self.idx("요약:")
        self.assertEqual(self.rows[i - 1]["text"], "")
        self.assertEqual(self.rows[i]["chars"][0], (10, True, False))       # «요약:» 만 굵게

    def test_obsidian_author_line_is_not_repeated_in_the_body(self):
        from services import hwpx_export as hx, note_layout as nl
        md = MD.replace("# 기술과 창세기 서두\n", "# 기술과 창세기 서두\n\n" + nl.bib_line("자크 엘륄") + "\n", 1)
        out = Path(self.tmp.name) / "bib.hwpx"
        hx.note_md_to_hwpx(md, out)
        with zipfile.ZipFile(out) as z:
            sec = z.read("Contents/section0.xml").decode("utf-8")
        self.assertEqual(sec.count("자크 엘륄"), 2)      # 저자 줄 하나, 속성 표 하나
        self.assertNotIn("div align", sec)

    def test_no_paragraph_without_a_run(self):
        self.assertTrue(all(r["runs"] >= 1 for r in self.rows))

    def test_prose_paragraphs_stay_adjacent(self):
        i = self.idx("소제목 아래 줄글 하나.")
        self.assertEqual(self.rows[i + 1]["text"], "둘째 줄글.")


if __name__ == "__main__":
    unittest.main()
