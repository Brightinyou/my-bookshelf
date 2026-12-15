"""옵시디언·Word 도 한글 출력과 같은 머리 모양으로 (2026-12-15 연구자 요청).

  · 옵시디언 노트: 제목 아래에 저자 줄이 보인다(오른쪽, 기울임 없음)
  · Word: 제목 13pt 굵게 가운데 · 저자 줄 오른쪽 + 빈 줄 · 제목류 13pt 굵게 검정 ·
          제목류 앞뒤 빈 줄 · «#키워드» 줄은 보통 글씨
  · Word·한글로 바꿀 때 옵시디언용 저자 줄이 본문에 한 번 더 나오지 않는다
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import tempfile
import unittest
from pathlib import Path

from services import note_layout as nl

try:
    import docx  # noqa: F401
    HAVE_DOCX = True
except Exception:
    HAVE_DOCX = False

BIB = nl.bib_line("자크 엘륄(Jacques Ellul)", "1984", "Lanham: UPA")
MD = f"""---
title: 기술과 창세기 서두
author: 자크 엘륄(Jacques Ellul)
published: 1984
publisher: "Lanham: UPA"
---
# 기술과 창세기 서두

{BIB}

첫 줄글 문단이다.

## 핵심 키워드
#기술 — 타락 이후의 수단이다.

**요약:** 요약 줄글이다.

## 주요 내용
### 1. 첫 소제목
소제목 아래 줄글.
"""


class BibLineTest(unittest.TestCase):
    def test_obsidian_line_is_right_aligned_plain_text(self):
        self.assertEqual(BIB, '<div align="right">자크 엘륄(Jacques Ellul) · 1984 · Lanham: UPA</div>')
        self.assertNotIn("*", BIB)                       # 기울임 표시 없음
        self.assertEqual(nl.bib_line("", "", ""), "")    # 넣을 것이 없으면 줄도 없다
        self.assertEqual(nl.line_kind(BIB), "bib")

    def test_only_a_first_heading_equal_to_the_title_counts_as_a_repeat(self):
        self.assertTrue(nl.repeats_title("Technique and  the Opening", "technique and the opening"))
        self.assertTrue(nl.repeats_title("파일이름_저자", "원래 제목", "파일이름_저자"))     # 예전 노트: 첫 제목이 파일 이름
        self.assertFalse(nl.repeats_title("핵심 키워드", "원래 제목", "파일이름"))
        self.assertFalse(nl.repeats_title("", "원래 제목"))

    def test_hub_note_builder_puts_it_under_the_title(self):
        src = (Path(nl.__file__).parent / "wiki.py").read_text(encoding="utf-8")
        self.assertIn("_nl.bib_line(author, _published, _publisher)", src)
        self.assertRegex(src, r'f"# \{shown_title\}", "",\s*\] \+ \(\[_bib_line, ""\] if _bib_line else \[\]\)')


@unittest.skipUnless(HAVE_DOCX, "python-docx 가 없는 환경")
class DocxLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from docx import Document
        from services import docx_export as dx
        cls.tmp = tempfile.TemporaryDirectory()
        out = dx.note_md_to_docx(MD, Path(cls.tmp.name) / "t.docx")
        cls.pars = Document(str(out)).paragraphs

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def idx(self, text):
        return next(i for i, p in enumerate(self.pars) if p.text.startswith(text))

    def test_title_13pt_bold_centered(self):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = self.pars[0]
        self.assertEqual((p.text, p.alignment), ("기술과 창세기 서두", WD_ALIGN_PARAGRAPH.CENTER))
        self.assertEqual((p.runs[0].font.size.pt, p.runs[0].bold), (13.0, True))

    def test_author_line_right_not_italic_once_then_blank(self):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = self.pars[1]
        self.assertEqual(p.text, "자크 엘륄(Jacques Ellul) · 1984 · Lanham: UPA")
        self.assertEqual(p.alignment, WD_ALIGN_PARAGRAPH.RIGHT)
        self.assertFalse(p.runs[0].italic)
        self.assertEqual(self.pars[2].text, "")
        self.assertEqual(sum("Jacques Ellul" in q.text for q in self.pars), 1)     # 본문에 또 나오지 않는다
        self.assertFalse(any("<div" in q.text for q in self.pars))

    def test_headings_are_13pt_bold_black(self):
        heads = [p for p in self.pars if p.style.name.startswith("Heading")]
        self.assertEqual(len(heads), 3)      # 본문 첫 제목(#)은 맨 위 제목과 같아 빠진다
        self.assertEqual(sum(p.text == "기술과 창세기 서두" for p in self.pars), 1)
        for p in heads:
            r = p.runs[0]
            self.assertEqual((r.font.size.pt, r.bold, str(r.font.color.rgb)), (13.0, True, "000000"), p.text)

    def test_blank_lines_around_headings_and_plain_keywords(self):
        self.assertEqual(self.pars[self.idx("핵심 키워드") - 1].text, "")
        self.assertTrue(self.pars[self.idx("핵심 키워드") + 1].text.startswith("#기술"))
        self.assertFalse(self.pars[self.idx("#기술")].runs[0].bold)
        self.assertEqual(self.pars[self.idx("요약:") - 1].text, "")
        self.assertEqual(self.pars[self.idx("1. 첫 소제목") - 1].text, "주요 내용")
        self.assertEqual(self.pars[self.idx("1. 첫 소제목") + 1].text, "")


CHAPTERS_MD = """---
title: 책
---
# 책

책 개요 줄글.

## 챕터 목차
- [[책 — 첫 장]] — 요약

## 01. 첫 장
> [[책 — 첫 장]]

첫 장 요약.

## 개요
첫 장 개요 줄글.

## 02. 둘째 장
> 📄 [[책 — 둘째 장]]

둘째 장 요약.
"""


class PageNumberTest(unittest.TestCase):
    """장마다 쪽을 나누지 않고, Word·한글 모두 쪽 번호를 이어서 매긴다 (2026-12-15 연구자 결정)."""

    @unittest.skipUnless(HAVE_DOCX, "python-docx 가 없는 환경")
    def test_word_flows_on_with_a_page_number_in_the_footer(self):
        from docx import Document
        from services import docx_export as dx
        with tempfile.TemporaryDirectory() as d:
            doc = Document(str(dx.note_md_to_docx(CHAPTERS_MD, Path(d) / "c.docx")))
        self.assertFalse([p.text for p in doc.paragraphs if p.paragraph_format.page_break_before])
        self.assertEqual(len(doc.sections), 1)
        self.assertEqual(doc.sections[0].footer._element.xml.count(" PAGE "), 1)
        self.assertEqual(doc.sections[0].footer.paragraphs[0].text, "- 1 -")

    def test_hangul_has_exactly_one_page_number(self):
        try:
            import hwpx  # noqa: F401
        except ImportError:
            self.skipTest("python-hwpx 가 없는 환경")
        import re
        import zipfile
        from services import hwpx_export as hx
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(hx.note_md_to_hwpx(CHAPTERS_MD, Path(d) / "c.hwpx")) as z:
                xml = z.read("Contents/section0.xml").decode("utf-8")
        self.assertNotIn("<hp:pageNum", xml)
        for footer in re.findall(r"<hp:footer .*?</hp:footer>", xml, re.S):
            self.assertEqual(footer.count('numType="PAGE"'), 1)
            self.assertEqual(re.findall(r"<hp:t>([^<]*)</hp:t>", footer), ["- ", " -"])
        self.assertIn("<hp:footer ", xml)
        self.assertNotIn('<hp:p pageBreak="1"', xml)


class PropertiesTest(unittest.TestCase):
    """옵시디언 노트의 속성을 Word·한글에도 표로 넣는다 (2026-12-15 연구자 요청)."""
    MD = ('---\ntitle: 파일이름_저자\nwork_title: "원래 제목"\ncategory: 신학자\ntags: ["신학자", "대리"]\nsource: 파일이름.txt\n'
          'author: 도로테 죌레(Dorothee Sölle)\npublished: 1970\npublisher: "Stuttgart: Kreuz"\nmodel: default\n'
          'generated: 2026-12-15\n---\n# 원래 제목\n\n본문이다.\n')
    ROWS = [("제목", "원래 제목"), ("노트 이름", "파일이름_저자"), ("저자", "도로테 죌레(Dorothee Sölle)"), ("출판일", "1970"),
            ("출판사", "Stuttgart: Kreuz"), ("분류", "신학자"), ("태그", "신학자, 대리"), ("원본 파일", "파일이름.txt"),
            ("만든 날짜", "2026-12-15")]

    def test_only_filled_properties_in_obsidian_order(self):
        self.assertEqual(nl.properties({"title": "책", "tags": "[]", "model": "opus"}), [("제목", "책"), ("AI 모델", "opus")])

    @unittest.skipUnless(HAVE_DOCX, "python-docx 가 없는 환경")
    def test_word_table(self):
        from docx import Document
        from services import docx_export as dx
        with tempfile.TemporaryDirectory() as d:
            doc = Document(str(dx.note_md_to_docx(self.MD, Path(d) / "p.docx")))
            bare = Document(str(dx.note_md_to_docx("---\ntitle: 책\n---\n글\n", Path(d) / "q.docx")))
        self.assertEqual([tuple(c.text for c in r.cells) for r in doc.tables[0].rows], self.ROWS)
        self.assertEqual(len(bare.tables), 0)

    def test_hangul_table(self):
        try:
            import hwpx  # noqa: F401
        except ImportError:
            self.skipTest("python-hwpx 가 없는 환경")
        import re
        import zipfile
        from services import hwpx_export as hx
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(hx.note_md_to_hwpx(self.MD, Path(d) / "p.hwpx")) as z:
                xml = z.read("Contents/section0.xml").decode("utf-8")
        table = re.search(r"<hp:tbl .*?</hp:tbl>", xml, re.S).group(0)
        texts = re.findall(r"<hp:t>([^<]*)</hp:t>", table)
        self.assertEqual(list(zip(texts[::2], texts[1::2])), self.ROWS)


if __name__ == "__main__":
    unittest.main()
