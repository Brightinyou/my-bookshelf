"""«한눈에 보기» 도식을 그림으로 — Word·한글용 (2026-12-15 연구자 요청).

옵시디언은 Mermaid 를 직접 그리지만 Word·한글은 못 그려서 화살표 글 목록으로 나갔다.
여기서 같은 도식을 PNG 로 그려 문서에 넣는다. Mermaid·Node·브라우저 없이 Pillow 만 쓴다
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
    best, score = [list(r) for r in ranks], _crossings(ranks, links)
    cur = [list(r) for r in ranks]
    for turn in range(16):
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


def layout(nodes, edges, font, small) -> dict:
    """상자·화살표·글의 자리. 그리기와 나누어 두어 겹침을 시험할 수 있게 한다."""
    _rows, depth, back = _layers(nodes, edges)
    line_h = int(FONT_PX * LINE_RATIO)
    box = {}
    for k, (label, _role) in nodes.items():
        lines = _wrap(label, font, WRAP_PX)
        w = int(max(font.getlength(x) for x in lines)) + PAD_X * 2
        box[k] = (lines, max(w, 70 * S), line_h * len(lines) + PAD_Y * 2)
    # 상자 줄 사이에 «글 줄»을 하나씩 둔다. 화살표는 지나는 줄마다 제 자리(빈 칸)를 차지하고,
    # 화살표 글은 글 줄에서 제 너비만큼 차지한다 — 상자 뒤로 지나가거나 글이 겹치지 않게.
    ranks = [[] for _ in range(max(depth.values()) * 2 + 1)]
    size = {k: (box[k][1], box[k][2]) for k in nodes}
    for k in nodes:
        ranks[depth[k] * 2].append(k)
    links = [[] for _ in ranks[1:]]
    chains = []
    for i, (a, b, label, _weak) in enumerate(edges):
        if a == b:
            chains.append(None)
            continue
        hi, lo = (b, a) if i in back else (a, b)
        chain = [hi]
        for r in range(depth[hi] * 2 + 1, depth[lo] * 2):
            spot = (i, r)
            here = label and r == depth[hi] * 2 + 1
            size[spot] = (small.getlength(label) + 10 * S, LABEL_PX * 1.6) if here else (8 * S, 0)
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
    band, y = [], MARGIN                       # 줄마다 (위, 아래)
    for r in ranks:
        h = max([size[k][1] for k in r] + [0])
        band.append((y, y + h))
        y += h + GAP_Y * 0.42
    height = int(band[-1][1] + MARGIN)
    rect = {}
    for k in nodes:
        (t, e), (w, h) = band[depth[k] * 2], size[k]
        rect[k] = (cx[k] - w / 2, (t + e - h) / 2, cx[k] + w / 2, (t + e + h) / 2)

    # 한 상자에 닿는 화살표들은 변을 따라 자리를 나눈다
    ends = {}
    for side, pick, nxt in (("out", 0, 1), ("in", -1, -2)):
        for k in nodes:
            mine = sorted((i for i, c in enumerate(chains) if c and c[pick] == k), key=lambda i: cx[chains[i][nxt]])
            span = min(size[k][0] * 0.6, 26 * S * max(0, len(mine) - 1))
            for j, i in enumerate(mine):
                ends[side, i] = cx[k] + (span * (j / (len(mine) - 1) - 0.5) if len(mine) > 1 else 0)

    labels, paths = [], []
    for i, (a, b, label, weak) in enumerate(edges):
        chain = chains[i]
        if not chain:
            continue
        # 키가 다른 상자가 나란히 있을 수 있어, 상자 줄을 벗어날 때까지는 곧게 간다
        path = [(ends["out", i], rect[chain[0]][3]), (ends["out", i], band[depth[chain[0]] * 2][1])]
        for k in chain[1:-1]:
            path += [(cx[k], band[k[1]][0]), (cx[k], band[k[1]][1])]
        path += [(ends["in", i], band[depth[chain[-1]] * 2][0]), (ends["in", i], rect[chain[-1]][1])]
        path = [p for j, p in enumerate(path) if j == 0 or p != path[j - 1]]
        paths.append((path[::-1] if i in back else path, weak))
        if label:
            t, e = band[chain[1][1]]
            labels.append((cx[chain[1]], (t + e) / 2, label))
    return {"width": width, "height": height, "rect": rect, "box": box, "paths": paths, "labels": labels}


def _rounded(points):
    """꺾인 자리를 둥글게."""
    import math
    out = [points[0]]
    for p, q, n in zip(points, points[1:], points[2:]):
        d0, d1 = math.dist(p, q), math.dist(q, n)
        cut = min(12 * S, d0 / 2, d1 / 2)
        if cut < 1:
            out.append(q)
            continue
        a = (q[0] + (p[0] - q[0]) * cut / d0, q[1] + (p[1] - q[1]) * cut / d0)
        b = (q[0] + (n[0] - q[0]) * cut / d1, q[1] + (n[1] - q[1]) * cut / d1)
        for t in (0, 0.25, 0.5, 0.75, 1):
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
    for lx, cy, label in g["labels"]:               # 화살표 글은 흰 바탕 위에
        w, h = small.getlength(label) + 8 * S, LABEL_PX * 1.5
        draw.rectangle((lx - w / 2, cy - h / 2, lx + w / 2, cy + h / 2), fill="white")
        draw.text((lx, cy), label, font=small, fill=(70, 78, 88), anchor="mm")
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
