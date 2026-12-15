#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""요약 노트의 장 번호와 장 제목 (2026-12-15).

머리말·서론·부록 같은 글은 번호 없이 두고, **책의 1장이 01이 되게** 센다. 예전에는
요약 파일을 앞에서부터 세어 `01. 머리말`, `02. 첫 장`이 됐다 — 파일 이름은
`00_머리말`, `01_첫 장`으로 맞는데도 노트에서만 어긋났다.

「1 Introduction」·「I. 서론」처럼 **책이 스스로 번호를 준** 서론·결론은 장으로 센다.
"""
from __future__ import annotations

import re
from pathlib import Path

from services.chapters import strip_redundant_number

# 뒤에 부제가 붙을 때는 구분 표시가 있어야 한다 — 「Introduction to Ethics」는 장 제목이다.
_SEP = r"(?=\s*$|\s*[–—·:：,(\[|]|\s+-\s|\s{2,})"
_KO = re.compile(
    r"^(?:(?:저자|역자|옮긴이|편집자|엮은이)(?:의)?\s*)?(?:"
    r"머리말|머리글|서문|서언|서두|프롤로그|들어가는\s*[말글]|들어가며|여는\s*[말글]|책을\s*펴내며|"
    r"추천사|추천의\s*[말글]|감사의\s*[말글]|일러두기|헌사|(?:국문|영문)?\s*초록|제목·초록·서론|"
    r"맺음말|맺는\s*[말글]|맺으며|나가는\s*[말글]|나가며|나오는\s*[말글]|나오며|닫는\s*[말글]|결어|"
    r"에필로그|후기|해설|부록(?:\s*[0-9A-Z가-힣])?|공동\s*저자|저자\s*소개|연보|연표|용어\s*(?:해설|설명|풀이)|"
    r"(?:저자|역자|옮긴이|편집자|엮은이)의\s*[말글])" + _SEP
    + r"|^(?:서론|결론)(?=\s|$|[-–—·:：,(\[])"
    + r"|^(?:한글판|한국어판)\s*(?:서문|머리말|출판|출간|발간)")
_LATIN = re.compile(
    r"^(?:(?:translator|author|editor)['’]?s?['’]?\s+)?(?:"
    r"preface|foreword|prologue|introduction|abstract|acknowledge?ments?|dedication|"
    r"conclusions?|concluding\s+remarks|epilogue|afterword|postscript|appendix(?:\s+[0-9A-Z])?|glossary|notes|"
    r"vorwort|geleitwort|vorbemerkung(?:en)?|einleitung|einführung|schluss|schluß|schlusswort|nachwort|anhang|"
    r"literatur(?:verzeichnis)?|leseratschläge|register|"
    r"avant-propos|préface|conclusion|introducción|prólogo|conclusión|introduzione|prefazione|conclusione|"
    r"はじめに|序論|序文|おわりに|結論|前言|引言|结论|后记)" + _SEP, re.I)
# 책이 스스로 준 번호: 「1 Introduction」·「2. 서론」·「I. 서론」·「제1장 서론」
_OWN = re.compile(r"^(?:\d{1,3}\s*[.):]?\s+|[IVXLC]{1,6}\s*[.)]\s*|[Ⅰ-Ⅻ]\s*[.)]?\s*|제?\s*\d{1,3}\s*장\b)")


def _drop_file_number(title: str, file_no: int) -> str:
    """분할기가 파일 순번을 제목에도 겹쳐 쓴 «1. » 한 겹만 뗀다."""
    m = re.match(r"^\s*(\d{1,3})\s*[.)]\s+(.+)$", title)
    return m.group(2).strip() if m and int(m.group(1)) == file_no else title.strip()


def is_unnumbered(title: str) -> bool:
    """머리말·서론·결론·부록·참고문헌처럼 장 번호를 주지 않는 글인가."""
    from services.chapter_map import is_backmatter_title
    t = title.strip()
    if _OWN.match(t):
        return False
    return bool(_KO.match(t) or _LATIN.match(t) or is_backmatter_title(t))


def headings(items: list[tuple[int, str]]) -> list[str]:
    """[(파일 순번, 제목)] 순서대로 → 노트에 쓸 제목. 장이면 «01. 제목», 아니면 «제목»."""
    out, n = [], 0
    for file_no, raw in items:
        title = _drop_file_number(raw, file_no)
        if is_unnumbered(title):
            out.append(title)
        else:
            n += 1
            out.append(f"{n:02d}. {strip_redundant_number(title, n).lstrip('·:- ') or title}")
    return out


def file_number(stem: str) -> int:
    m = re.match(r"^(\d+)_", stem)
    return int(m.group(1)) if m else 0


# ── 원서 제목에 번역 제목 병기 ────────────────────────────────

def title_sidecar(ch_path: Path) -> Path:
    """번역한 장 제목을 두는 자리 — 번역 단계가 만드는 `_title_ko.txt` 와 같은 파일."""
    from services.translate import out_suffix
    return ch_path.with_name(ch_path.stem + "_title" + out_suffix() + ".txt")


def translated_title(ch_path: Path) -> str:
    """저장해 둔 번역 제목. 장 번호가 바뀌어 파일 이름이 어긋나도 제목으로 찾는다."""
    p = title_sidecar(ch_path)
    if not p.exists():
        want = re.sub(r"^\d+_", "", p.name)
        p = next((f for f in sorted(p.parent.glob("*_title_*.txt"))
                  if re.sub(r"^\d+_", "", f.name) == want), None)
    return p.read_text(encoding="utf-8", errors="ignore").strip() if p else ""


def save_translated_title(ch_path: Path, value) -> None:
    """요약할 때 받은 번역 제목을 남긴다. 번역 단계가 만든 것이 있으면 그대로 둔다."""
    from services.langdetect import looks_like
    from services.translate import target_language
    original = re.sub(r"^\d+_", "", ch_path.stem)
    text = " ".join(value.split()) if isinstance(value, str) else ""
    if text and not looks_like(original, target_language()) and not translated_title(ch_path):
        title_sidecar(ch_path).write_text(text, encoding="utf-8")


def bilingual(head: str, translated: str) -> str:
    """«01. Zwischen Magie und Ersatz» → «01. Zwischen Magie und Ersatz (주술과 대체 사이)»"""
    t = re.sub(r"^(?:\d{1,3}\s*[_.)]\s*)+", "", " ".join((translated or "").split()))
    # 본문 번역 규칙이 제목에도 원어를 병기해 둔 것 — 앞에 원제가 있으니 뺀다
    t = re.sub(r"\s*\([^()가-힣]*\)", "", t).strip(" .")
    bare = re.sub(r"^\d+\.\s*", "", head).strip()
    if not t or t.casefold() == bare.casefold() or f"({t})" in head:
        return head
    return f"{head} ({t})"
