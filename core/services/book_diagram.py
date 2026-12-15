# -*- coding: utf-8 -*-
"""«전체 내용 흐름도» — 모든 장을 한 장에 담은 도식 (2026-12-15 연구자 요청).

장별 요약을 바탕으로 책 전체의 논증이 장에서 장으로 어떻게 이어지는지 그린다. 번호 있는
장이 하나라도 빠지면 한 번 더 시키고, 그래도 빠지면 넣지 않는다 — «전체»라고 적힌 그림에
빠진 장이 있으면 그릇된 그림이기 때문이다.

전체요약 파일의 개요 아래에 넣어 두므로 옵시디언·Word·한글이 모두 같은 그림을 쓴다.
"""
from __future__ import annotations

import re
from pathlib import Path

import llm_providers as llm
from services import diagram, note_i18n as NI
from services.common import append_log

NONE_MARK = "book_diagram: none"          # 그릴 수 없던 책 — 내보낼 때마다 다시 묻지 않는다

PROMPT = """다음은 책 『{book}』의 장별 요약이다. 책 전체의 논증이 장에서 장으로 어떻게 이어지는지 도식 하나로 그린다. {tgt}로 쓴다.

- ⭐⭐ 번호 있는 **모든 장**({numbers})이 상자에 들어가야 한다. 장의 상자 글은 «{example}»처럼 장 번호로 시작하고, 그 장의 핵심 주장을 18자 안팎으로 쓴다.
- 상자는 모두 {most}개를 넘지 않는다. 장이 많으면 이어진 장을 «{group}»처럼 한 상자에 묶는다(번호가 이어진 장끼리만).
- 책의 출발 물음(role start) 하나와 책 전체의 결론(role result) 하나를 더한다. 책의 중심이 되는 장은 role key(1개), 나머지 장은 point로 한다.
- {detail}
- ⭐⭐ 화살표와 label은 아래 요약이 실제로 말하는 관계만 쓴다. 요약에 관계가 드러나지 않으면 label 없이 책의 순서대로 잇는다. 없는 인과를 지어내지 않는다.
- label은 12자 안팎으로, "from이 to를 (label)"로 읽어 뜻이 맞게 쓴다. 저자가 가능성으로만 말한 관계는 weak를 true로 둔다.
- 들어오는 화살표가 없는 상자는 3개 이하로 하고, 한 줄로만 늘어놓지 않는다. 장과 장, 논거와 장의 관계가 보이게 위에서 아래로 흐르게 한다.
- terms: 도식 글에 나온 말 가운데 고등학생이 모를 만한 용어를 많아도 6개 풀이한다. term은 도식에 쓴 글자 그대로, meaning은 요약에서 쓰인 뜻을 쉬운 말 한 문장(60자 안팎)으로. 요약에 뜻이 없으면 사전적인 뜻만 쓰고 끝에 "(일반적 뜻)"을 붙인다.
{again}
[출력] JSON 객체 하나만:
{{"nodes": [{{"id": "a", "label": "", "role": "start|key|point|result|limit"}}], "edges": [{{"from": "a", "to": "b", "label": "", "weak": false}}], "terms": [{{"term": "", "meaning": ""}}]}}

[장별 요약]
{secs}"""


def _numbers(heads: list[str]) -> list[int]:
    return [int(m.group(1)) for h in heads if (m := re.match(r"(\d+)\. ", h or ""))]


def covered(code: str) -> set[int]:
    """도식의 상자들이 담은 장 번호 — «3장 …», «3~5장 …», «Chapter 3», «Chapters 3-5»."""
    out: set[int] = set()
    for ln in code.splitlines():
        m = diagram._NODE.match(ln)
        if not m:
            continue
        label = diagram._unesc(m.group(2))
        for a, b in re.findall(r"(\d{1,3})(?:\s*[~–-]\s*(\d{1,3}))?\s*(?:장|章)", label) + \
                re.findall(r"(?i)^(?:ch(?:apters?|\.)|kapitel|chapitres?|cap[ií]tulos?|capitol[oi]|hoofdstuk(?:ken)?|глав[аы])"
                           r"\s*(\d{1,3})(?:\s*[~–-]\s*(\d{1,3}))?", label):
            out.update(range(int(a), int(b or a) + 1))
    return out


def _overview(body: str, limit: int = 1200) -> str:
    """장 요약 본문에서 «개요» 글만 — 요약 한 줄보다 장 사이의 관계가 잘 드러난다."""
    out, inside = [], False
    for ln in (body or "").split("\n"):
        if ln.startswith("## "):
            if inside:
                break
            inside = NI.is_heading(ln, "overview")
        elif inside:
            out.append(ln)
    return "\n".join(out).strip()[:limit]


def generate(book: str, sections: list[dict]) -> str:
    """도식 구획(제목·도식·용어 풀이). sections 는 head·summary 를 가진다. 그릴 수 없으면 빈 문자열."""
    from services.translate import target_language
    from services.langdetect import name
    numbers = _numbers([s.get("head", "") for s in sections])
    if len(numbers) < 2:
        return ""
    korean = target_language() == "ko"
    secs = "\n\n".join(f"[{s.get('head', '')}]\n{s.get('summary', '')}\n{_overview(s.get('body', ''))}".strip() for s in sections)
    spare = diagram.MAX_NODES - 2 - len(numbers)
    detail = (f"장의 상자 말고도, 장마다 그 장의 핵심 개념이나 논거를 1~2개씩 따로 상자로 두어 그 장과 화살표로 잇는다(모두 {spare}개까지, "
              "장 번호 없이, role은 point나 limit)." if spare >= len(numbers) else "그 밖의 상자는 두지 않는다.")
    again = ""
    prov, model = llm.wiki_provider_model()
    for _ in range(2):
        data = llm.complete_json(prov, model, "", PROMPT.format(
            book=book, tgt=name(target_language()) or "한국어", numbers=", ".join(map(str, numbers)), most=diagram.MAX_NODES, detail=detail,
            example="1장 습관은 신호에서 시작된다" if korean else "Chapter 1: habits start with cues",
            group="3~5장 …" if korean else "Chapters 3-5: …", secs=secs, again=again), max_tokens=6000)
        code = diagram.to_mermaid(data)
        missing = sorted(set(numbers) - covered(code))
        if code and not missing:
            terms = diagram.terms_md(data)
            return f"## {NI.book_diagram_heading()}\n\n```mermaid\n{code}\n```" + (f"\n\n{terms}" if terms else "")
        again = f"- ⚠️ 앞서 그린 도식에는 {', '.join(map(str, missing))}장이 빠졌다(이어지지 않은 상자도 빠진 것이다). 이번에는 모두 넣고 화살표로 잇는다.\n"
    append_log(f"전체 내용 흐름도를 넣지 않음 — 빠진 장 {missing or '없음'}: {book[:60]}")
    return ""


def place(intro: str, block: str) -> str:
    """개요 글 다음, «핵심 키워드» 앞에 넣는다."""
    if not block:
        return intro
    lines = intro.split("\n")
    at = next((i for i, ln in enumerate(lines) if NI.is_heading(ln, "keywords")), len(lines))
    return "\n\n".join(x for x in ("\n".join(lines[:at]).rstrip(), block, "\n".join(lines[at:]).lstrip("\n")) if x)


def ensure(book: str, sections: list[dict], intro: str, ov_file: Path | None) -> str:
    """도식이 없는 예전 전체요약이면 한 번 그려 파일에 적어 두고, 도식이 든 개요를 돌려준다."""
    if not diagram.enabled() or diagram.find(intro) or not ov_file or not Path(ov_file).exists():
        return intro
    text = Path(ov_file).read_text(encoding="utf-8")
    if NONE_MARK in text or intro not in text:
        return intro
    try:
        block = generate(book, sections)
    except Exception as e:
        append_log(f"전체 내용 흐름도 건너뜀(무시): {type(e).__name__} {str(e)[:100]}")
        return intro                           # AI 가 연결돼 있지 않아도 내보내기는 계속한다
    placed = place(intro, block)
    if block:
        text = text.replace(intro, placed, 1)
    elif text.startswith("---\n"):
        text = f"---\n{NONE_MARK}\n" + text[4:]
    Path(ov_file).write_text(text, encoding="utf-8")
    return placed
