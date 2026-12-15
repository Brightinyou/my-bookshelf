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
    """위에서 아래로 — 들어오는 화살표가 없는 상자가 맨 위. 되돌아오는 화살표는 층을 정할 때 뺀다."""
    out = {k: [] for k in nodes}
    for a, b, *_ in edges:
        out[a].append(b)
    depth, state = {}, {}

    def visit(k, d):
        if state.get(k) == 1:                  # 돌고 있는 길 — 되돌아오는 화살표
            return
        if depth.get(k, -1) >= d and state.get(k) == 2:
            return
        depth[k] = max(depth.get(k, 0), d)
        state[k] = 1
        for nx in out[k]:
            visit(nx, depth[k] + 1)
        state[k] = 2

    targets = {b for _, b, *_ in edges}
    for k in [k for k in nodes if k not in targets] or list(nodes)[:1]:
        visit(k, 0)
    for k in nodes:                            # 닿지 않은 것(고리만 있는 경우)
        if k not in depth:
            visit(k, 0)
    rows = [[] for _ in range(max(depth.values()) + 1)]
    for k in nodes:
        rows[depth[k]].append(k)
    # 줄 안의 순서: 위 줄에서 이어진 자리의 평균 — 화살표가 덜 엇갈린다
    inc = {k: [] for k in nodes}
    for a, b, *_ in edges:
        inc[b].append(a)
    for i in range(1, len(rows)):
        pos = {k: j for j, k in enumerate(rows[i - 1])}
        rows[i].sort(key=lambda k: (sum(pos[a] for a in inc[k] if a in pos) / max(1, sum(a in pos for a in inc[k]))
                                    if any(a in pos for a in inc[k]) else len(pos) / 2))
    return rows, depth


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


def _blocker(p0, p1, rect, skip):
    """p0→p1 직선이 지나가 버리는 다른 상자 — 있으면 그 상자의 자리."""
    for k, (x0, y0, x1, y1) in rect.items():
        if k in skip:
            continue
        for i in range(1, 40):
            x = p0[0] + (p1[0] - p0[0]) * i / 40
            y = p0[1] + (p1[1] - p0[1]) * i / 40
            if x0 - 4 * S <= x <= x1 + 4 * S and y0 - 4 * S <= y <= y1 + 4 * S:
                return x0, y0, x1, y1
    return None


def _route(p0, p1, rect, skip):
    """화살표가 갈 길. 다른 상자를 가로지르면 그 상자 옆으로 한 번 꺾는다."""
    hit = _blocker(p0, p1, rect, skip)
    if not hit:
        return [p0, p1]
    x0, y0, x1, y1 = hit
    side = x0 - GAP_X * 0.45 if (p0[0] + p1[0]) / 2 <= (x0 + x1) / 2 else x1 + GAP_X * 0.45
    return [p0, (side, (y0 + y1) / 2), p1]


def _arrow(draw, points, weak):
    for a, b in zip(points, points[1:-1]):       # 꺾이기 전 구간은 머리 없이
        _segment(draw, a, b, weak, head=False)
    _segment(draw, points[-2], points[-1], weak, head=True)


def _segment(draw, p0, p1, weak, head=True):
    import math
    (x0, y0), (x1, y1) = p0, p1
    length = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    size = 9 * S
    ex, ey = (x1 - ux * size * 0.9, y1 - uy * size * 0.9) if head else (x1, y1)
    if weak:                                   # 점선
        dash, gap, t = 7 * S, 5 * S, 0.0
        body = math.hypot(ex - x0, ey - y0)
        while t < body:
            t2 = min(t + dash, body)
            draw.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * t2, y0 + uy * t2)], fill=LINE, width=2 * S)
            t += dash + gap
    else:
        draw.line([(x0, y0), (ex, ey)], fill=LINE, width=2 * S)
    if not head:
        return
    px, py = -uy, ux
    draw.polygon([(x1, y1), (x1 - ux * size + px * size * 0.45, y1 - uy * size + py * size * 0.45),
                  (x1 - ux * size - px * size * 0.45, y1 - uy * size - py * size * 0.45)], fill=LINE)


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
    rows, depth = _layers(nodes, edges)
    line_h = int(FONT_PX * 1.38)
    box = {}
    for k, (label, _role) in nodes.items():
        lines = _wrap(label, font, WRAP_PX)
        w = int(max(font.getlength(x) for x in lines)) + PAD_X * 2
        box[k] = (lines, max(w, 70 * S), line_h * len(lines) + PAD_Y * 2)
    row_w = [sum(box[k][1] for k in r) + GAP_X * (len(r) - 1) for r in rows]
    row_h = [max(box[k][2] for k in r) for r in rows]
    width = max(row_w) + MARGIN * 2
    height = sum(row_h) + GAP_Y * (len(rows) - 1) + MARGIN * 2
    rect, y = {}, MARGIN
    for r, rw, rh in zip(rows, row_w, row_h):
        x = (width - rw) // 2
        for k in r:
            _lines, w, h = box[k]
            rect[k] = (x, y + (rh - h) // 2, x + w, y + (rh - h) // 2 + h)
            x += w + GAP_X
        y += rh + GAP_Y

    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    labels = []
    for a, b, label, weak in edges:
        ax0, ay0, ax1, ay1 = rect[a]
        bx0, by0, bx1, by1 = rect[b]
        acx, bcx = (ax0 + ax1) / 2, (bx0 + bx1) / 2
        if depth[b] > depth[a]:                # 아래로
            p0, p1 = (acx + (bcx - acx) * 0.15, ay1), (bcx - (bcx - acx) * 0.15, by0)
        elif depth[b] < depth[a]:              # 위로 되돌아감
            p0, p1 = (acx + (bcx - acx) * 0.15, ay0), (bcx - (bcx - acx) * 0.15, by1)
        elif bcx > acx:                        # 같은 줄, 오른쪽으로
            p0, p1 = (ax1, (ay0 + ay1) / 2), (bx0, (by0 + by1) / 2)
        else:
            p0, p1 = (ax0, (ay0 + ay1) / 2), (bx1, (by0 + by1) / 2)
        path = _route(p0, p1, rect, (a, b))
        _arrow(draw, path, weak)
        if label:
            m0, m1 = (path[0], path[1]) if len(path) == 2 else (path[1], path[2])
            labels.append(((m0[0] + m1[0]) / 2, (m0[1] + m1[1]) / 2, label))
    for k, (x0, y0, x1, y1) in rect.items():
        fill, stroke, color = _css(nodes[k][1])
        draw.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=fill, outline=stroke, width=2 * S)
        lines = box[k][0]
        ty = y0 + ((y1 - y0) - line_h * len(lines)) / 2
        for ln in lines:
            draw.text(((x0 + x1) / 2, ty + line_h / 2), ln, font=font, fill=color, anchor="mm")
            ty += line_h
    for cx, cy, label in labels:               # 화살표 글은 흰 바탕 위에
        w, h = small.getlength(label) + 8 * S, LABEL_PX * 1.5
        draw.rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), fill="white")
        draw.text((cx, cy), label, font=small, fill=(70, 78, 88), anchor="mm")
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
        got = render_png(m.group(1), font_path)
        if not got:
            return m.group(0)
        png, w, h = got
        images.append((png, *size_mm(w, h)))
        return MARK % (len(images) - 1)

    return _SECTION_FENCE.sub(swap, md or ""), images
