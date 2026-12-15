#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""장별 요약의 «내용 흐름도» 도식 (2026-12-15).

AI 에게는 상자(nodes)와 화살표(edges) 목록만 받고, Mermaid 문법은 여기서 만든다.
모델이 문법을 직접 쓰면 괄호·따옴표 하나로 그림 전체가 오류 상자가 되기 때문이다.
목록이 부실하면 도식만 빠지고 요약은 그대로 남는다.

Mermaid 를 그리지 못하는 곳(Word·한글·앱 미리보기)에는 flow_text() 로 화살표
글 목록을 넣는다.
"""
from __future__ import annotations

import re

import llm_providers as llm
from services import note_i18n as NI

MAX_NODES = 12
MAX_LABEL = 40
MAX_EDGE_LABEL = 16
MAX_TERMS = 6
MAX_MEANING = 160

# 역할 → 색. 글자색까지 정해 두어 옵시디언 밝은·어두운 화면 모두에서 읽힌다.
STYLES = {
    "start":  "fill:#1b3a57,stroke:#1b3a57,color:#ffffff",
    "key":    "fill:#a33a32,stroke:#a33a32,color:#ffffff",
    "point":  "fill:#e5f2fd,stroke:#b9d3e8,color:#0b4f94",
    "result": "fill:#d9eee4,stroke:#b3d6c5,color:#1f5140",
    "limit":  "fill:#f6e7c9,stroke:#e0cb9f,color:#664a14",
}

PROMPT_FIELD = """,
  "diagram": {"nodes": [{"id": "a", "label": "상자 글", "role": "start|key|point|result|limit"}], "edges": [{"from": "a", "to": "b", "label": "", "weak": false}], "terms": [{"term": "어려운 말", "meaning": "쉬운 뜻풀이"}]}"""

PROMPT_RULE = """
[도식 — "diagram"]
- 이 장의 논증 흐름이나 개념 관계를 한눈에 보는 그림이다. 상자 4~10개, 위에서 아래로 흐르게 한다.
- ⭐⭐ 상자와 화살표는 모두 [장 전문]이 실제로 말하는 내용과 관계여야 한다. 원문에 없는 인과·분류·적용을 그림으로 만들어 내지 않는다.
- label은 18자 안팎의 짧은 명사구로, 요약과 같은 언어·같은 용어로 쓴다.
- role: start=출발점이 되는 문제·배경, key=이 장의 중심 개념(1개), point=논거·요소, result=결론·귀결, limit=저자가 자기 주장에 스스로 단 유보·한계(다음 주장의 이유가 되는 말은 point).
- ⭐ 화살표는 원문이 두 내용을 직접 이어 말할 때만 긋는다. 글에서 차례로 나온다는 이유만으로 잇지 않는다.
- 화살표는 from에서 to로 읽는다. label을 붙이면 "from이 to를 (label)"로 읽어 뜻이 맞아야 한다 — 새 관점이 옛 관점을 비판하면 from이 새 관점이다.
- edges의 label은 관계가 화살표만으로 분명하지 않을 때만 짧게 쓴다(예: 비판, 전제). 원문이 가능성으로만 말한 관계는 weak를 true로 둔다.
- ⭐ terms: 도식의 상자·화살표 글에 나온 말 가운데 **고등학생이 모를 만한 용어**를 모두 풀이한다(없으면 빈 목록, 많아도 6개). term은 도식에 쓴 글자 그대로, meaning은 이 장에서 쓰인 뜻을 쉬운 말 한 문장(60자 안팎)으로 쓴다. 이 장에 뜻이 나오지 않으면 사전적인 뜻만 쓰고 끝에 "(일반적 뜻)"을 붙인다.
- 관계나 흐름으로 그릴 만한 내용이 없으면 nodes와 edges를 빈 목록으로 둔다.
"""

_SECTION_FENCE = re.compile(r"```mermaid[^\n]*\n(.*?)\n```", re.S)
_NODE = re.compile(r'^\s*(n\d+)\["(.*)"\]:::\w+\s*$')
_EDGE = re.compile(r'^\s*(n\d+) (?:-->|-\.->)(?:\|"(.*)"\|)? (n\d+)\s*$')
_ESCAPES = (("#", "#35;"), ('"', "#quot;"), ("<", "#lt;"), (">", "#gt;"), ("`", "#96;"))


def enabled() -> bool:
    return bool(llm.get_pref("wiki_diagram", True))


def _clean(value, limit: int) -> str:
    s = value if isinstance(value, str) else ""
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"\s+", " ", s).replace("**", "").strip()
    # «1. 제목»·«- 제목»은 Mermaid 가 마크다운 목록으로 읽어 오류 글로 바꾼다.
    s = re.sub(r"^(?:\d+[.)]|[-*+])\s+", "", s)
    return s if len(s) <= limit else s[:limit - 1].rstrip() + "…"


def _esc(s: str) -> str:
    for raw, code in _ESCAPES:
        s = s.replace(raw, code)
    return s


def _unesc(s: str) -> str:
    for raw, code in reversed(_ESCAPES):
        s = s.replace(code, raw)
    return s


def to_mermaid(data) -> str:
    """AI 가 준 목록 → Mermaid 코드. 그릴 만하지 않으면 빈 문자열."""
    if not isinstance(data, dict):
        return ""
    raw_nodes, raw_edges = data.get("nodes"), data.get("edges")
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        return ""
    nodes: dict[str, tuple[str, str]] = {}
    for n in raw_nodes:
        if not isinstance(n, dict):
            continue
        key, label = str(n.get("id", "")).strip(), _clean(n.get("label"), MAX_LABEL)
        if key and label and key not in nodes and len(nodes) < MAX_NODES:
            role = n.get("role")
            nodes[key] = (label, role if isinstance(role, str) and role in STYLES else "point")
    edges, seen = [], set()
    for e in raw_edges:
        if not isinstance(e, dict):
            continue
        a, b = str(e.get("from", "")).strip(), str(e.get("to", "")).strip()
        if a in nodes and b in nodes and a != b and (a, b) not in seen:
            seen.add((a, b))
            edges.append((a, b, _clean(e.get("label"), MAX_EDGE_LABEL), e.get("weak") is True))
    used = {k for a, b, *_ in edges for k in (a, b)}
    nodes = {k: v for k, v in nodes.items() if k in used}     # 이어지지 않은 상자는 뺀다
    if len(nodes) < 3 or len(edges) < 2:
        return ""
    ids = {k: f"n{i}" for i, k in enumerate(nodes, 1)}
    # 기본 너비(200)는 한글 낱말 중간에서 줄을 바꾼다
    out = ['%%{init: {"flowchart": {"wrappingWidth": 280}}}%%', "flowchart TD"]
    out += [f'    {ids[k]}["{_esc(label)}"]:::{role}' for k, (label, role) in nodes.items()]
    for a, b, label, weak in edges:
        arrow = "-.->" if weak else "-->"
        mid = f'|"{_esc(label)}"|' if label else ""
        out.append(f"    {ids[a]} {arrow}{mid} {ids[b]}")
    roles = {role for _, role in nodes.values()}
    out += [f"    classDef {r} {css},rx:14,ry:14" for r, css in STYLES.items() if r in roles]
    return "\n".join(out)


def terms_md(data) -> str:
    """도식 아래에 붙일 «용어 풀이» 목록. 도식에 실제로 나온 말만 싣는다."""
    code = to_mermaid(data)
    raw = data.get("terms") if code else None
    if not isinstance(raw, list):
        return ""
    shown = re.sub(r"\s+", "", _unesc("\n".join(
        ln for ln in code.splitlines() if _NODE.match(ln) or _EDGE.match(ln))))
    out, seen = [], set()
    for t in raw:
        if not isinstance(t, dict):
            continue
        term, meaning = _clean(t.get("term"), MAX_LABEL), _clean(t.get("meaning"), MAX_MEANING)
        key = re.sub(r"\s+", "", term)
        if key and meaning and key in shown and key not in seen and len(out) < MAX_TERMS:
            seen.add(key)
            out.append(f"- **{term}** — {meaning}")
    return f"**{NI.column('terms')}**\n\n" + "\n".join(out) if out else ""


def section(code: str, terms: str = "") -> str:
    return f"{NI.md_heading('diagram')}\n\n```mermaid\n{code}\n```" + (f"\n\n{terms}" if terms else "")


def insert(body: str, code: str, terms: str = "") -> str:
    """도식 구획을 «주요 내용» 앞에 넣는다. 그 제목이 없으면 맨 앞."""
    return _insert_block(body, section(code, terms)) if code else body


def _insert_block(body: str, block: str) -> str:
    lines = body.split("\n")
    at = next((i for i, ln in enumerate(lines) if NI.is_heading(ln, "main")), 0)
    head, tail = "\n".join(lines[:at]).rstrip(), "\n".join(lines[at:]).lstrip("\n")
    return "\n\n".join(x for x in (head, block, tail) if x)


def find(body: str) -> str:
    m = _SECTION_FENCE.search(body or "")
    return m.group(1) if m else ""


def titled(body: str, head: str) -> str:
    """도식 제목에 장 번호를 붙인다 — «## 3장 내용 흐름도». head 는 노트의 장 제목(«03. …»).

    제목이 아니라 **도식 바로 위 제목 줄**을 찾으므로 예전 이름(«한눈에 보기»)도 바뀐다."""
    m = re.match(r"(\d+)\. ", head or "")
    name = NI.diagram_heading(int(m.group(1)) if m else None)
    return re.sub(r"(?m)^(#{1,6}) [^\n]+(\n+```mermaid)", lambda k: f"{k.group(1)} {name}{k.group(2)}", body, count=1)


# 도식(Mermaid 또는 옵시디언에 넣은 그림)과 바로 아래 «용어 풀이»
_BLOCK = re.compile(r"(?m)^(?:```mermaid[^\n]*\n.*?\n```|!\[\[[^\]\n]+ 흐름도 \d+\.png(?:\|\d+)?\]\])"
                    r"(?:\n+\*\*(?:" + "|".join(re.escape(v) for v in NI.TABLE["terms"].values())
                    + r")\*\*\n+(?:- [^\n]+(?:\n|\Z))+)?", re.S)


def hide(body: str) -> tuple[str, list[str]]:
    """AI 에게 노트를 다시 쓰게 하기 전에 도식을 «⟦도식 1⟧» 표시로 바꿔 둔다."""
    kept: list[str] = []

    def swap(m):
        kept.append(m.group(0).rstrip("\n"))
        return f"⟦도식 {len(kept)}⟧" + ("\n" if m.group(0).endswith("\n") else "")
    return _BLOCK.sub(swap, body or ""), kept


def restore(body: str, kept: list[str]) -> str | None:
    """표시를 도식으로 되돌린다. 빠진 것이 있으면 None — 하나뿐이면 «주요 내용» 앞에 넣는다."""
    gone = []
    for n, block in enumerate(kept, 1):
        mark = f"⟦도식 {n}⟧"
        if body.count(mark) == 1:
            body = body.replace(mark, block)
        else:
            gone.append(block)
    if not gone:
        return body
    if len(kept) > 1:
        return None
    return _insert_block(body.replace("⟦도식 1⟧", ""), f"{NI.md_heading('diagram')}\n\n{gone[0]}")


def flow_text(md: str) -> str:
    """Mermaid 를 못 그리는 출력용: 도식 → «- 가 → 나, 다» 글 목록."""
    def convert(m):
        labels, flows = {}, {}
        for ln in m.group(1).splitlines():
            if n := _NODE.match(ln):
                labels[n.group(1)] = _unesc(n.group(2))
            elif e := _EDGE.match(ln):
                a, rel, b = e.groups()
                flows.setdefault(a, []).append((b, _unesc(rel or "")))
        if not flows or any(k not in labels for a, bs in flows.items() for k in (a, *(b for b, _ in bs))):
            return m.group(0)          # 사람이 직접 고친 도식 — 잘못 옮기느니 그대로 둔다
        return "\n".join(
            f"- {labels[a]} → " + ", ".join(labels[b] + (f" ({rel})" if rel else "") for b, rel in bs)
            for a, bs in flows.items())
    return _SECTION_FENCE.sub(convert, md)
