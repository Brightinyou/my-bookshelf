"""요약 노트의 머리(제목·저자)와 빈 줄 규칙 — 옵시디언·Word·한글이 같이 쓴다 (2026-12-15).

연구자가 한글에서 고친 본을 기준으로 정한 모양을 세 출력이 똑같이 따르게 한 곳에 둔다.
  · 저자 줄: «저자 · 출판일 · 출판사», 오른쪽, 기울임 없음
  · 제목류 앞에 빈 줄, 제목 다음이 줄글이면 뒤에도 빈 줄
"""
from __future__ import annotations

import re

# 옵시디언 노트 본문에 보이게 넣는 저자 줄. Word·한글로 바꿀 때는 이 줄을 건너뛴다
# (머리말 정보로 같은 줄을 이미 만들기 때문에 두 번 나오지 않게).
BIB_LINE_RE = re.compile(r'^<div align="right">(.*)</div>$')


def bib_text(author: str = "", published: str = "", publisher: str = "") -> str:
    return " · ".join(x.strip() for x in (author or "", published or "", publisher or "") if x and x.strip())


def bib_line(author: str = "", published: str = "", publisher: str = "") -> str:
    """옵시디언 노트에 넣을 저자 줄. 넣을 것이 없으면 빈 문자열."""
    text = bib_text(author, published, publisher)
    return f'<div align="right">{text}</div>' if text else ""


# 옵시디언 노트의 속성(머리말) → Word·한글의 표. 차례도 옵시디언과 같다 (2026-12-15 연구자 요청)
_PROPERTIES = (("work_title", "제목", "Title"), ("title", "노트 이름", "Note name"), ("author", "저자", "Author"),
               ("published", "출판일", "Published"), ("publisher", "출판사", "Publisher"),
               ("category", "분류", "Category"), ("tags", "태그", "Tags"), ("source", "원본 파일", "Source file"),
               ("model", "AI 모델", "AI model"), ("generated", "만든 날짜", "Created"))


def properties(fm: dict) -> list[tuple[str, str]]:
    """[(이름, 값)] — 값이 있는 것만. 이름은 화면 언어(한국어·영어)를 따른다."""
    from services.i18n import get_lang
    english = get_lang() == "en"
    out = []
    for key, ko, en in _PROPERTIES:
        value = str(fm.get(key) or "").strip()
        if key == "tags":
            value = ", ".join(x.strip().strip("\"'") for x in value.strip("[]").split(",") if x.strip())
        if not value or (key == "model" and value == "default"):
            continue
        if key == "title" and not fm.get("work_title"):
            ko, en = "제목", "Title"              # 원래 제목을 모르면 노트 이름이 곧 제목이다
        out.append((en if english else ko, value))
    return out


def line_kind(ln: str) -> str:
    """마크다운 한 줄이 무엇으로 바뀌는지 — 빈 줄을 어디에 넣을지 정하는 데 쓴다."""
    t = ln.strip()
    if not t:
        return "empty"
    if BIB_LINE_RE.match(t):
        return "bib"
    if t.startswith("|"):
        return "table"
    if re.match(r"^#{1,6}\s+\S", t):
        return "heading"
    if t.startswith(">"):
        return "quote"
    if t.startswith("#"):
        return "tag"
    if re.match(r"^[-*]\s+", t):
        return "bullet"
    return "prose"


def blank_before(kind: str, prev: str) -> bool:
    """이 줄 앞에 빈 줄을 넣는가. prev 는 바로 앞에 만든 것(start·heading·blank·…)."""
    return (kind == "heading" and prev not in ("start", "heading", "blank")) or \
           (kind == "prose" and prev == "tag")


def blank_after_heading(next_line: str) -> bool:
    """제목 다음이 줄글이면 한 줄 띄고 시작한다(키워드·목록·표·인용은 바로 붙인다)."""
    return line_kind(next_line) == "prose"


def repeats_title(heading_text: str, *titles: str) -> bool:
    """본문의 첫 제목(#)이 문서 제목을 되풀이하는가 — Word·한글에서는 맨 위 가운데 제목이
    이미 있으므로 저자 줄 아래에 같은 제목을 또 쓰지 않는다 (2026-12-15 연구자 결정)."""
    norm = lambda x: " ".join((x or "").split()).casefold()
    h = norm(heading_text)
    return bool(h) and any(h == norm(t) for t in titles if t)
