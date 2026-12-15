"""«내용 흐름도» 도식을 그림으로 — 옵시디언·Word·한글이 똑같은 그림을 쓴다 (2026-12-15 연구자 요청).

예전에는 옵시디언만 Mermaid 로 그리고 Word·한글은 화살표 글 목록이었다.
여기서 도식을 PNG 로 그려 세 곳에 모두 넣는다. Mermaid·Node·브라우저 없이 Pillow 만 쓴다
(받는 사람 컴퓨터에 더 깔 것이 없도록).

그리는 것은 diagram.to_mermaid() 가 만든 모양뿐이다 — 상자(n1["글"]:::역할)와
화살표(-->, -.->, 글 붙은 화살표). 사람이 손으로 고쳐 다른 문법이 섞였거나 한글 글꼴을
못 찾으면 **그리지 않고 None** 을 돌려준다. 그러면 부르는 쪽은 예전처럼 글 목록을 넣는다.
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

from services.diagram import STYLES, _SECTION_FENCE, _unesc

_NODE = re.compile(r'^\s*(n\d+)\["(.*)"\]:::(\w+)\s*$')
_EDGE = re.compile(r'^\s*(n\d+) (-->|-\.->)(?:\|"(.*)"\|)? (n\d+)\s*$')
_IGNORE = re.compile(r"^\s*(%%.*|flowchart\s+\w+|classDef\s+.*)?\s*$")

MARK = "\u27e6diagram:%d\u27e7"                 # ⟦diagram:0⟧ — 그림이 들어갈 자리
MARK_RE = re.compile(r"^\u27e6diagram:(\d+)\u27e7$")

S = 2                                          # 두 배로 그려 인쇄해도 또렷하게
FONT_PX, LABEL_PX = 15 * S, 12 * S
WRAP_PX = 230 * S                              # 상자 글 한 줄 너비
PAD_X, PAD_Y = 16 * S, 11 * S
GAP_X, GAP_Y = 34 * S, 54 * S
MARGIN = 18 * S
LINE_RATIO = 1.38
RADIUS = 12 * S
LINE = (90, 99, 110)
PX_PER_MM = 96 / 25.4 * S                      # 화면 1px(96dpi) 기준
MAX_W_MM, MAX_H_MM = 150.0, 190.0              # A4 본문 폭(여백 30mm) 안에

_FONT_CANDIDATES = (
    # Windows
    r"C:\Windows\Fonts\malgun.ttf", r"C:\Windows\Fonts\NanumGothic.ttf", r"C:\Windows\Fonts\gulim.ttc",
    # macOS
    "/System/Library/Fonts/AppleSDGothicNeo.ttc", "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "/Library/Fonts/NanumGothic.ttf",
    # Linux
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
)


def find_font() -> str | None:
    """한글이 나오는 글꼴 파일. 없으면 None(그림을 그리지 않는다 — 네모 글자를 내느니)."""
    for p in _FONT_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def parse(code: str):
    """(상자 {id: (글, 역할)}, 화살표 [(a, b, 글, 약함)]). 모르는 줄이 있으면 None."""
    nodes, edges = {}, []
    for ln in (code or "").splitlines():
        if n := _NODE.match(ln):
            nodes[n.group(1)] = (_unesc(n.group(2)), n.group(3))
        elif e := _EDGE.match(ln):
            edges.append((e.group(1), e.group(4), _unesc(e.group(3) or ""), e.group(2) == "-.->"))
        elif not _IGNORE.match(ln):
            return None
    if len(nodes) < 2 or not edges or any(k not in nodes for a, b, *_ in edges for k in (a, b)):
        return None
    return nodes, edges


def _layers(nodes, edges):
    """(줄별 상자 [[id…]…], {id: 줄 번호}, 되돌아오는 화살표 번호). 위에서 아래로 흐른다.

    되돌아오는 화살표는 줄을 정할 때 뒤집어 본다. 들어오는 화살표가 없는 상자는 맨 위가
    아니라 **이어지는 상자 바로 위**에 둔다 — 화살표가 여러 줄을 가로지르지 않게 (2026-12-15)."""
    out = {k: [] for k in nodes}
    for i, (a, b, *_) in enumerate(edges):
        out[a].append((i, b))
    back, state, order = set(), {}, []

    def visit(k):
        state[k] = 1
        for i, nx in out[k]:
            if state.get(nx) == 1:
                back.add(i)
            elif nx not in state:
                visit(nx)
        state[k] = 2
        order.append(k)

    targets = {b for _, b, *_ in edges}
    for k in [k for k in nodes if k not in targets] + list(nodes):
        if k not in state:
            visit(k)
    down = [(b, a) if i in back else (a, b) for i, (a, b, *_) in enumerate(edges)]
    depth = {k: 0 for k in nodes}
    for k in reversed(order):
        for a, b in down:
            if a == k and a != b:
                depth[b] = max(depth[b], depth[a] + 1)
    for k in nodes:
        kids = [depth[b] for a, b in down if a == k and a != b]
        if kids and not any(b == k and a != b for a, b in down):
            depth[k] = min(kids) - 1
    low = min(depth.values())
    depth = {k: d - low for k, d in depth.items()}
    rows = [[] for _ in range(max(depth.values()) + 1)]
    for k in nodes:
        rows[depth[k]].append(k)
    return [r for r in rows if r], depth, back


def _crossings(ranks, links):
    total = 0
    for r, pairs in enumerate(links):
        up, dn = ({k: i for i, k in enumerate(ranks[r + j])} for j in (0, 1))
        p = [(up[a], dn[b]) for a, b in pairs]
        total += sum((x0 - x1) * (y0 - y1) < 0 for i, (x0, y0) in enumerate(p) for x1, y1 in p[i + 1:])
    return total


def _place(ranks, links, width, gap):
    """줄 안의 순서와 가로 자리. 화살표가 덜 엇갈리고, 이어진 것끼리 위아래로 가깝게."""
    above = {k: [] for r in ranks for k in r}
    below = {k: [] for r in ranks for k in r}
    for pairs in links:
        for a, b in pairs:
            below[a].append(b)
            above[b].append(a)
    import random
    best, score, rnd = [list(r) for r in ranks], _crossings(ranks, links), random.Random(1)
    for start in range(40):                    # 처음 순서를 바꿔 가며 엇갈림이 가장 적은 것을 고른다
        if not score:
            break
        cur = [list(r) for r in ranks]
        if start:
            for row in cur:
                rnd.shuffle(row)
        for turn in range(10):
            near, seq = (above, range(1, len(cur))) if turn % 2 == 0 else (below, range(len(cur) - 2, -1, -1))
            for r in seq:
                pos = {k: i for row in cur for i, k in enumerate(row)}
                cur[r].sort(key=lambda k: sum(pos[n] for n in near[k]) / len(near[k]) if near[k] else pos[k])
            now = _crossings(cur, links)
            if now < score:
                best, score = [list(r) for r in cur], now
    x = {}
    for row in best:
        at = 0.0
        for k in row:
            x[k] = at + width[k] / 2
            at += width[k] + gap
        for k in row:
            x[k] -= (at - gap) / 2
    for turn in range(40):
        for row in (best if turn % 2 == 0 else best[::-1]):
            want = []
            for k in row:
                ns = above[k] + below[k] if turn >= 30 else (above if turn % 2 == 0 else below)[k]
                want.append(sum(x[n] for n in ns) / len(ns) if ns else x[k])
            left, right = list(want), list(want)       # 왼쪽·오른쪽에서 밀어 본 자리의 가운데
            for i in range(1, len(row)):
                left[i] = max(left[i], left[i - 1] + (width[row[i - 1]] + width[row[i]]) / 2 + gap)
            for i in range(len(row) - 2, -1, -1):
                right[i] = min(right[i], right[i + 1] - (width[row[i + 1]] + width[row[i]]) / 2 - gap)
            for k, l, r in zip(row, left, right):
                x[k] = (l + r) / 2
    return best, x


def _wrap(text, font, width):
    """낱말 사이에서 줄을 바꾼다. 한 낱말이 너무 길 때만 글자에서 끊는다."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.getlength(trial) <= width:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = word
        while font.getlength(cur) > width:
            cut = next(i for i in range(len(cur), 0, -1) if font.getlength(cur[:i]) <= width)
            lines.append(cur[:cut])
            cur = cur[cut:]
    if cur:
        lines.append(cur)
    return lines or [""]


def _css(role):
    css = dict(p.split(":") for p in STYLES.get(role, STYLES["point"]).split(","))
    return css["fill"], css["stroke"], css["color"]


def _arrow(draw, points, weak):
    """꺾은선 화살표. 약한 관계는 점선 — 꺾인 자리에서도 무늬가 이어진다."""
    import math
    (x0, y0), (x1, y1) = points[-2], points[-1]
    length = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy, size = (x1 - x0) / length, (y1 - y0) / length, 9 * S
    body = points[:-1] + [(x1 - ux * size * 0.9, y1 - uy * size * 0.9)]
    on, off, t = 7 * S, 5 * S, 0.0
    for (ax, ay), (bx, by) in zip(body, body[1:]):
        seg, at = math.hypot(bx - ax, by - ay), 0.0
        while at < seg:
            phase = t % (on + off)
            step = min(seg - at, (on if phase < on else on + off) - phase) if weak else seg
            step = max(step, 0.01)
            if not weak or phase < on:
                draw.line([(ax + (bx - ax) * at / seg, ay + (by - ay) * at / seg),
                           (ax + (bx - ax) * (at + step) / seg, ay + (by - ay) * (at + step) / seg)],
                          fill=LINE, width=2 * S)
            at, t = at + step, t + step
        if not weak:                           # 꺾인 자리를 메운다
            draw.ellipse((bx - S * 0.8, by - S * 0.8, bx + S * 0.8, by + S * 0.8), fill=LINE)
    px, py = -uy, ux
    draw.polygon([(x1, y1), (x1 - ux * size + px * size * 0.45, y1 - uy * size + py * size * 0.45),
                  (x1 - ux * size - px * size * 0.45, y1 - uy * size - py * size * 0.45)], fill=LINE)


# 상자 글·화살표 글 한 줄의 너비 — 앞에서부터 써 보고, 그림이 본문 폭에 들어가면 멈춘다
_LEVELS = ((WRAP_PX, 150 * S), (150 * S, 84 * S), (118 * S, 66 * S), (92 * S, 62 * S))


def _lines(text, font, limit, most=3):
    """limit 너비로 줄을 바꾸되 세 줄을 넘기지 않는다. 낱말은 쪼개지 않고, 줄 길이를 고르게 맞춘다."""
    words = text.split()
    floor = min(WRAP_PX, max([font.getlength(w) for w in words] + [1]))
    width = max(limit, floor)
    while len(_wrap(text, font, width)) > most and width < WRAP_PX:
        width += 6 * S
    count = len(_wrap(text, font, width))
    while width - 4 * S >= floor and len(_wrap(text, font, width - 4 * S)) == count:
        width -= 4 * S
    return _wrap(text, font, width)


def layout(nodes, edges, font, small) -> dict:
    """상자·화살표·글의 자리. 본문 폭을 넘으면 글을 두세 줄로 나누어 좁힌다 (2026-12-15 연구자 요청)."""
    best, shown = None, 0.0
    for wrap, label_wrap in _LEVELS:
        got = _layout(nodes, edges, font, small, wrap, label_wrap)
        # 문서에 넣을 때 줄어드는 비율 — 1 이면 글씨가 제 크기로 보인다
        scale = min(1.0, MAX_W_MM * PX_PER_MM / got["width"], MAX_H_MM * PX_PER_MM / got["height"])
        if best is None or scale > shown * 1.03:
            best, shown = got, scale
        if shown >= 1:
            break
    return best


def _layout(nodes, edges, font, small, wrap, label_wrap) -> dict:
    """한 가지 줄 너비로 잡은 자리. 그리기와 나누어 두어 겹침을 시험할 수 있게 한다."""
    _rows, depth, back = _layers(nodes, edges)
    line_h = int(FONT_PX * LINE_RATIO)
    box = {}
    for k, (label, _role) in nodes.items():
        lines = _lines(label, font, wrap)
        w = int(max(font.getlength(x) for x in lines)) + PAD_X * 2
        busy = max(sum(k == e[side] for e in edges) for side in (0, 1))      # 화살촉이 붙지 않을 너비
        box[k] = (lines, max(w, 70 * S, 48 * S + 24 * S * (busy - 1)), line_h * len(lines) + PAD_Y * 2)
    # 상자 줄 사이에 «글 줄»을 하나씩 둔다. 화살표는 지나는 줄마다 제 자리(빈 칸)를 차지하고,
    # 화살표 글은 글 줄에서 제 너비만큼 차지한다 — 상자 뒤로 지나가거나 글이 겹치지 않게.
    ranks = [[] for _ in range(max(depth.values()) * 2 + 1)]
    size = {k: (box[k][1], box[k][2]) for k in nodes}
    for k in nodes:
        ranks[depth[k] * 2].append(k)
    links = [[] for _ in ranks[1:]]
    chains = []
    said = {i: _lines(e[2], small, label_wrap) for i, e in enumerate(edges) if e[2]}
    for i, (a, b, label, _weak) in enumerate(edges):
        if a == b:
            chains.append(None)
            continue
        hi, lo = (b, a) if i in back else (a, b)
        chain = [hi]
        for r in range(depth[hi] * 2 + 1, depth[lo] * 2):
            spot = (i, r)
            here = label and r == depth[hi] * 2 + 1
            size[spot] = (max(small.getlength(t) for t in said[i]) + 10 * S, LABEL_PX * (1.3 * len(said[i]) + 0.3)) if here else (8 * S, 0)
            ranks[r].append(spot)
            chain.append(spot)
        chain.append(lo)
        for r, pair in enumerate(zip(chain, chain[1:]), depth[hi] * 2):
            links[r].append(pair)
        chains.append(chain)
    ranks, cx = _place(ranks, links, {k: v[0] for k, v in size.items()}, GAP_X * 0.6)
    left = min(cx[k] - size[k][0] / 2 for r in ranks for k in r) - MARGIN
    cx = {k: v - left for k, v in cx.items()}
    width = int(max(cx[k] + size[k][0] / 2 for r in ranks for k in r) + MARGIN)

    # 한 상자에 닿는 화살표들은 변을 따라 자리를 나눈다
    ends = {}
    for side, pick, nxt in (("out", 0, 1), ("in", -1, -2)):
        for k in nodes:
            mine = sorted((i for i, c in enumerate(chains) if c and c[pick] == k),
                          key=lambda i: (cx[chains[i][nxt]], cx[chains[i][-1 - pick if pick else -1]]))
            span = min(size[k][0] - 44 * S, 30 * S * max(0, len(mine) - 1))
            for j, i in enumerate(mine):
                ends[side, i] = cx[k] + (span * (j / (len(mine) - 1) - 0.5) if len(mine) > 1 else 0)

    # 선은 세로로 내려오다 줄 사이에서만 옆으로 흐른다. 지나는 줄마다 설 자리를 닿는 상자의 자리와 세로로 맞추어
    # (비어 있을 때만) 꺾이는 횟수를 줄인다.
    def free(x, spot, rank):
        half = size[spot][0] / 2
        return all(abs(x - cx[k]) >= half + size[k][0] / 2 + 7 * S
                   and (x - cx[k]) * (cx[spot] - cx[k]) > 0            # 옆 것을 넘어가면 선이 엇갈린다
                   for k in ranks[rank] if k != spot)

    for _turn in range(3):
        for i, chain in enumerate(chains):
            if not chain:
                continue
            # 글이 붙은 칸은 따로, 나머지 칸들은 한 세로길에 맞춘다 — 그림 밖으로 조금 나가도 된다
            said_at = [k for k in chain[1:2] if edges[i][2] and k != chain[-1]]
            lane = [k for k in chain[1:-1] if k not in said_at]
            near = [ends["in", i], ends["out", i]]
            for group in (said_at, lane):
                if not group:
                    continue
                tries = list(near) if group is said_at or not said_at else [cx[said_at[0]], *near]      # 글 바로 아래로 곧게
                if group is lane and len(lane) > 1:
                    mid = (near[0] + near[1]) / 2
                    reach = int(60 * S / (6 * S))
                    tries += sorted((n * 6 * S for n in range(-reach, int(width / (6 * S)) + reach)), key=lambda v: abs(v - mid))
                for x in tries:
                    if all(free(x, k, k[1]) for k in group):
                        for k in group:
                            cx[k] = x
                        break
        for side, pick, nxt in (("out", 0, 1), ("in", -1, -2)):      # 조금 어긋난 것은 상자 쪽 자리를 옮겨 곧게
            for i, chain in enumerate(chains):
                if not chain:
                    continue
                x, k = cx[chain[nxt]], chain[pick]
                others = [v for (sd, o), v in ends.items() if sd == side and o != i and chains[o][pick] == k]
                was = ends[side, i]
                if abs(x - cx[k]) <= size[k][0] / 2 - 16 * S and all(
                        abs(x - v) >= 13 * S and (x - v) * (was - v) > 0 for v in others):
                    ends[side, i] = x

    shift = MARGIN - min(cx[k] - size[k][0] / 2 for r in ranks for k in r)      # 넓어진 만큼 그림을 키운다
    cx = {k: v + shift for k, v in cx.items()}
    ends = {k: v + shift for k, v in ends.items()}
    width = int(max(cx[k] + size[k][0] / 2 for r in ranks for k in r) + MARGIN)

    # 줄 사이마다 가로로 가는 선들의 높이를 정한다 — 겹치지 않고, 엇갈림이 가장 적게
    stops = [[ends["out", i]] + [cx[k] for k in c[1:-1]] + [ends["in", i]] if c else None for i, c in enumerate(chains)]
    for line in stops:                         # 1px 안팎의 어긋남은 없앤다
        for n in range(1, len(line or ())):
            if abs(line[n] - line[n - 1]) <= 1.5:
                line[n] = line[n - 1]
    tracks = []
    for r in range(len(ranks) - 1):
        runs = {}
        for i, chain in enumerate(chains):
            at = r - depth[chain[0]] * 2 if chain else -1
            if chain and 0 <= at < len(chain) - 1 and stops[i][at] != stops[i][at + 1]:
                runs[i] = (stops[i][at], stops[i][at + 1])
        tracks.append(_tracks(runs, 9 * S))

    band, y = [], MARGIN                       # 줄마다 (위, 아래)
    for r, row in enumerate(ranks):
        h = max([size[k][1] for k in row] + [0])
        band.append((y, y + h))
        if r < len(tracks):
            y += h + (40 * S + 11 * S * max(tracks[r].values()) if tracks[r] else 22 * S)
    height = int(band[-1][1] + MARGIN)
    rect = {}
    for k in nodes:
        (t, e), (w, h) = band[depth[k] * 2], size[k]
        rect[k] = (cx[k] - w / 2, (t + e - h) / 2, cx[k] + w / 2, (t + e + h) / 2)

    # 가로로 눕히지 않고 비스듬히 흘려 각을 연다. 옆 선과 엇갈리거나 붙게 되면 그 줄 사이만 덜 기울인다.
    slopes = []
    for r, level in enumerate(tracks):
        runs = {i: (stops[i][r - depth[chains[i][0]] * 2], stops[i][r - depth[chains[i][0]] * 2 + 1]) for i in level}
        slopes.append(_open_angle(runs, level))
    labels, paths = [], []
    for i, (_a, _b, label, weak) in enumerate(edges):
        chain = chains[i]
        if not chain:
            continue
        path, top = [(stops[i][0], rect[chain[0]][3])], depth[chain[0]] * 2
        for at, (x0, x1) in enumerate(zip(stops[i], stops[i][1:])):
            if i in tracks[top + at]:
                level, drop = band[top + at][1] + 18 * S + 11 * S * tracks[top + at][i], slopes[top + at][i]
                path += [(x0, level - drop / 2), (x1, level + drop / 2)]
        path.append((stops[i][-1], rect[chain[-1]][1]))
        paths.append((path[::-1] if i in back else path, weak))
        if label:
            t, e = band[top + 1]
            labels.append((cx[chain[1]], (t + e) / 2, said[i]))
    return {"width": width, "height": height, "rect": rect, "box": box, "paths": paths, "labels": labels}


def _tracks(runs: dict, gap: float) -> dict:
    """가로선 {i: (들어오는 x, 나가는 x)} → {i: 몇 번째 높이}. 같은 높이에서 겹치지 않게 한다."""
    import itertools
    ids = sorted(runs, key=lambda i: (min(runs[i]), i))

    def cost(i, j):                            # i 를 j 보다 위에 둘 때 엇갈리는 수
        (a0, a1), (b0, b1) = runs[i], runs[j]
        lo0, hi0, lo1, hi1 = min(a0, a1), max(a0, a1), min(b0, b1), max(b0, b1)
        near = 4 * (abs(b0 - a1) < gap)        # 위에서 온 j 와 아래로 가는 i 가 한 줄에 포개지는 경우
        return (lo0 - 1 < b0 < hi0 + 1) + (lo1 - 1 < a1 < hi1 + 1) + near

    def total(order):
        return sum(cost(a, b) for n, a in enumerate(order) for b in order[n + 1:])

    if len(ids) <= 6:
        order = min(itertools.permutations(ids), key=total) if ids else ()
    else:
        order = list(ids)
        for _ in range(len(order)):            # 이웃끼리 바꿔 가며 줄인다
            for n in range(len(order) - 1):
                if cost(order[n + 1], order[n]) < cost(order[n], order[n + 1]):
                    order[n], order[n + 1] = order[n + 1], order[n]
    level = {}
    for i in order:
        lo, hi = min(runs[i]) - gap, max(runs[i]) + gap
        level[i] = max([level[k] + 1 for k in level if min(runs[k]) < hi and lo < max(runs[k])] + [0])
    return level


def _open_angle(runs: dict, level: dict) -> dict:
    """{i: 비스듬히 내려가는 높이}. 눕힌 때보다 더 엇갈리거나 서로 붙지 않는 가장 큰 기울기."""
    def line(i, part):
        x0, x1 = runs[i]
        drop = min(24 * S, abs(x1 - x0) * 0.8) * part
        y = 11 * S * level[i]
        return (x0, -60 * S), (x0, y - drop / 2), (x1, y + drop / 2), (x1, 120 * S)

    def meet(part):
        ids, crossed, tight = list(runs), 0, False
        for n, i in enumerate(ids):
            for j in ids[n + 1:]:
                a, b = line(i, part), line(j, part)
                hit = sum(_cross(p, q, u, v) for p, q in zip(a, a[1:]) for u, v in zip(b, b[1:]))
                crossed += hit
                if not hit:                    # 엇갈리지 않는 두 선은 떨어져 있어야 한다
                    tight |= min([_apart(p, b) for p in a[1:3]] + [_apart(p, a) for p in b[1:3]]) < 6 * S
        return crossed, tight

    flat = meet(0)[0]
    for part in (1, 0.75, 0.5, 0.25):
        crossed, tight = meet(part)
        if crossed <= flat and not tight:
            return {i: line(i, part)[2][1] - line(i, part)[1][1] for i in runs}
    return {i: 0 for i in runs}


def _cross(p, q, u, v) -> bool:
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return side(p, q, u) * side(p, q, v) < 0 and side(u, v, p) * side(u, v, q) < 0


def _apart(p, line) -> float:
    """점에서 꺾은선까지의 거리."""
    import math
    best = math.inf
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        d = (x1 - x0) ** 2 + (y1 - y0) ** 2
        t = max(0, min(1, ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / d)) if d else 0
        best = min(best, math.hypot(p[0] - x0 - t * (x1 - x0), p[1] - y0 - t * (y1 - y0)))
    return best


def _rounded(points):
    """꺾이는 자리를 크게 둥글게."""
    import math
    out = [points[0]]
    for p, q, n in zip(points, points[1:], points[2:]):
        d0, d1 = math.dist(p, q), math.dist(q, n)
        cut = min(20 * S, d0 / 2, d1 / 2)
        a = (q[0] + (p[0] - q[0]) * cut / d0, q[1] + (p[1] - q[1]) * cut / d0)
        b = (q[0] + (n[0] - q[0]) * cut / d1, q[1] + (n[1] - q[1]) * cut / d1)
        for m in range(9):
            t = m / 8
            out.append(tuple((1 - t) ** 2 * a[c] + 2 * t * (1 - t) * q[c] + t * t * b[c] for c in (0, 1)))
    return out + [points[-1]]


def render_png(code: str, font_path: str | None = None) -> tuple[bytes, int, int] | None:
    """(PNG, 너비px, 높이px). 그릴 수 없으면 None."""
    parsed = parse(code)
    font_path = font_path or find_font()
    if not parsed or not font_path:
        return None
    try:
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype(font_path, FONT_PX)
        small = ImageFont.truetype(font_path, LABEL_PX)
    except Exception:
        return None
    nodes, edges = parsed
    line_h = int(FONT_PX * LINE_RATIO)
    g = layout(nodes, edges, font, small)
    width, height, rect, box = g["width"], g["height"], g["rect"], g["box"]
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    for path, weak in g["paths"]:
        _arrow(draw, _rounded(path), weak)
    for k, (x0, y0, x1, y1) in rect.items():
        fill, stroke, color = _css(nodes[k][1])
        draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=fill, outline=stroke, width=2 * S)
        lines = box[k][0]
        ty = y0 + ((y1 - y0) - line_h * len(lines)) / 2
        for ln in lines:
            draw.text(((x0 + x1) / 2, ty + line_h / 2), ln, font=font, fill=color, anchor="mm")
            ty += line_h
    for lx, cy, lines in g["labels"]:          # 화살표 글은 흰 바탕 위에
        w, h = max(small.getlength(t) for t in lines) + 8 * S, LABEL_PX * (1.3 * len(lines) + 0.2)
        draw.rectangle((lx - w / 2, cy - h / 2, lx + w / 2, cy + h / 2), fill="white")
        for n, t in enumerate(lines):
            draw.text((lx, cy + (n - (len(lines) - 1) / 2) * LABEL_PX * 1.3), t, font=small, fill=(70, 78, 88), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue(), width, height


def size_mm(width_px: int, height_px: int) -> tuple[float, float]:
    """문서에 넣을 크기. 본문 폭·한 쪽 높이를 넘으면 비율대로 줄인다."""
    w, h = width_px / PX_PER_MM, height_px / PX_PER_MM
    k = min(1.0, MAX_W_MM / w, MAX_H_MM / h)
    return round(w * k, 1), round(h * k, 1)


def extract(md: str, font_path: str | None = None) -> tuple[str, list[tuple[bytes, float, float]]]:
    """노트에서 그릴 수 있는 도식을 그림으로 바꾼다.

    (그림 자리에 표시 줄을 넣은 노트, [(PNG, 너비mm, 높이mm)]). 그리지 못한 도식은 그대로
    남는다 — 부르는 쪽의 flow_text() 가 글 목록으로 바꾼다."""
    images: list[tuple[bytes, float, float]] = []

    def swap(m):
        try:
            got = render_png(m.group(1), font_path)
        except Exception as e:             # 그림 하나 때문에 문서 전체를 잃지 않는다 — 글 목록으로
            from services.common import append_log
            append_log(f"WARN: 도식 그림 실패, 글 목록으로 넣음 ({type(e).__name__}) {str(e)[:120]}")
            got = None
        if not got:
            return m.group(0)
        png, w, h = got
        images.append((png, *size_mm(w, h)))
        return MARK % (len(images) - 1)

    return _SECTION_FENCE.sub(swap, md or ""), images


def embed(md: str, folder: Path, name: str, font_path: str | None = None) -> str:
    """옵시디언 노트의 도식을 Word·한글과 같은 그림 파일로 바꾼다 — `![[책 흐름도 01.png|600]]`.

    그림은 folder 에 저장한다. 옵시디언은 파일 이름으로 찾으므로 이름에 책 제목을 넣어 겹치지
    않게 한다. 그리지 못한 도식은 Mermaid 그대로 남아 옵시디언이 그린다."""
    import hashlib
    stem = " ".join(re.sub(r'[\\/:*?"<>|#^\[\]]', " ", name).split())
    if len(stem) > 70:
        stem = stem[:60].rstrip() + " " + hashlib.sha1(name.encode("utf-8")).hexdigest()[:8]
    count = 0

    def swap(m):
        nonlocal count
        try:
            got = render_png(m.group(1), font_path)
            if not got:
                return m.group(0)
            png, width, _h = got
            file = f"{stem} 흐름도 {count + 1:02d}.png"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / file).write_bytes(png)
        except Exception as e:
            from services.common import append_log
            append_log(f"WARN: 도식 그림 실패, Mermaid 로 둠 ({type(e).__name__}) {str(e)[:120]}")
            return m.group(0)
        count += 1
        return f"![[{file}|{min(700, width // S)}]]"

    return _SECTION_FENCE.sub(swap, md or "")
