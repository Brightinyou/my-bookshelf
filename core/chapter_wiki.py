#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""챕터 모드 위키 생성기 (2026-06-09). gemini_wiki.py 보완 모듈.

긴 책을 '진짜 장 구조'가 있을 때만 장별로 생성(제목은 원전 그대로, 작명 금지).
분할 캐스케이드: ①MD ## 헤딩 → ②인쇄된 목차(TOC) 복원 → ③둘 다 없으면 단일.
출력: A(한 노트 허브) + B(장별 개별 노트). 모드 full / add-chapters / (A단독은 추후).
"""
import os, re, sys, json, time, datetime, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path.home() / ".local/bin"))
import config as cfg
import gemini_wiki as gw   # nfc, rebuild_citations, make_filename, OUT_DIR, get_key
import llm_providers as llm
import source_metadata as smeta
from services import glossary as gloss   # 용어 표기 통일 (2026-08-29)

DONE_DIR = cfg.DONE_DIR
MAX_CHAPTERS = 30
CHAPTER_MIN_CHARS = 2500

# ── 요약 분량: 원문 대비 % 슬라이더 (설정 탭, pref_wiki_length_pct. 기본 15%) ──
# 요약 '주요 내용' 본문의 목표 분량 = 원문 글자수 × (pct/100), min_body 자 바닥
# (짧은 장이 빈약해지지 않게). 소제목·인용·키워드·개요 문장수·최대 출력 토큰은
# 모두 pct와 목표 분량에서 연속적으로 파생한다.
WIKI_PCT_MIN, WIKI_PCT_MAX, WIKI_PCT_DEFAULT = 5, 40, 15

def wiki_pct() -> int:
    """설정된 원문 대비 목표 비율(%). [5,40] 범위로 강제."""
    try:
        v = int(llm.get_pref("wiki_length_pct", WIKI_PCT_DEFAULT))
    except (TypeError, ValueError):
        v = WIKI_PCT_DEFAULT
    return max(WIKI_PCT_MIN, min(WIKI_PCT_MAX, v))

def _length_params(eff_chars: int) -> dict:
    """원문 실효 글자수 eff_chars와 pct에서 생성 파라미터를 파생."""
    pct = wiki_pct()
    min_body = int(1200 + pct * 90)                        # 짧은 장 바닥(5%→1650…40%→4800)
    target = max(min_body, int(eff_chars * pct / 100))     # 목표 본문 글자수
    n_sub = max(3, min(24, round(target / 700)))           # 소제목 ~700자당 1개
    per_sub = max(1, target // n_sub)
    n_cite = max(3, min(14, round(n_sub * 0.7)))
    kw_lo = max(5, 4 + pct // 8);        n_kw = f"{kw_lo}~{kw_lo + 4}"
    ov_lo = 3 + pct // 10;               sent_ov = f"{ov_lo}~{ov_lo + 2}"
    intro_lo = 5 + pct // 8;             intro_sent = f"{intro_lo}~{intro_lo + 3}"
    max_out = min(64000, max(6000, int(target * 2.6)))     # 한글 여유(제공자 상한 내)
    return {"pct": pct, "target": target, "n_sub": n_sub, "per_sub": per_sub,
            "n_cite": n_cite, "n_kw": n_kw, "sent_ov": sent_ov,
            "intro_sent": intro_sent, "max_out": max_out}

_IMG_RE  = re.compile(r"!\[[^\]]*\]\([^)]*\)\s*")
_HEAD_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
_NOTE_TITLE_RE = re.compile(r"^\s*\d+[.)]\s")
_NOTE_SECTION = {"notes", "endnotes", "bibliography", "references", "index",
                 "works cited", "acknowledgments", "주", "미주", "참고문헌", "찾아보기"}
_RUNHEAD = None   # 책별 러닝헤더(책제목) 정규식 — chapter_split에서 설정


# ── MD 찾기 ──
def find_layout_md(stem: str):
    target = gw.nfc(stem)
    for md in DONE_DIR.glob("*/2_md/*.md"):
        if gw.nfc(md.stem) == target:
            return md
    return None

def find_txt(stem: str):
    """이름으로 원본 TXT 찾기 — 지금 쓰는 폴더를 먼저 보고, 옛 폴더로 물러난다.

    ★2026-08-30. 여기가 «Wiki 생성을 눌렀는데 아무 일도 안 난다»의 절반이었다.
    앞의 두 자리(`*/1_txt/`, `raw/processed/`)는 v0.9.0에서 쓰기를 멈춘 옛 자리라
    지금 설치본에는 파일이 하나도 없다. 그래서 이름으로 찾으면 언제나 None이 나왔고,
    process_book은 «소스 없음 (재처리 필요)»로 죽었다. 실제 TXT는 2_변환TXT와
    3_챕터/<책>/ 에 있다.
    """
    target = gw.nfc(stem)
    for cand in (cfg.TXT_DIR.glob("*.txt"),          # 2_변환TXT — 지금 쓰는 자리
                 cfg.CHAPTERS_DIR.glob("*/*.txt"),   # 3_챕터/<책>/ — 장 단위
                 DONE_DIR.glob("*/1_txt/*.txt"),     # 옛 자리
                 gw.SRC_DIR.glob("*.txt")):          # 옛 자리(PROCESSED_DIR)
        for f in cand:
            if gw.nfc(f.stem) == target:
                return f
    return None

def _strip_noise(md: str) -> str:
    md = _IMG_RE.sub("", md)
    md = re.sub(r"<!--.*?-->", "", md, flags=re.DOTALL)
    return md.replace("\x0c", "\n")

def _is_note_title(t: str) -> bool:
    s = t.strip().lower()
    return bool(_NOTE_TITLE_RE.match(t.strip())) or s in _NOTE_SECTION


# ── 한국어 주요 장 제목 감지 ──
_KO_MAJOR_CH_RE = re.compile(
    r"^(?:제\s*)?(\d+)\s*장\b"           # "1장", "제 2 장" 등
    r"|^(머리말|서론|서문|결론|에필로그|프롤로그|후기|맺음말|맺는말|들어가며|나가며)$",
    re.IGNORECASE,
)

def _is_ko_major_chapter(title: str) -> bool:
    return bool(_KO_MAJOR_CH_RE.match(title.strip()))


# ── ① MD ## 헤딩 기반(의미 단위) ──
def heading_chapters(md: str):
    lines = md.split("\n")

    # 한국어 장 구조가 있으면 N장/머리말 헤딩만 분할 기준으로 사용
    headings = [_HEAD_RE.match(ln) for ln in lines]
    ko_major = [m.group(2).strip() for m in headings if m and _is_ko_major_chapter(m.group(2))]
    use_ko_only = len(ko_major) >= 2   # N장 제목이 2개 이상이면 한국어 모드

    segs, cur = [], {"title": "서두", "lines": []}
    for ln in lines:
        m = _HEAD_RE.match(ln)
        if m and not _is_note_title(m.group(2)):
            title = m.group(2).strip()
            if use_ko_only and not _is_ko_major_chapter(title):
                cur["lines"].append(ln)   # 소절 헤딩은 본문에 포함
                continue
            if cur["lines"] or segs:
                segs.append(cur)
            cur = {"title": title, "lines": [ln]}
        else:
            cur["lines"].append(ln)
    segs.append(cur)
    chs = [(s["title"], "\n".join(s["lines"]).strip())
           for s in segs if "\n".join(s["lines"]).strip()]
    merged = []
    for t, b in chs:
        if merged and len(b) < CHAPTER_MIN_CHARS:
            merged[-1][1] += "\n\n" + b
        else:
            merged.append([t, b])
    total = sum(len(b) for _, b in merged) or 1
    big = max((len(b) for _, b in merged), default=0)
    if len(merged) >= 3 and big < 0.60 * total:          # 신뢰 가능한 의미 단위
        while len(merged) > MAX_CHAPTERS:
            i = min(range(1, len(merged)), key=lambda k: len(merged[k][1]))
            merged[i-1][1] += "\n\n" + merged[i][1]; del merged[i]
        return [(t, b) for t, b in merged]
    return None


# ── ② 인쇄된 목차(TOC) 복원 ──
def _mk_re(text: str):
    toks = re.findall(r"[A-Za-z]+", text)
    words = []
    for tok in toks:
        words += re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[A-Z]", tok) or [tok]
    words = words[:9]
    if len([w for w in words if len(w) >= 3]) < 2:
        return None
    return re.compile(r"[^A-Za-z]*".join(words), re.I)

def parse_toc(txt: str, head_chars: int = 14000):
    lines = txt[:head_chars].split("\n")
    entries, expect = [], 1
    for i, ln in enumerate(lines):
        m = re.match(r"^\s*(\d+)\.\s+([A-Za-z].*\S)\s*$", ln)
        if not m:
            continue
        num, title = int(m.group(1)), m.group(2).strip()
        cand = expect if (num == expect or num % 10 == expect) else num
        if cand != expect:
            continue
        sub = []
        for nxt in lines[i+1:i+3]:
            s = nxt.strip()
            if not s or re.match(r"^\s*\d+\.\s", s) or re.fullmatch(r"[\d\s.]+", s):
                break
            sub.append(re.sub(r"\s+\d+\s*$", "", s).strip())
            if len(" ".join(sub)) > 22:
                break
        entries.append((expect, [title] + sub)); expect += 1
    return entries

_ROMAN_VAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}

def _roman_to_int(s: str) -> int:
    total, prev = 0, 0
    for ch in reversed(s.upper()):
        val = _ROMAN_VAL.get(ch, 0)
        total += -val if val < prev else val
        prev = max(prev, val)
    return total

def _clean_toc_title(title: str) -> tuple[str, bool]:
    raw = re.sub(r"\s+", " ", title).strip()
    cleaned = re.sub(r"\s*[.·ㆍ…]{2,}\s*(?:\d+|[ivxlcdm]+)\s*$", "", raw, flags=re.I).strip()
    cleaned = re.sub(r"\s*(.)\1{3,}\s*(?:\d+|[ivxlcdm]+)\s*$", "", cleaned, flags=re.I).strip()
    cleaned = cleaned.strip(" .·ㆍ…")
    return cleaned, cleaned != raw

def parse_roman_toc(txt: str, head_chars: int = 18000):
    lines = txt[:head_chars].split("\n")
    entries, seen = [], set()
    for ln in lines:
        s = re.sub(r"\s+", " ", ln).strip()
        m = re.match(r"^([IVX]+)\.\s+(.+)$", s)
        if not m:
            continue
        roman = m.group(1).upper()
        title, had_leader = _clean_toc_title(m.group(2))
        if not had_leader or not title or roman in seen:
            continue
        entries.append((roman, title))
        seen.add(roman)
    if len(entries) < 3:
        return []
    nums = [_roman_to_int(r) for r, _ in entries]
    if nums[0] != 1 or nums != list(range(1, len(nums) + 1)):
        return []
    return entries

def _candidates(tl):
    order = (tl[1:] + tl[:1]) if len(tl) > 1 else tl
    return [r for r in (_mk_re(t) for t in order) if r]

def _toc_end(txt, toc):
    end = 0
    for _, tl in toc:
        r = _mk_re(tl[0])
        if r:
            m = r.search(txt)
            if m: end = max(end, m.end())
    return end + 50

def _notes_start(body, after):
    win = 4000
    for p in range(after, max(after, len(body) - win), 1500):
        chunk = body[p:p+win]
        if len(re.findall(r"(?m)^\s*\d+\.\s+[A-Z]", chunk)) >= 8:
            m = re.search(r"(?m)^\s*\d+\.\s+[A-Z]", chunk)
            return p + (m.start() if m else 0)
    return len(body)

def _find_roman_heading(txt: str, roman: str, title: str, start: int):
    words = [re.escape(w) for w in re.findall(r"\S+", title)]
    if not words:
        return None
    title_pat = r"\s+".join(words)
    pat = re.compile(rf"(?m)^\s*{re.escape(roman)}\.\s+{title_pat}\s*$", re.I)
    m = pat.search(txt, start)
    if m:
        return m.start()

    # OCR often changes spacing in Korean headings; fall back to same roman marker
    # and a title prefix on a non-TOC line.
    prefix = re.escape(title[: min(len(title), 12)])
    pat = re.compile(rf"(?m)^\s*{re.escape(roman)}\.\s+.*{prefix}.*$", re.I)
    for m in pat.finditer(txt, start):
        line = m.group(0)
        if not re.search(r"(?:[.·ㆍ…]{2,}|(.)\1{3,})\s*(?:\d+|[ivxlcdm]+)\s*$", line, re.I):
            return m.start()
    return None

def roman_toc_split(txt: str):
    toc = parse_roman_toc(txt)
    if len(toc) < 3:
        return None
    cur = _toc_end(txt, [(i + 1, [title]) for i, (_, title) in enumerate(toc)])
    positions, titles = [], []
    for roman, title in toc:
        pos = _find_roman_heading(txt, roman, title, cur)
        if pos is None:
            return None
        positions.append(pos)
        titles.append(f"{roman}. {title}")
        cur = pos + 200
    if positions != sorted(positions):
        return None
    end = _notes_start(txt, positions[-1] + 3000)
    bounds = positions + [end]
    return [(titles[k], txt[bounds[k]:bounds[k+1]].strip()) for k in range(len(positions))]

def toc_split(txt: str):
    roman_chs = roman_toc_split(txt)
    if roman_chs:
        return roman_chs

    toc = parse_toc(txt)
    if len(toc) < 3:
        return None
    cur = _toc_end(txt, toc)
    positions, titles = [], []
    for num, tl in toc:
        cands = _candidates(tl)
        if not cands:
            return None
        hits = [m.start() for m in (r.search(txt, cur) for r in cands) if m]
        if not hits:
            return None
        pos = min(hits); positions.append(pos)
        main = tl[0].strip()
        if main.rstrip().endswith((":", "：")) and len(tl) > 1:
            text = main.rstrip("：: ") + ": " + tl[1].strip()
        else:
            text = main
        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        text = re.sub(r"\s+", " ", text).strip(" :：")
        titles.append(f"{num}. {text}")
        cur = pos + 200
    if positions != sorted(positions):
        return None
    end = _notes_start(txt, positions[-1] + 3000)
    bounds = positions + [end]
    return [(titles[k], txt[bounds[k]:bounds[k+1]].strip()) for k in range(len(positions))]


def _clean_heading_title(title: str) -> str:
    title = re.sub(r"\s+", " ", title).strip()
    # 마크다운 강조는 제목의 일부가 아니다 — 웹에서 받은 MD는 절 제목을 "#"가
    # 아니라 "**볼드**"로만 표시하는 일이 흔하고, 그대로 두면 장 파일 이름에
    # 별표가 박힌다 (2026-09-25 바티칸 Antiqua et Nova).
    title = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", title).strip()
    title = re.sub(r"\s*[.·ㆍ…]{2,}\s*\d+\s*$", "", title).strip()
    title = re.sub(r"\s*[_\-–—|/]\s*\d+\s*$", "", title).strip()
    title = re.sub(r"\s+\d{1,4}\s*$", "", title).strip()
    return title.strip(" .:：;·ㆍ…-_|")


def _title_case_if_english(title: str) -> str:
    if re.search(r"[가-힣]", title):
        return title
    if title.isupper():
        return title.title()
    return title


def _heading_candidates(txt: str):
    """Return sequential major heading candidates from Korean/English books and papers."""
    candidates = []
    generic_numbered_allowed = len(txt) < 180_000
    # (offset, 원본줄) 선구축 — 단독 번호줄+제목줄 결합 감지에 look-ahead 필요 (2026-07-07)
    _lines: list[tuple[int, str]] = []
    line_start = 0
    for raw in txt.splitlines(True):
        _lines.append((line_start, raw.rstrip("\r\n")))
        line_start += len(raw)
    for _li, (pos, line) in enumerate(_lines):
        s = re.sub(r"\s+", " ", line).strip()
        if not s or len(s) > 140:
            continue
        if re.search(r"(?:[.·ㆍ…]{3,}|(.)\1{4,})\s*\d+\s*$", s):
            continue
        num, title = None, ""
        m = re.match(r"^(?:제\s*)?(\d{1,2})\s*장\s*[\.:：)>〉\-–—]?\s*(.*)$", s)
        if m:
            cand_title = m.group(2)
            # 각주·본문 문장 오탐 가드 — "1장 1절 이하 참조." 같은 인용 각주나
            # "4장의 주요 부분은…" 같은 본문 문장은 장 헤딩이 아니다 (2026-07-08)
            if re.search(r"[.!?。]\s*$", cand_title) or re.match(r"^[의을를이가은는과와도에]\s", cand_title):
                pass
            else:
                num, title = int(m.group(1)), cand_title
        if num is None:
            m = re.match(r"^chapter\s+(\d{1,2})\s*[\.:：\-–—]?\s*(.*)$", s, re.I)
            if m:
                num, title = int(m.group(1)), m.group(2)
        if num is None:
            # 로마 숫자로 장을 매긴 글 — "I. Introduction", "Ⅲ. 지성" (2026-09-25).
            # 여기까지 로마 숫자를 아는 규칙은 roman_toc_split 하나뿐이었는데 그쪽은
            # 점선·쪽번호가 붙은 «차례 줄»만 인정한다. 차례 없이 본문에만 절 제목이
            # 선 글(바티칸 Antiqua et Nova)은 규칙 단계를 통째로 지나쳐 LLM 폴백으로
            # 떨어졌고, 거기서 긴 제목 둘이 잘려 III·IV장이 앞 장에 묻혔다.
            # 대문자만 인정한다 — 소문자 "i.·v.·x."는 "i.e."·"v."(versus)·목록 항목과
            # 구분되지 않는다. 남는 오탐은 numbered_heading_split의 연속 번호
            # (I→II→III)·최소 간격 검증이 걸러낸다.
            m = re.match(r"^([IVX]{1,6}|[Ⅰ-Ⅹ])\s*[.．)]\s+(.{2,90})$", s)
            if m:
                rn = _roman_to_int(m.group(1).translate(_FW_ROMAN))
                cand_title = _clean_heading_title(m.group(2))
                # "I. 그때 나는 …" 같은 본문 문장 가드 (마침표로 끝나는 줄)
                if 1 <= rn <= MAX_CHAPTERS and cand_title and not re.search(r"[.!?。]$", m.group(2).strip()):
                    num, title = rn, cand_title
        if num is None:
            m = re.match(r"^(\d{1,2})\s+([A-Z][A-Z0-9 ,:;()/'&\\-]{3,})$", s)
            if m:
                num, title = int(m.group(1)), m.group(2)
        if num is None:
            m = re.match(r"^(\d{1,2})[.)]\s+(.{2,90})$", s)
            if m:
                cand_title = m.group(2).strip()
                bad_inline = re.search(r"[.!?。]$|[;\"“”]|https?://|\b(?:19|20)\d{2}\b|\d+[)]", cand_title)
                ko_title = bool(re.search(r"[가-힣]", cand_title))
                ko_section = bool(re.search(r"서론|결론|개요|연구|방법|결과|논의|고찰|배경|목적|정책|윤리|분석|차원|사례|제언|나가는 말", cand_title))
                en_section = bool(re.match(r"[A-Z][A-Za-z0-9 /,:&'\\-]{2,90}$", cand_title))
                if generic_numbered_allowed and not bad_inline and not re.match(r"^\d", cand_title) and ((ko_title and ko_section) or (not ko_title and en_section)):
                    num, title = int(m.group(1)), cand_title
        if num is None:
            # "1 Introduction" 스타일 — 점 없는 영문 번호 헤딩 (저널 논문, 2026-07-03)
            # 오탐은 numbered_heading_split의 연속 번호(1→2→3)·간격 검증이 걸러낸다.
            m = re.match(r"^(\d{1,2})\s+([A-Z].{2,90})$", s)
            if m:
                cand_title = m.group(2).strip()
                bad_inline = re.search(r"[.!?。]$|[;\"“”]|https?://|\b(?:19|20)\d{2}\b|\d+[)]", cand_title)
                en_only = bool(re.match(r"[A-Z][A-Za-z0-9 /,:&'\\-]{2,90}$", cand_title))
                if generic_numbered_allowed and not bad_inline and en_only and len(cand_title.split()) <= 12:
                    num, title = int(m.group(1)), cand_title
        if num is None and generic_numbered_allowed:
            # 단독 번호 줄 + 다음 짧은 제목 줄 — 한국어 신서 스타일 (2026-07-07)
            #   "01\n\n왜 인공지능윤리인가" 처럼 번호와 제목이 다른 줄인 경우.
            # 두 자리 표기("01".."30")만 인정 — 한 자리 "1"은 각주 마커·쪽번호와
            # 구분 불가(s43681 소속 각주 오탐). 쪽번호("36" 등) 오탐은
            # 연속 번호(01→02→03)+간격 검증이 걸러낸다.
            m = re.match(r"^(\d{2})$", s)
            if m and int(m.group(1)) <= MAX_CHAPTERS:
                for _pos2, _line2 in _lines[_li + 1:_li + 4]:
                    t2 = re.sub(r"\s+", " ", _line2).strip()
                    if not t2:
                        continue
                    if (4 <= len(t2) <= 60 and re.match(r"^[가-힣A-Za-z]", t2)
                            and not re.search(r"[.!?。]\s*$|\d\s*$", t2)):
                        num, title = int(m.group(1)), t2
                    break
        if num is None or not (1 <= num <= MAX_CHAPTERS):
            continue
        title = _clean_heading_title(title)
        if not title:
            title = f"{num}장" if re.search(r"장", s) else f"Chapter {num}"
        if title.lower() in _NOTE_SECTION or len(title) > 90:
            continue
        # 끝 쪽번호가 붙은 줄 = 러닝헤더·목차 항목일 가능성 (스캔책은 매 쪽
        # "1장 제목 21" 머리글이 찍힘). 시퀀스 중단 판정에서 제외한다 (2026-07-08)
        pageno = bool(re.search(r"\s\d{1,4}\s*$", s))
        candidates.append({"num": num, "title": title, "pos": pos, "line": s, "pageno": pageno})
    return candidates


# 부(部)·편·권 구분 줄 — "〈제 2부〉"처럼 그 줄에 다른 내용이 없는 것만 인정한다.
# 러닝헤더("제2부 : 종교 평화 없이… 147")는 제목·쪽번호가 붙어 있어 걸리지 않는다.
_PART_DIVIDER_RE = re.compile(r"[〈<\[(【]?제?\d{1,2}[부편권장?]?[〉>\])】]?$")


def _part_divider_positions(txt: str) -> list[int]:
    """부가 바뀌는 지점의 문자 위치. 여기서는 장 번호가 1로 되돌아가도 된다."""
    out: list[int] = []
    pos = 0
    for raw in txt.splitlines(True):
        s = re.sub(r"\s+", "", raw)
        if re.fullmatch(r"[〈<\[(【]?제?\d{1,2}[부편권][〉>\])】]?", s) or \
           re.fullmatch(r"(?i)part[ivx\d]+", s):
            out.append(pos)
        pos += len(raw)
    return out


def numbered_heading_split(txt: str):
    """Fallback: split sequential Korean/English numbered headings, with or without TOC."""
    candidates = _heading_candidates(txt)
    if len(candidates) < 3:
        return None
    min_gap = 800 if len(txt) < 120_000 else 1600
    # 부마다 장 번호가 1부터 다시 시작하는 책이 있다(한스 큉 『세계 윤리 구상』:
    # 1부 1~6장 · 2부 1~5장 · 3부 1~5장). 연속 번호만 따라가면 1부 끝에서 멈춰
    # 나머지가 통째로 마지막 장에 딸려 들어간다 — 부 구분 줄이 사이에 있으면
    # 번호가 1로 돌아가도 같은 흐름으로 본다 (2026-08-19).
    part_pos = _part_divider_positions(txt)

    def _part_between(a: int, b: int) -> bool:
        return any(a < p < b for p in part_pos)

    best = None
    for start_idx, start in enumerate(candidates):
        if start["num"] != 1:
            continue
        seq = [start]
        prev = start
        expected = 2
        for cand in candidates[start_idx + 1:]:
            if cand["pos"] <= prev["pos"] + min_gap:
                continue
            if cand["num"] == expected:
                seq.append(cand)
                prev = cand
                expected += 1
            elif cand["num"] == 1 and _part_between(prev["pos"], cand["pos"]):
                seq.append(cand)          # 부가 바뀌며 장 번호 재시작
                prev = cand
                expected = 2
            elif cand["num"] == 1 and len(seq) < 3 and not cand.get("pageno"):
                # 진짜 "1장" 헤딩 재등장 = 잘못된 시작점. 단 쪽번호 달린 줄은
                # 1장 러닝헤더일 뿐이므로 시퀀스를 죽이지 않는다 (2026-07-08)
                break
        if len(seq) < 3:
            continue
        gaps = [seq[i + 1]["pos"] - seq[i]["pos"] for i in range(len(seq) - 1)]
        if min(gaps) < min_gap:
            continue
        coverage = min(len(txt), seq[-1]["pos"] + max(gaps[-1], min_gap)) - seq[0]["pos"]
        score = len(seq) * 10_000 + min(coverage // 1000, 500) - seq[0]["pos"] // 200_000
        if seq[0].get("pageno"):
            score -= 5_000   # 쪽번호 달린 시작 앵커 = 목차 항목·러닝헤더 의심 → 감점 (2026-07-08)
        if not best or score > best[0]:
            best = (score, seq)
    if not best:
        return None
    hits = best[1]
    positions = [h["pos"] for h in hits]
    tail = txt[positions[-1]:]
    end = len(txt)
    m_tail = re.search(r"(?m)^\s*(ACKNOWLEDGMENTS?|REFERENCES|BIBLIOGRAPHY|APPENDIX|참고문헌|미주|주석)\s*$", tail, re.I)
    if m_tail:
        end = positions[-1] + m_tail.start()
    else:
        end = _notes_start(txt, positions[-1] + 3000)
    bounds = positions + [end]
    chapters = []
    for idx, hit in enumerate(hits):
        body = txt[bounds[idx]:bounds[idx + 1]].strip()
        if len(body) < 300 and idx:
            if chapters:
                chapters[-1] = (chapters[-1][0], chapters[-1][1] + "\n\n" + body)
            continue
        title = _title_case_if_english(hit["title"])
        chapters.append((f"{hit['num']}. {title}", body))
    return chapters if len(chapters) >= 3 else None


# ── LLM 장 경계 판정 폴백 (2026-07-07) ─────────────────────
# 정규식 캐스케이드가 못 잡는 비정형 장 구조("첫 번째 이야기", OCR 오탈자,
# 임의 표기)를 LLM이 의미로 판정한다. 본문 전체가 아니라 짧은 줄 후보 목록만
# 보내고(비용 최소), 반환된 줄 위치로 로컬에서 분할한다(환각 무해화).

TOC_SPLIT_PROMPT = """아래는 책 본문에서 추출한 짧은 줄 후보 목록입니다 (형식: 번호 | 문서내위치% | 줄 내용).
이 중에서 **각 장(chapter)의 본문이 실제로 시작되는 최상위 장 제목 줄**만 골라내세요.

규칙:
- 목차(차례) 항목은 제외 — 보통 문서 앞쪽(위치 0~5%)에 몰려 있고 쪽수가 붙음
- 쪽번호·러닝헤더(여러 번 반복되는 책제목/장제목)·소제목·본문 조각·부록의 인용 조항 제외
- OCR 오탈자가 있어도 장 제목이면 포함 (예: '첫번때이야기' = 첫 번째 이야기)
- 같은 장 제목이 여러 위치에 보이면 본문이 시작되는 위치의 것을 선택
- 문서 처음부터 끝까지(위치 0~100%) 훑어 **모든 최상위 장을 빠짐없이** 포함 — 일부 장의
  헤딩이 OCR로 손상돼 목록에 없으면 그 장은 건너뛰되, 목록에 있는 장은 놓치지 말 것
- 최상위 장 구조가 명확하지 않으면 빈 배열을 반환

[출력] JSON only: {{"chapters": [{{"idx": <후보 번호>, "title": "<정돈된 장 제목>"}}]}} — 읽기 순서대로.

[후보 {n}줄]
{listing}"""

_LLM_SPLIT_KW = re.compile(r"\d|장|이야기|마당|부|편|강|chapter|part|lecture", re.I)
# 강한 장 신호 — 후보 초과 시 이 줄들은 절대 버리지 않는다 (2026-07-07)
_LLM_SPLIT_KW_STRONG = re.compile(
    r"이야기|마당|프롤로그|에필로그|서론|결론|들어가며|나가며|chapter|part\b|lecture"
    r"|(?:^|\s)제?\s*\d{1,2}\s*[장부편](?:\s|$|[.:：)\-])", re.I)


# LLM에게 넘길 «헤딩스러운 줄»의 길이 상한. 60자였는데 학술 문헌의 절 제목은
# 그보다 길다 — 바티칸 Antiqua et Nova의 III장(68자)·IV장(67자)이 길이 때문에
# 후보 목록에서 빠져, 모델이 고를 수조차 없는 채로 앞 장에 묻혔다. 같은 파일의
# _heading_candidates가 줄은 140자·제목은 90자까지 보는 것에 맞춘다 (2026-09-25).
_LLM_CAND_MAXLEN = 90


def llm_toc_split(txt: str):
    """정규식 전부 실패 시 LLM으로 장 시작 줄 판정. [(title, body)] 또는 None."""
    try:
        prov, _m = llm.wiki_provider_model()
        if not llm.has_key(prov):
            return None
    except Exception:
        return None
    total = len(txt)
    if total < 20_000:            # 짧은 문서는 단일장 흐름이 맞음
        return None
    cands: list[tuple[int, str]] = []
    pos = 0
    for raw in txt.splitlines(True):
        s = re.sub(r"\s+", " ", raw.rstrip("\r\n")).strip()
        if 2 <= len(s) <= _LLM_CAND_MAXLEN and not re.search(r"[.?!。…,]$", s):
            cands.append((pos, s))
        pos += len(raw)
    MAXC = 600
    if len(cands) > MAXC:         # 과다 시 헤딩스러운 줄만 (숫자·장/이야기 키워드)
        kw_only = [(p, s) for p, s in cands if _LLM_SPLIT_KW.search(s)]
        cands = kw_only if len(kw_only) >= 10 else cands
    if len(cands) > MAXC:
        # 앞에서부터 자르면 문서 뒷부분 장이 통째로 누락된다 (갓생살기 사례).
        # 강한 장 신호 줄은 전부 보존하고, 나머지로 문서 전체를 고르게 채운다.
        strong = [c for c in cands if _LLM_SPLIT_KW_STRONG.search(c[1])]
        weak = [c for c in cands if not _LLM_SPLIT_KW_STRONG.search(c[1])]
        if len(strong) > MAXC:
            step = len(strong) / MAXC
            strong = [strong[int(i * step)] for i in range(MAXC)]
        room = MAXC - len(strong)
        if room > 0 and weak:
            step = max(1, len(weak) // room)
            strong += weak[::step][:room]
        cands = sorted(set(strong), key=lambda x: x[0])
    if len(cands) < 3:
        return None
    listing = "\n".join(f"{i} | {int(p / total * 100):>2}% | {s}"
                        for i, (p, s) in enumerate(cands))
    try:
        data = _gen_json(TOC_SPLIT_PROMPT.format(n=len(cands), listing=listing), 4096)
    except Exception:
        return None
    rows = data.get("chapters") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not (3 <= len(rows) <= MAX_CHAPTERS):
        return None
    picks: list[tuple[int, str]] = []
    for r in rows:
        try:
            i = int(r.get("idx"))
        except Exception:
            return None
        if not (0 <= i < len(cands)):
            return None
        title = str(r.get("title") or cands[i][1]).strip()[:90]
        picks.append((cands[i][0], title))
    picks.sort(key=lambda x: x[0])
    dedup: list[tuple[int, str]] = []
    for p, t in picks:            # 최소 간격 1500자 — 목차 항목·중복 위치 제거
        if dedup and p - dedup[-1][0] < 1500:
            continue
        dedup.append((p, t))
    if len(dedup) < 3:
        return None
    positions = [p for p, _t in dedup]
    end = _notes_start(txt, positions[-1] + 3000)
    bounds = positions + [end]
    chapters: list[tuple[str, str]] = []
    for k, (_p, t) in enumerate(dedup):
        body = txt[bounds[k]:bounds[k + 1]].strip()
        if len(body) < 300 and chapters:
            chapters[-1] = (chapters[-1][0], chapters[-1][1] + "\n\n" + body)
            continue
        # 위치 순번을 새로 붙이지 않고 제목을 그대로 쓴다 — toc.py _split_at과 동일한
        # 이유(2026-08-12): 실제 장 번호는 제목에 맡기고, 없는 항목(머리말류)엔 번호를
        # 억지로 붙이지 않는다.
        label = t.strip() or f"장 {k + 1}"
        chapters.append((label, body))
    return chapters if len(chapters) >= 3 else None


# ── 첫 장 이전 본문 복구 ────────────────────────────────────────────────
# 정규식·LLM 분할 경로는 "첫 장 표시" 위치부터 잘라내므로 그 앞에 있던 본문이
# 통째로 버려진다. 실측(2026-08-17, 이종민 논문): 표제지·차례에 이어 한 줄로
# 붙어 있던 "I. 서 론"이 헤딩 후보로 잡히지 않아 서론 전체(약 2,000자)가 챕터·
# EPUB·위키 어디에도 실리지 않았다. 커버리지 자기진단(<60%)도 서론이 전체의
# 5%뿐이라 걸리지 않았다. services/toc.py의 _split_at은 이미 같은 이유로 앞부분을
# "머리말" 장으로 살리고 있다 — 나머지 분할 경로에도 같은 안전망을 둔다.
_LEAD_MIN = 300

# 전각 로마숫자(Ⅰ~Ⅹ) → 반각. OCR 텍스트에 섞여 나온다.
_FW_ROMAN = str.maketrans({
    "Ⅰ": "I", "Ⅱ": "II", "Ⅲ": "III", "Ⅳ": "IV", "Ⅴ": "V",
    "Ⅵ": "VI", "Ⅶ": "VII", "Ⅷ": "VIII", "Ⅸ": "IX", "Ⅹ": "X",
})

_LEAD_INTRO_RE = re.compile(
    r"(?:^|[\s\-–—─])(?:(?P<roman>[IVXⅠ-Ⅹ]{1,4})|(?P<num>\d{1,2}))\s*[.．)]\s*"
    r"(?P<title>서\s*론|서\s*설|서\s*언|들어가는\s*말|머\s*리\s*말|Introduction)\b",
    re.I,
)


def _lead_title(lead: str) -> str:
    """앞부분 덩어리의 장 제목. 서론 표시가 있으면 그 번호·제목을, 없으면 '머리말'."""
    best = None
    for m in _LEAD_INTRO_RE.finditer(lead):
        # 표시 뒤에 본문이 충분히 따라와야 실제 서론 — 차례 줄에 적힌 항목은 제외
        if len(lead) - m.end() >= 400:
            best = m
    if best is None:
        # 논문은 'Introduction' 표제 없이 초록 뒤로 곧장 본문이 오는 일이 흔하다.
        # 그 덩어리엔 제목·저자·초록·서론이 함께 들어 있어 '머리말'은 사실과
        # 어긋난다 (2026-08-25 Dorobantu 논문에서 연구자 지적).
        if re.search(r"^\s*Abstract\b|\bAbstract\s*[::]", lead[:3000], re.M):
            return "제목·초록·서론"
        return "머리말"
    title = re.sub(r"\s+", "", best.group("title"))
    if title.lower() == "introduction":
        title = "Introduction"
    roman = best.group("roman")
    num = roman.translate(_FW_ROMAN).upper() if roman else best.group("num")
    return f"{num}. {title}"


def _recover_lead(src: str, chapters):
    """첫 장 이전 본문이 충분히 길면 앞에 한 장으로 되살린다."""
    if not src or not chapters:
        return chapters
    first = (chapters[0][1] or "").strip()
    if not first:
        return chapters
    idx = src.find(first[:160])
    if idx <= 0:
        return chapters
    lead = src[:idx].strip()
    if len(lead) < _LEAD_MIN:
        return chapters
    return [(_lead_title(lead), lead), *chapters]


def chapter_split(md_text: str, txt_text: str = None, pdf_path=None):
    """(mode, [(title, body)]). mode=bookmark|visual|heading|toc|numbered|llm|single.

    Tier 0 (pdf_path 있을 때): 북마크 메타데이터 → 연결된 공급자의 PDF 시각
    판독(차례 페이지). 텍스트 층이 OCR로 열화돼도 동작 — 형식 추측이 불필요한
    가장 정확한 경로 (2026-07-07). 이후 기존 정규식 → 텍스트 LLM 폴백."""
    if pdf_path and txt_text:
        try:
            from services.toc import pdf_chapter_split
            r = pdf_chapter_split(txt_text, pdf_path)
            if r:
                return r
        except Exception as e:
            # 조용히 삼키면 왜 본문 추정으로 떨어졌는지 알 수 없다 (2026-08-17)
            try:
                from services.common import append_log
                append_log(f"WARN: PDF 장 지도 판독 중 오류 ({type(e).__name__}) {str(e)[:200]}")
            except Exception:
                pass
    if md_text:
        cleaned = _strip_noise(md_text)
        chs = heading_chapters(cleaned)
        if chs:
            return "heading", _recover_lead(cleaned, chs)
    for src in (txt_text, md_text):     # 목차 복원은 줄바꿈 보존된 TXT 우선
        if not src:
            continue
        cleaned = _strip_noise(src)
        chs = toc_split(cleaned)
        if chs and len(chs) >= 3:
            return "toc", _recover_lead(cleaned, chs)
        chs = numbered_heading_split(cleaned)
        if chs and len(chs) >= 3:
            return "numbered", _recover_lead(cleaned, chs)
    # 최후 폴백: LLM 장 경계 판정 (호출 1회로 제한)
    src = txt_text or md_text
    if src:
        cleaned = _strip_noise(src)
        chs = llm_toc_split(cleaned)
        if chs and len(chs) >= 3:
            return "llm", _recover_lead(cleaned, chs)
    return "single", None


# ── 챕터 노트 생성 ──
def _lang_rules() -> dict:
    """요약 프롬프트에 끼울 도착언어 조각 (2026-08-15).

    번역본이 도착언어로 나오는데 요약만 한국어로 나오면 산출물의 언어가 섞인다.
    설정의 도착언어(services.translate.target_language)를 요약·전체개요 프롬프트에도
    그대로 적용한다. 지시문 자체는 한국어로 두어도 된다 — 모델이 따르는 것은 '무슨
    언어로 쓰라'는 내용이지 지시문의 언어가 아니다."""
    from services.translate import target_language, language_name
    code = target_language()
    tgt = language_name(code) or "한국어"
    if code == "ko":
        rule = ("반드시 한국어로만. 중국어·영어 문장 금지(고유명사 원어 병기 허용). "
                "평서형(~한다/~이다), 높임말 금지.")
    else:
        rule = (f"반드시 {tgt}로만 쓴다(고유명사 원어 병기 허용). "
                f"{tgt}의 쉬운 문어체로 쓰고, 구어체·홍보체를 쓰지 않는다.")
    from services import note_i18n as NI
    return {"tgt": tgt, "lang_rule": rule,
            "h_overview": NI.heading("overview", code), "h_main": NI.heading("main", code),
            "h_quotes": NI.heading("quotes", code), "h_keywords": NI.heading("keywords", code),
            "c_topic": NI.column("topic", code), "c_quote": NI.column("quote_raw", code)}


def _glossary():
    """용어집을 읽는다. 없으면 빈 dict — 파이프라인은 그대로 돈다."""
    try:
        return gloss.load_any(cfg.CONFIG_DIR, cfg.WIKI_DIR)
    except Exception:
        return {}


CHAPTER_PROMPT = """당신은 신학·인문학 학술 사서입니다. 아래는 책 『{book}』의 한 장 「{chapter}」의 전문입니다.
이 장을 충실하고 깊이 있게 대표하는 옵시디언 노트를 작성하세요.

[작성 원칙]
- {lang_rule}
- ⭐⭐ 반드시 아래 [장 전문]에 실제로 쓰인 내용만 근거로 요약한다. 이 장에서 확인되지 않는 내용은 절대로, 어떤 이유로도 지어내지 않는다 — 그럴듯해 보여도 원문에 없으면 쓰지 않는다.
- ⭐ 이것은 해설문이나 재창작이 아니라 **원문 근거형 요약**이다. 모든 문장에는 이 장 전문에서 확인되는 주장·이유·사례가 있어야 한다. 원문에 없는 배경지식, 정책 처방, 결과, 동기, 평가를 보태지 말 것.
- ⭐ 주제만 나열하지 말고 실제 주장·논거·결론을 구체적으로 담되, 원문의 범위를 넓히지 않는다. "~를 모색한다/다룬다/분석한다"로 끝내지 말 것.
- ⭐⭐ 장 전체를 끝까지 고르게 다룬다. 원문에 소제목(절)이 있으면 그 구조를 따라 소제목을 세우고, 소제목 개수와 분량을 각 절의 원문 분량에 비례해 배분한다 — 원문의 절반을 차지하는 절이 요약에서 한두 항목으로 뭉개지면 안 된다. 앞부분에 소제목을 다 쓰고 뒷부분을 한 항목에 몰아넣지 말 것. 원문에 소제목이 없어도 뒷부분의 실천 방법·절차·단계 나열(예: 다섯 가지 방법)은 앞부분의 논증과 같은 비중으로 항목을 나눈다.
- ⭐ 저자의 목소리와 논증의 결을 보존한다. 1인칭 경험·질문·유보·가능성("~일 수 있다", "어떻게 ~할 것인가")이 논지에 중요하면 평서문으로 단정하거나 일반론으로 바꾸지 말고, "글은 ~을 묻는다" 또는 "게이츠는 자신의 경험을 바탕으로 ~라고 본다"처럼 출처를 밝혀 유지한다.
- ⭐ 저자의 문체를 요약문에도 최대한 살린다. 원문의 어투(단정적/조심스러운/구어체적/격식체), 즐겨 쓰는 표현과 비유, 문장 리듬을 관찰해 요약 문장에 반영한다 — 모든 책을 똑같은 건조한 논문투로 획일화하지 말 것. 단, 원문이 난해하면 아래의 «고등학생이 이해할 수 있게»가 먼저다.
- ⭐⭐ "이 장은 ~라고 말한다/제시한다/다룬다", "이 글은 ~" 처럼 장(글) 자체를 문장의 주어로 삼아 여는 메타 서술을 쓰지 않는다. 주장·개념을 곧장 문장의 주어로 삼아 직접 서술한다 — 예: "이 장은 습관 형성을 다룬다" 대신 "습관은 작은 반복에서 시작된다"처럼 쓴다. 원문 저자의 1인칭 유보·질문을 표시할 때만 예외로 저자 이름이나 "화자"를 주어로 쓴다(예: "게이츠는 ~라고 본다").
- ⭐ 원문이 명시하지 않은 인과관계나 세부 설명을 추론해 덧붙이지 않는다. 예: 원문에 없는 노동·존엄·자율성·정책 수단·특정 집단의 상황을 설명하지 말 것.
- 이 장의 핵심 개념 정의, 논증 흐름, 근거·사례를 원문에 있는 범위에서 구체적으로. 책의 다른 장이나 무관한 주제는 끌어들이지 말 것.
- ⭐ 구획 제목은 위 출력 형식에 적힌 그대로 쓴다. 임의로 바꾸거나 다른 말로 옮기지 말 것 — 프로그램이 이 제목으로 구획을 찾는다.
- ⭐ 전문 용어는 처음 나올 때 {tgt} 번역(원어) 순서로 병기 — 예: 대신함(substitution), 말함(le Dire). 이후에는 {tgt}만 쓴다.{gloss_hint}
- ⭐⭐ **고등학생이 혼자 읽고 이해할 수 있게 쓴다**(2026-12-15): 한 문장에 한 생각만 담고 긴 문장은 나눈다. 어려운 한자어·번역투 대신 일상어를 고른다. 꼭 필요한 전문 용어는 남기되 처음 나올 때 쉬운 말로 뜻을 풀어 준다. 앞뒤 문장이 왜 이어지는지 드러낸다.
- ⭐ 쉽게 쓴다고 주장·논거·유보를 빼거나 단순하게 바꾸지 않는다. 낱말 뜻풀이 말고는 원문에 없는 설명·예시를 보태지 않는다. 인용문은 고치지 않는다.
- ⭐ 앞선 사상가의 개념(예: 후설의 지향성, 하이데거의 존재 이해)은 먼저 그 개념이 무엇인지 한 문장으로 소개한 뒤에 그에 대한 비판·변형을 서술한다.
- OCR 노이즈·판권·목차 등 본문 외 요소 제외.
- 인용은 이 장 본문에 실제로 있는 깨끗한 문장 {n_cite}개를 정확히 그대로(지어내기 금지).
{diagram_rule}
[출력] 아래 JSON으로만:
{{
  "summary": "이 장의 핵심 주장·결론을 2~3문장으로, 원문의 화자·유보·질문 형식이 중요하면 보존하여 서술",
  "author": "책의 저자 이름(본문·서지에서 확인될 때만. 저자가 {tgt} 이름이 아닌 외국인이면 «{tgt} 표기(원어 철자)» 형식으로 — 예: 자크 엘륄(Jacques Ellul). 원어 철자는 본문·서지에 적힌 그대로(두 표기가 같으면 한 번만 쓴다). 확실치 않으면 빈 문자열)",
  "title_tr": "장 제목이 {tgt}가 아니면 제목만 {tgt}로 옮긴 것(번호·원어 병기·설명 없이, 본문의 용어와 같은 말로). 이미 {tgt}이면 빈 문자열",
  "body": "## {h_overview}\\n(이 장의 핵심 문제의식에서 출발해 어떤 주장을 거쳐 어떤 결론에 이르는지 {sent_ov}문장. 원문의 화자·질문·유보가 중요하면 보존하고, 원문 밖의 해석을 더하지 않는다.)\\n\\n## {h_main}\\n### (소제목 {n_sub}개 안팎)\\n(⭐ 분량 목표: '주요 내용' 전체를 원문(약 {src_chars}자)의 약 {pct}%인 약 {target_chars}자 분량으로 쓴다. 각 소제목은 대략 {per_sub}자 안팎으로, 원문에 실제 있는 개념 정의 → 논거·전제 → 근거·사례 → 결론 순서를 보존한다. 소제목은 원문의 절 구조와 각 절의 분량 비율을 따라 장 끝까지 고르게 배분한다(뒷부분 압축 금지). 원문에 없는 함의·평가·정책·배경 설명으로 분량을 채우지 말 것. 원문에 없는 내용을 쓸 바에는 더 짧게 쓸 것.)\\n\\n## {h_quotes}\\n| {c_topic} | {c_quote} |\\n|---|---|\\n\\n## {h_keywords}\\n(이 장에서 실제로 설명되거나 반복되는 핵심 개념 {n_kw}개만. 한 줄에 하나씩 '#키워드 — 원문 범위의 개념 해설 1문장' 형식. 원문에 없는 정의·효과를 더하지 말 것. 키워드는 공백 없는 {tgt}, 원어는 원문에 있을 때만 해설 쪽에 병기.)"{diagram_field}
}}

===장 전문===
{text}
===끝==="""

def _gen_json(prompt, max_out, provider=None, model=None):
    prov, current_model = llm.wiki_provider_model()
    if provider:
        prov = provider
        current_model = model or llm.PROVIDERS[prov]["models"][0]
    else:
        current_model = model or current_model
    return llm.complete_json(prov, current_model, "", prompt, max_tokens=max_out)


# 이보다 짧은 장은 요약할 내용이 없다고 본다. 실제로 본문이 «.» 한 글자인 장을
# 그대로 AI 에 넣어, «본문에 내용이 없다»고 설명하는 노트가 만들어진 적이 있다.
# (2026-08-31)
MIN_CHAPTER_CHARS = 200


def generate_chapter(book, chap_title, chap_text):
    if len((chap_text or "").strip()) < MIN_CHAPTER_CHARS:
        n = len((chap_text or "").strip())
        print(f"      ↳ 본문이 {n}자뿐 — 요약을 건너뛴다", flush=True)
        return {"summary": "", "author": "", "body": "",
                "skipped": f"본문이 {n}자뿐이라 요약하지 않았습니다."}
    prov, model = llm.wiki_provider_model()
    max_in = llm.MAX_INPUT_CHARS.get(prov, 500_000)
    eff = min(len(chap_text), max_in)                       # 모델이 실제로 보는 분량
    p = _length_params(eff)
    g = _glossary()
    from services import diagram
    draw = diagram.enabled()
    data = _gen_json(CHAPTER_PROMPT.format(
        book=book, chapter=chap_title, text=chap_text[:max_in],
        n_sub=p["n_sub"], n_cite=p["n_cite"], src_chars=eff, pct=p["pct"],
        target_chars=p["target"], per_sub=p["per_sub"],
        sent_ov=p["sent_ov"], n_kw=p["n_kw"],
        diagram_rule=diagram.PROMPT_RULE if draw else "",
        diagram_field=diagram.PROMPT_FIELD if draw else "",
        gloss_hint=gloss.hint_for(chap_text[:max_in], g), **_lang_rules()), p["max_out"],
        provider=prov, model=model)
    if data.get("body") and g:
        data["body"], n_fix = gloss.apply_to_text(data["body"], g)
        if n_fix:
            print(f"      ↳ 용어 표기 {n_fix}곳을 보관함 정본에 맞춤", flush=True)
    if data.get("body"):
        data["body"], _, n_over = gw.rebuild_citations(data["body"], chap_text, [], chap_title, target=p["n_cite"])
        if n_over:
            print(f"      ↳ 인용 {n_over}개는 길이/총량 상한으로 제외", flush=True)
        if draw:
            data["body"] = diagram.insert(data["body"], diagram.to_mermaid(data.get("diagram")),
                                          diagram.terms_md(data.get("diagram")))
    return data

OVERVIEW_PROMPT = """다음은 책 『{book}』를 장별로 요약한 것입니다. 이를 바탕으로 책 전체 개요를 쓰세요.
{lang_rule} 핵심 주장과 결론 중심. 이것은 재해석이 아니라 장별 요약에 근거한 압축이다. 장 요약에 없는 배경지식·인과관계·평가·사례를 지어내지 말 것. 저자의 1인칭 경험, 질문, 유보, 조건부 결론이 책의 논지에 중요하면 단정적 일반론으로 바꾸지 말고 화자 또는 글의 관점을 밝혀 보존한다.
"이 책은 ~라고 말한다/제시한다"처럼 책 자체를 주어로 삼아 여는 메타 서술을 쓰지 말 것 — 주장을 곧장 문장의 주어로 삼아 직접 서술한다. 원문 저자의 1인칭 유보·질문을 표시할 때만 예외로 저자 이름을 주어로 쓴다.
전문 용어는 처음 나올 때 {tgt} 번역(원어) 병기. 고등학생이 혼자 읽고 이해할 수 있게 짧고 쉬운 문장으로 쓰고, 어려운 용어는 처음 나올 때 쉬운 말로 뜻을 풀어 준다. 쉽게 쓴다고 주장·유보를 빼거나 바꾸지 않는다.
서지 정보(저자·출판사·출판일)는 아래 [책 원문 일부]의 표제지·판권면에서 우선 확인하고, 없으면 장 요약에서 확인한다. 어느 쪽에서도 확실하지 않으면 빈 문자열로 둔다(지어내기 금지).
[출력] JSON only:
{{ "category":"신학자|교회|윤리|AI개념|사회학 중 하나",
   "title":"이 책·글의 원래 제목 — [책 원문 일부]의 표제지·첫머리에 적힌 그대로(파일 이름이 아니다. 저자·학술지·연도는 빼고 제목만). 외국어 제목이면 «원제({tgt} 번역)» 형식으로 원제를 앞에 — 예: Technique and the Opening Chapters of Genesis(기술과 창세기의 첫 장들). 확실치 않으면 빈 문자열",
   "author":"저자 이름. 저자가 {tgt} 이름이 아닌 외국인이면 «{tgt} 표기(원어 철자)» 형식으로 — 예: 자크 엘륄(Jacques Ellul). 원어 철자는 본문·서지에 적힌 그대로(두 표기가 같으면 한 번만 쓴다). 확실치 않으면 빈 문자열",
   "published_date":"출판일/발행일(원서가 아니라 이 판본 기준). YYYY-MM-DD 또는 YYYY. 확실치 않으면 빈 문자열",
   "publisher":"출판 지역(도시)과 출판사명을 '지역: 출판사' 형식으로 함께. 예: '고양: 도서출판 100', '서울: 그린비', 'New York: Oxford University Press'. 지역을 알 수 없으면 출판사명만 쓴다. 확실치 않으면 빈 문자열",
   "summary":"책 전체 2~3문장 요약. 화자·유보·조건이 중요하면 보존",
   "intro":"(책 전체의 핵심 주장과 논지를 {intro_sent}문장으로. 문제의식→전체 논증의 흐름→결론이 드러나게. 장별 요약에 없는 의의·해석을 더하지 말고, 원문의 화자·질문·유보가 중요하면 보존. 머리말 '## 책 개요' 없이 본문만)",
   "keywords":"장별 요약에서 실제로 확인되는 책 전체 핵심 개념 5~8개만. 한 줄에 하나씩 '#키워드 — 원문 범위의 개념 해설 1문장' 형식(줄바꿈 \\n 구분). 키워드는 공백 없는 {tgt}, 원어는 장별 요약에 있을 때만 해설 쪽에" }}
[책 원문 일부(표제지·판권면 가능)]
{head}
[장별 요약]
{secs}"""

def generate_overview(book, sections, head_text=""):
    intro_sent = _length_params(0)["intro_sent"]   # 책 개요 문장수도 pct에 연동
    secs = "\n".join(f"{s.get('head') or s['title']}: {s['summary']}" for s in sections)
    try:
        ov = _gen_json(OVERVIEW_PROMPT.format(
            book=book, secs=secs, intro_sent=intro_sent,
            head=(head_text or "(제공되지 않음)"), **_lang_rules()), 8192)
        g = _glossary()
        if g and ov.get("keywords"):
            # 개요의 키워드도 같은 정본을 쓰게 한다. apply_to_text 는 키워드 구획을
            # 찾으므로 머리글을 붙였다 떼어 낸다.
            fixed, _ = gloss.apply_to_text(gloss.KW_HEADING + "\n" + ov["keywords"], g)
            ov["keywords"] = fixed.split("\n", 1)[1]
    except Exception:
        ov = {"category": "기타", "summary": "", "intro": ""}
    # DOI/arXiv로 받은 논문이면 CrossRef/arXiv API 조회 결과(서지정보)가 LLM 추측보다
    # 정확하므로 우선한다 (services.papers._write_paper_meta_sidecar가 기록해 둔 값).
    ov.update({k: v for k, v in smeta.paper_meta_for_stem(book).items() if v})
    return ov


# ── 노트 빌더 ──
def _clean_title(t: str) -> str:
    """제목 앞 장번호(예 '2. ', '02) ') 제거 — 우리가 NN. 을 따로 붙이므로 중복 방지."""
    return re.sub(r"^\s*\d+[.)]\s*", "", t).strip(" :：")

def _demote(md: str) -> str:
    """인라인 A용: 장 본문의 ## → ###, ### → #### (허브 섹션과 레벨 충돌 방지)."""
    return re.sub(r"(?m)^(#{2,5})(\s)", r"#\1\2", md)

def _chap_filename(idx, title):
    safe = re.sub(r'[/\\:*?"<>|]', ' ', title).strip()
    safe = re.sub(r"\s{2,}", " ", safe)
    if len(safe) > 60:
        safe = safe[:60].rsplit(" ", 1)[0]      # 단어 경계서 자름
    safe = safe.strip(" .,-:") or "장"           # 끝 공백·구두점 제거(옵시디언 링크 깨짐 방지)
    return f"{idx:02d}_{safe}.md"

LINK_HEADER = "## 📑 챕터 심층 노트"

def _source_frontmatter(ov=None, source_meta=None) -> str:
    ov = ov or {}
    source_meta = source_meta or {}
    return smeta.frontmatter_lines({
        "published": gw.nfc(ov.get("published_date", "")),
        "publisher": gw.nfc(ov.get("publisher", "")),
        **source_meta,
    })

def chapter_note_md(book, stem, s, cat, ov=None, source_meta=None):
    today = datetime.date.today().isoformat()
    fm = ("---\n" f"title: {s['title']}\n" f"book: {book}\n" f"chapter: {s['idx']}\n"
          f"category: {cat}\n" f"summary: {s['summary']}\n"
          + _source_frontmatter(ov, source_meta)
          + f"model: {llm.wiki_provider_model()[1]}\n" f"generated: {today}\n" "---\n\n")
    src = gw.make_filename(stem)[:-3]
    return (fm + f"# {s['head']}\n\n" + s["body"].strip()
            + f"\n\n## 출처\n- 책 허브: [[{src}]]\n")

def build_links_block(stem, items):
    out = [LINK_HEADER, ""]
    for head, fname, summary in items:
        out.append(f"### {head}")
        if summary:
            out.append(summary)
        out.append(f"→ [[{stem}/{fname[:-3]}|전문 보기]]")
        out.append("")
    return "\n".join(out).rstrip() + "\n"

def append_or_replace_links(a_path, stem, block):
    text = a_path.read_text(encoding="utf-8")
    if LINK_HEADER in text:
        text = re.sub(re.escape(LINK_HEADER) + r".*?(?=\n## |\Z)", block.rstrip(), text, flags=re.DOTALL)
    else:
        text = text.rstrip() + "\n\n" + block
    a_path.write_text(text, encoding="utf-8")

def hub_a_note(book, stem, cat, ov, items, source_meta=None):
    today = datetime.date.today().isoformat()
    fm = ("---\n" f"title: {book}\n" f"category: {cat}\n"
          f"summary: {gw.nfc(ov.get('summary',''))}\n"
          + _source_frontmatter(ov, source_meta)
          + f"model: {llm.wiki_provider_model()[1]}\n" f"generated: {today}\n" "mode: chapter(A+B)\n" "---\n\n")
    intro = gw.nfc(ov.get("intro", "")).strip()
    return fm + f"# {book}\n\n## 책 개요\n{intro}\n\n" + build_links_block(stem, items)

def inline_a_note(book, cat, ov, sections, source_meta=None):
    """기본 A: 한 노트에 책 개요 + 각 장을 풍성한 ## 섹션으로 인라인."""
    today = datetime.date.today().isoformat()
    fm = ("---\n" f"title: {book}\n" f"category: {cat}\n"
          f"summary: {gw.nfc(ov.get('summary',''))}\n"
          + _source_frontmatter(ov, source_meta)
          + f"model: {llm.wiki_provider_model()[1]}\n" f"generated: {today}\n" "mode: chapter(A)\n" "---\n\n")
    parts = [fm + f"# {book}\n", "## 책 개요", gw.nfc(ov.get("intro", "")).strip(), ""]
    for s in sections:
        parts.append(f"## {s['head']}")
        parts.append(_demote(s["body"].strip()))
        parts.append("")
    return "\n".join(parts)


# ── 책 처리 ──
def wiki_note_exists(stem: str) -> bool:
    """WIKI_DIR에 이 책의 노트가 이미 있는지 확인 (파일명 기준)."""
    target_fn = gw.make_filename(gw.nfc(stem))
    return any(md.name == target_fn for md in gw.OUT_DIR.rglob("*.md"))

def find_all_pending(regen: bool = False):
    """PROCESSED_DIR의 모든 .txt 중 위키 미생성 목록. regen=True면 전체 반환."""
    all_txts = sorted(gw.SRC_DIR.glob("*.txt"), key=lambda p: p.stat().st_size)
    if regen:
        return all_txts
    return [f for f in all_txts if not wiki_note_exists(f.stem)]

def _single_pass(stem, txt=None):
    """장 구조 없는 책 → gemini_wiki 단일 노트."""
    txt = txt or find_txt(stem)
    if not txt:
        raise RuntimeError(f"단일 폴백 실패 — TXT 없음: {stem}")
    data = gw.generate(txt)
    out = gw.write_note(data, txt)
    return {"mode": "single", "a": str(out)}

def process_book(stem, mode="auto", txt_path=None):
    """mode: auto(장구조 있으면 A, 없으면 single) / A(인라인) / full(허브+B) / add(B+링크).

    txt_path: 부른 쪽이 이미 아는 원본 TXT 경로. UI의 «Wiki 생성»은 목록에서 고른
    파일을 그대로 넘기는데, 예전에는 이 경로를 버리고 이름으로 다시 찾다가 «소스 없음»
    으로 죽었다 — 건네받은 파일이 있으면 그것을 쓴다 (2026-08-30).
    """
    md = find_layout_md(stem)
    txt = Path(txt_path) if txt_path and Path(txt_path).exists() else find_txt(stem)
    md_text = md.read_text(encoding="utf-8", errors="ignore") if md else None
    txt_text = txt.read_text(encoding="utf-8", errors="ignore") if txt else None
    if not md_text and not txt_text:
        raise RuntimeError(f"소스 없음: {stem} (재처리 필요)")
    smode, chapters = chapter_split(md_text, txt_text)
    if mode == "auto":
        if smode == "single" or not chapters:
            return _single_pass(stem, txt)
        mode = "A"
    if smode == "single" or not chapters:
        print("   ⚠️ 진짜 장 구조 없음 → 단일 노트로", flush=True)
        return _single_pass(stem, txt)
    book = gw.nfc(stem)
    print(f"   📚 {book}: {len(chapters)}장 (분할={smode}, mode={mode})", flush=True)
    sections = []
    for i, (ct, cb) in enumerate(chapters, 1):
        title = _clean_title(gw.nfc(ct))
        print(f"      [{i}/{len(chapters)}] {title[:40]} ({len(cb):,}자)…", flush=True)
        d = generate_chapter(book, title, cb)
        if d.get("skipped"):
            # 빈 장을 목차·개요에 빈 항목으로 남기지 않는다. 남기면 «내용 없음»
            # 노트가 책 전체 개요까지 오염시킨다.
            print(f"      ↳ 건너뜀: {d['skipped']}", flush=True)
            continue
        sections.append({"idx": i, "hint": ct, "title": title, "title_tr": str(d.get("title_tr") or ""),
                         "summary": gw.nfc(d.get("summary", "")), "body": gw.nfc(d.get("body", ""))})
    if not sections:
        # 전부 건너뛴 경우 — 원문이 비어 있는 책이다. 개요를 부르면 «내용 없음»
        # 노트가 만들어지므로 여기서 멈춘다.
        print(f"   ⚠️ {book}: 요약할 본문이 없다 — 노트를 만들지 않는다", flush=True)
        return {"mode": mode, "chapters": 0, "cat": "", "error": "본문이 비어 있어 요약하지 않았습니다."}
    from services import diagram, diagram_image, numbering
    for s, head in zip(sections, numbering.headings([(s["idx"], s["title"]) for s in sections])):
        s["body"] = diagram.titled(s["body"], head)
        s["head"] = numbering.bilingual(head, s["title_tr"])        # 머리말류는 번호 없이, 1장이 01 (2026-12-15)
    ov = generate_overview(book, sections)
    cat = (ov.get("category") or "기타").split("|")[0].strip()
    source_meta = smeta.pdf_dates_for_txt(txt) if txt else {}
    out_cat = gw.OUT_DIR / cat
    out_cat.mkdir(parents=True, exist_ok=True)
    a_path = out_cat / gw.make_filename(book)
    if mode == "A":
        a_path.write_text(diagram_image.embed(inline_a_note(book, cat, ov, sections, source_meta),
                                              out_cat / book, book), encoding="utf-8")
        return {"mode": "A", "chapters": len(sections), "cat": cat, "a": str(a_path)}
    # full / add → 장별 B 노트
    bookdir = out_cat / book
    bookdir.mkdir(parents=True, exist_ok=True)
    items = []
    for s in sections:
        fn = _chap_filename(s["idx"], s["title"])
        (bookdir / fn).write_text(diagram_image.embed(chapter_note_md(book, book, s, cat, ov, source_meta),
                                                      bookdir, f"{book} {fn[:-3]}"), encoding="utf-8")
        items.append((s["head"], fn, s["summary"]))
    if mode == "add":
        if not a_path.exists():
            raise RuntimeError(f"A 노트 없음: {a_path} (먼저 A 생성)")
        append_or_replace_links(a_path, book, build_links_block(book, items))
        return {"mode": "add", "chapters": len(sections), "cat": cat, "a": str(a_path), "b": len(items)}
    a_path.write_text(hub_a_note(book, book, cat, ov, items, source_meta), encoding="utf-8")
    return {"mode": "full", "chapters": len(sections), "cat": cat, "a": str(a_path), "b": len(items)}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--stem",  help="책 파일명(확장자 제외)")
    g.add_argument("--file",  help="txt 파일 경로")
    g.add_argument("--all",   action="store_true", help="미생성 책 전체 일괄 처리")
    g.add_argument("--regen", action="store_true", help="이미 생성된 책도 전체 재처리")
    ap.add_argument("--mode", default="auto", choices=["auto", "A", "full", "add"])
    args = ap.parse_args()

    if args.all or args.regen:
        targets = find_all_pending(regen=args.regen)
        prov, model = llm.wiki_provider_model()
        print(f"🚀 챕터 위키 일괄 생성 [{prov}:{model}] — 대상 {len(targets)}권", flush=True)
        ok = fail = 0
        for i, t in enumerate(targets, 1):
            stem = gw.nfc(t.stem)
            print(f"[{i}/{len(targets)}] 📖 {stem} ({t.stat().st_size // 1024}KB)", flush=True)
            t0 = time.time()
            try:
                r = process_book(stem, args.mode)
                gw.mark_done(gw.nfc(t.name))
                print(f"   ✅ {r}  ({int(time.time()-t0)}초)", flush=True)
                ok += 1
            except Exception as e:
                print(f"   ❌ 실패: {type(e).__name__}: {str(e)[:300]}", flush=True)
                fail += 1
            time.sleep(1)
        print(f"=== 완료 {ok}권 / 실패 {fail}권 ===", flush=True)
        return

    stem = args.stem or gw.nfc(Path(args.file).stem)
    t0 = time.time()
    r = process_book(stem, args.mode, txt_path=args.file)
    print(f"   ✅ {r}  ({int(time.time()-t0)}초)", flush=True)

if __name__ == "__main__":
    main()
