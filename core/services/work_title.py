"""파일 이름이 아니라 글의 원래 제목으로 (2026-12-15 연구자 요청).

요약 노트·Word·한글의 제목이 파일 이름(«기술과 창세기 서두_자크 엘륄_TheologyAnd
Technology_1984»)으로 나갔다. 표제지·첫머리에 적힌 **원래 제목**을 쓴다.
  · 외국어 글: «Original Title(번역 제목)» — 원제를 앞에, 번역을 괄호에 (연구자 결정)
  · 한국어 글: 적힌 제목 그대로

새로 만드는 전체요약은 지시문이 title 을 함께 받아 적는다(chapter_wiki). 여기는 예전에
만든 책 몫이다 — 전체요약에 title 이 없으면 원문 첫머리를 AI 에게 보여 주고 한 번 묻는다.

★지어낸 제목을 싣지 않는다. 원제의 낱말이 **원문 첫머리에 실제로 적혀 있을 때만**
받는다. 확인되지 않으면 빈 문자열을 돌려주고, 부르는 쪽은 예전처럼 파일 이름을 쓴다.
결과는 전체요약 파일의 title 줄에 적어 두어 다음부터는 묻지 않는다.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from services.author_name import HEAD_CHARS, _source_head, is_foreign_text

MAX_LEN = 200
_WORD = re.compile(r"[^\W\d_]{3,}")


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


def verified(original: str, source_text: str) -> bool:
    """원제가 원문 첫머리에 있는가 — 세 글자 이상 낱말이 (거의) 모두 보여야 한다.
    표제지는 줄이 나뉘어 있어 통째로 견주지 않고 낱말로 본다."""
    original = " ".join((original or "").split())
    if not original or len(original) > MAX_LEN or "\n" in original:
        return False
    words = _WORD.findall(_fold(original))
    if not words:
        return False
    hay = set(_WORD.findall(_fold((source_text or "")[:HEAD_CHARS])))
    hit = sum(1 for w in words if w in hay)
    return hit == len(words) if len(words) <= 4 else hit / len(words) >= 0.85


def _unwrap(title: str) -> str:
    """제목 전체를 감싼 따옴표만 벗긴다. 제목에 든 따옴표(«… nach dem „Tode Gottes“»)는 남긴다."""
    t = title.strip()
    for a, b in (('"', '"'), ("“", "”"), ("„", "“"), ("«", "»"), ("『", "』"), ("「", "」")):
        if len(t) > 2 and t[0] == a and t[-1] == b and not any(q in t[1:-1] for q in (a, b)):
            return t[1:-1].strip()
    return t


def display(original: str, translated: str = "") -> str:
    original = " ".join((original or "").split())
    translated = " ".join((translated or "").split())
    if translated and translated.casefold() != original.casefold():
        return f"{original}({translated})"
    return original


def _ask_ai(stem: str, head: str, target_name: str) -> dict:
    import llm_providers as llm
    provider, model = llm.wiki_provider_model()
    system = ("You are a careful librarian. Output one JSON object only: "
              '{"original": "...", "translated": "..."}. '
              '"original" is the title of the work exactly as printed at the beginning of the '
              "given text (join a title broken over several lines with spaces; no author, no "
              'journal, no chapter number). If no title is printed there, use "". '
              f'"translated" is that title in {target_name}; if the title is already in '
              f'{target_name}, use "".')
    prompt = f"File name (may hint, but is NOT the title): {stem}\n\nText (beginning of the work):\n{head}"
    return llm.complete_json(provider, model, system, prompt, max_tokens=256, retries=1) or {}


def find(stem: str, source_text: str, ask=None, target_name: str = "Korean") -> str:
    """보여 줄 제목. 원문에서 확인되지 않으면 빈 문자열."""
    head = (source_text or "")[:HEAD_CHARS]
    if len(head.strip()) < 200:
        return ""
    try:
        got = (ask or _ask_ai)(stem, head, target_name)
        if isinstance(got, str):
            got = json.loads(got)
    except Exception:
        return ""                      # AI 가 연결돼 있지 않아도 내보내기는 계속한다
    original = _unwrap(str((got or {}).get("original") or ""))
    if not verified(original, source_text):
        return ""
    translated = _unwrap(str((got or {}).get("translated") or ""))
    if not is_foreign_text(source_text) or len(translated) > MAX_LEN:
        translated = ""
    return display(original, translated)


def _remember(ov_file: Path | None, title: str) -> None:
    if not ov_file or not Path(ov_file).exists():
        return
    try:
        from services.chapters import frontmatter_end
        text = Path(ov_file).read_text(encoding="utf-8")
        if not text.startswith("---\n") or re.search(r"(?m)^title:", text[:frontmatter_end(text)]):
            return
        Path(ov_file).write_text("---\n" + f"title: {title}\n" + text[4:], encoding="utf-8")
    except OSError:
        pass


def ensure(ws_name: str, stem: str, known: str = "", ov_file: Path | None = None, ask=None) -> str:
    """원래 제목을 돌려준다. 모르면 빈 문자열(부르는 쪽이 파일 이름을 쓴다)."""
    known = " ".join((known or "").split())
    if known:
        return known
    try:
        src = _source_head(ws_name, stem)
        from services.translate import target_language
        import services.langdetect as langdetect
        target_name = langdetect.name(target_language(), "en") or "Korean"
    except Exception:
        return ""
    title = find(stem, src, ask=ask, target_name=target_name)
    if title:
        _remember(ov_file, title)
    return title
