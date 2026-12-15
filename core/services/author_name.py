"""외국인 저자 이름에 원어(알파벳) 표기를 붙인다 — «자크 엘륄(Jacques Ellul)» (2026-12-15).

연구자 요청: 한글 문서의 저자 줄에 외국인 저자는 알파벳 이름까지 적는다.

새로 만드는 전체요약은 지시문이 처음부터 «번역 표기(원어 표기)»로 적게 한다
(chapter_wiki). 여기는 **예전에 만든 책** 몫이다 — 전체요약의 author 가 «자크 엘륄»
처럼 한글뿐이면, 원문 첫머리를 AI 에게 보여 주고 원어 철자를 한 번 물어 채운다.

★지어낸 이름을 싣지 않는다. AI 가 돌려준 철자의 낱말이 **원문에 실제로 적혀 있을
때만** 받는다. 원문에 없으면 그대로 한글 이름만 둔다. 물어본 결과는 전체요약 파일의
author 줄에 적어 두어 다음부터는 묻지 않는다.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

_LATIN = re.compile(r"[A-Za-zÀ-ɏ]")
_HANGUL = re.compile(r"[가-힣]")
_NAME_OK = re.compile(r"[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ .'’\-]{1,58}")
HEAD_CHARS = 6000


def has_original(author: str) -> bool:
    return bool(_LATIN.search(author or ""))


def needs_original(author: str) -> bool:
    """한글로만 적힌 이름인가."""
    return bool(author) and bool(_HANGUL.search(author)) and not has_original(author)


def is_foreign_text(text: str) -> bool:
    """원문이 한글 글이 아닌가 — 한국어 책의 한국인 저자에게는 묻지 않는다."""
    letters = [c for c in (text or "")[:HEAD_CHARS] if c.isalpha()]
    if len(letters) < 200:
        return False
    return sum(1 for c in letters if _HANGUL.match(c)) / len(letters) < 0.2


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).casefold()


def verified(original: str, source_text: str) -> bool:
    """돌려받은 철자가 원문에 실제로 있는가 — 이름의 낱말(두 글자 이상)이 모두 보여야 한다."""
    original = (original or "").strip()
    if not _NAME_OK.fullmatch(original):
        return False
    words = [w for w in re.split(r"[ .'’\-]+", _fold(original)) if len(w) >= 2]
    if not words:
        return False
    hay = set(re.findall(r"[a-z]+", _fold(source_text)))
    return all(w in hay for w in words)


def join(author: str, original: str) -> str:
    return f"{author.strip()}({original.strip()})"


def _ask_ai(author: str, head: str) -> str:
    import llm_providers as llm
    provider, model = llm.wiki_provider_model()
    system = ("You are a careful librarian. Answer with the author's name exactly as it is "
              "spelled in the given text, on one line, nothing else. If the name is not in "
              "the text, answer with an empty line.")
    prompt = (f"Author (as transliterated): {author}\n\n"
              f"Text (beginning of the work):\n{head}\n\n"
              "Author's name as spelled in the text:")
    out = llm.complete(provider, model, system, prompt, max_tokens=64) or ""
    return out.strip().splitlines()[0].strip(" \"'`*") if out.strip() else ""


def find_original(author: str, source_text: str, ask=None) -> str:
    """원어 철자. 물을 까닭이 없거나, 물었는데 원문에서 확인되지 않으면 빈 문자열."""
    if not needs_original(author) or not is_foreign_text(source_text):
        return ""
    head = (source_text or "")[:HEAD_CHARS]
    try:
        cand = (ask or _ask_ai)(author, head)
    except Exception:
        return ""                      # AI 가 연결돼 있지 않아도 내보내기는 계속한다
    return cand if verified(cand, source_text) else ""


def _source_head(ws_name: str, stem: str) -> str:
    from services import chapter_map as cmap
    out = ""
    for f in cmap.chapter_files(ws_name, stem)[:3]:
        out += f.read_text(encoding="utf-8", errors="ignore")[:HEAD_CHARS] + "\n"
        if len(out) >= HEAD_CHARS:
            break
    return out


def _remember(ov_file: Path | None, author: str, full: str) -> None:
    """전체요약 파일의 author 줄을 바꿔 적는다 — 다음부터는 묻지 않게."""
    if not ov_file or not Path(ov_file).exists():
        return
    try:
        text = Path(ov_file).read_text(encoding="utf-8")
        from services.chapters import frontmatter_end
        cut = frontmatter_end(text)
        head, rest = text[:cut], text[cut:]
        new_head, n = re.subn(r"(?m)^author:\s*" + re.escape(author) + r"\s*$", f"author: {full}", head, count=1)
        if n:
            Path(ov_file).write_text(new_head + rest, encoding="utf-8")
    except OSError:
        pass


def ensure(ws_name: str, stem: str, author: str, ov_file: Path | None = None, ask=None) -> str:
    """저자 이름을 돌려준다 — 한글뿐인 외국인 저자면 «한글(원어)»로 채워서."""
    author = (author or "").strip()
    if not needs_original(author):
        return author
    try:
        src = _source_head(ws_name, stem)
    except Exception:
        return author
    original = find_original(author, src, ask=ask)
    if not original:
        return author
    full = join(author, original)
    _remember(ov_file, author, full)
    return full
