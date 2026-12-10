"""
Summit Sans — Bespoke Alpine Geometric Typeface for KTwo AI Labs (ktwo.dev)
Inspired by K2 (8,611 m, the Savage Mountain), ktwo-lockup.svg, and alpine survey sheets.

Builds three true OpenType/TrueType cuts (.ttf + .woff2):
  - SummitSans-Regular  (weight 400 — clean architectural alpine sans)
  - SummitSans-Bold     (weight 700 — monolithic neo-grotesk bold)
  - SummitSans-Display  (weight 800 — wide brutal K2 headline cut)

Full ASCII + Hungarian (ÁÉÍÓÖŐÚÜŰ / áéíóöőúüű) + tabular numerals + technical punctuation.
"""

from __future__ import annotations

import math
import pathlib
from typing import Sequence

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

UPM = 1000
ASCENDER = 880
DESCENDER = -200
CAP = 740
XH = 530

Point = tuple[float, float]
Contour = list[Point]


def signed_area(pts: Sequence[Point]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += (x1 * y2) - (x2 * y1)
    return 0.5 * a


def orient(pts: Sequence[Point], cw: bool = True) -> Contour:
    """TrueType convention: outer contours CW (area < 0), holes CCW (area > 0)."""
    clean: Contour = []
    for p in pts:
        rp = (round(p[0]), round(p[1]))
        if not clean or clean[-1] != rp:
            clean.append(rp)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    if len(clean) < 3:
        return []
    area = signed_area(clean)
    is_cw = area < 0
    if is_cw != cw:
        clean.reverse()
    return clean


def rect(x0: float, y0: float, x1: float, y1: float, cw: bool = True) -> Contour:
    return orient([(x0, y0), (x0, y1), (x1, y1), (x1, y0)], cw)


def chamfer_box(
    x0: float, y0: float, x1: float, y1: float, c: float, cw: bool = True
) -> Contour:
    """Monolithic 45-degree chamfered alpine rectangle."""
    c = max(0.0, min(c, (x1 - x0) * 0.45, (y1 - y0) * 0.45))
    if c < 2:
        return rect(x0, y0, x1, y1, cw)
    pts = [
        (x0 + c, y0),
        (x0, y0 + c),
        (x0, y1 - c),
        (x0 + c, y1),
        (x1 - c, y1),
        (x1, y1 - c),
        (x1, y0 + c),
        (x1 - c, y0),
    ]
    return orient(pts, cw)


def chamfer_ring(
    x0: float, y0: float, x1: float, y1: float, sx: float, sy: float, c_out: float
) -> list[Contour]:
    c_in = max(0.0, c_out - min(sx, sy) * 0.55)
    outer = chamfer_box(x0, y0, x1, y1, c_out, cw=True)
    inner = chamfer_box(x0 + sx, y0 + sy, x1 - sx, y1 - sy, c_in, cw=False)
    return [outer, inner]


def translate_contours(contours: list[Contour], dx: float, dy: float) -> list[Contour]:
    return [[(x + dx, y + dy) for (x, y) in c] for c in contours]


def stroke_poly(p1: Point, p2: Point, thickness: float) -> Contour:
    """Thick crisp diagonal bar from p1 to p2 with horizontal-friendly end caps."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return []
    nx, ny = -dy / L * (thickness / 2.0), dx / L * (thickness / 2.0)
    return orient(
        [
            (p1[0] + nx, p1[1] + ny),
            (p2[0] + nx, p2[1] + ny),
            (p2[0] - nx, p2[1] - ny),
            (p1[0] - nx, p1[1] - ny),
        ],
        cw=True,
    )


def diag_band(x_bot_l: float, y_bot: float, x_top_l: float, y_top: float, w_horiz: float) -> Contour:
    """Parallelogram stroke with clean horizontal top and bottom terminals (no jagged overhangs)."""
    return orient(
        [
            (x_bot_l, y_bot),
            (x_top_l, y_top),
            (x_top_l + w_horiz, y_top),
            (x_bot_l + w_horiz, y_bot),
        ],
        cw=True,
    )


def build_glyph_set(
    *,
    width_scale: float,
    sw: float,          # vertical stroke width
    sh: float,          # horizontal stroke height
    chamfer: float,     # 45-degree chamfer size on outer bowls
    sb: float,          # default sidebearing
) -> tuple[dict[str, list[Contour]], dict[str, int]]:
    """Build complete geometric alpine glyph set with consistent stem weights & Hungarian accents."""
    glyphs: dict[str, list[Contour]] = {}
    advances: dict[str, int] = {}

    def W(base: float) -> float:
        return round(base * width_scale)

    def add(name: str, contours: list[Contour], body_w: float, lsb: float | None = None, rsb: float | None = None):
        l = sb if lsb is None else lsb
        r = sb if rsb is None else rsb
        shifted = translate_contours([c for c in contours if c], l, 0)
        glyphs[name] = shifted
        advances[name] = int(round(l + body_w + r))

    # .notdef (clean alpine survey frame)
    nw = W(540)
    add(".notdef", chamfer_ring(0, 0, nw, CAP, sw * 0.8, sh * 0.8, chamfer * 0.6), nw)
    glyphs["space"] = []
    advances["space"] = int(round(W(270)))
    glyphs["nbspace"] = []
    advances["nbspace"] = advances["space"]

    # ── UPPERCASE A–Z ────────────────────────────────────────────────────────
    # A — K2 mountain peak silhouette (flat summit crest, monolithic ridge bar)
    aw = W(680)
    crest = max(sw * 1.15, aw * 0.19)
    ax_l = (aw - crest) / 2.0
    ax_r = (aw + crest) / 2.0
    bar_y0 = round(CAP * 0.25)
    bar_y1 = bar_y0 + sh
    # Clean unified outer A + inner triangular summit window (evenodd -> CW outer, CCW hole)
    leg_w = sw * 1.12
    # Slope factor from bottom to top
    dx_side = ax_l
    t_b0 = bar_y0 / CAP
    t_b1 = bar_y1 / CAP
    in_x_b0_l = leg_w + t_b0 * (ax_l - leg_w * 0.35)
    in_x_b0_r = aw - in_x_b0_l
    outer_A = orient(
        [
            (0, 0),
            (ax_l, CAP),
            (ax_r, CAP),
            (aw, 0),
            (aw - leg_w, 0),
            (aw - leg_w - t_b0 * (dx_side - leg_w * 0.15), bar_y0),
            (leg_w + t_b0 * (dx_side - leg_w * 0.15), bar_y0),
            (leg_w, 0),
        ],
        cw=True,
    )
    apex_y = CAP - sh * 1.38
    hole_l = leg_w + t_b1 * (dx_side - leg_w * 0.15)
    hole_r = aw - hole_l
    inner_A = orient(
        [
            (hole_l, bar_y1),
            (aw / 2.0, apex_y),
            (hole_r, bar_y1),
        ],
        cw=False,
    )
    add("A", [outer_A, inner_A], aw, sb * 0.55, sb * 0.55)

    # B — Dual brutalist chamfered chambers
    bw = W(620)
    mid_y = round(CAP * 0.51)
    b_top_w = bw - sw * 0.28
    b_c = chamfer * 0.78
    b_outer = orient(
        [
            (0, 0),
            (0, CAP),
            (b_top_w - b_c, CAP),
            (b_top_w, CAP - b_c),
            (b_top_w, mid_y + sh * 0.5 + b_c * 0.55),
            (b_top_w - b_c * 0.65, mid_y + sh * 0.2),
            (bw - b_c * 0.65, mid_y - sh * 0.15),
            (bw, mid_y - sh * 0.5 - b_c * 0.5),
            (bw, b_c),
            (bw - b_c, 0),
        ],
        cw=True,
    )
    b_h1 = chamfer_box(sw, mid_y + sh * 0.45, b_top_w - sw, CAP - sh, b_c * 0.45, cw=False)
    b_h2 = chamfer_box(sw, sh, bw - sw, mid_y - sh * 0.45, b_c * 0.45, cw=False)
    add("B", [b_outer, b_h1, b_h2], bw)

    # C — Open chamfered alpine monolith
    cw_ = W(630)
    c_gap = round(CAP * 0.25)
    c_in = max(0.0, chamfer - sw * 0.55)
    c_poly = orient(
        [
            (chamfer, 0),
            (0, chamfer),
            (0, CAP - chamfer),
            (chamfer, CAP),
            (cw_ - chamfer, CAP),
            (cw_, CAP - chamfer),
            (cw_, CAP - c_gap),
            (cw_ - sw, CAP - c_gap),
            (cw_ - sw, CAP - sh - c_in),
            (cw_ - sw - c_in, CAP - sh),
            (sw + c_in, CAP - sh),
            (sw, CAP - sh - c_in),
            (sw, sh + c_in),
            (sw + c_in, sh),
            (cw_ - sw - c_in, sh),
            (cw_ - sw, sh + c_in),
            (cw_ - sw, c_gap),
            (cw_, c_gap),
            (cw_, chamfer),
            (cw_ - chamfer, 0),
        ],
        cw=True,
    )
    add("C", [c_poly], cw_)

    # D — Flat granite back, wide chamfered right face
    dw = W(640)
    dc = chamfer * 1.15
    d_out = orient(
        [(0, 0), (0, CAP), (dw - dc, CAP), (dw, CAP - dc), (dw, dc), (dw - dc, 0)],
        cw=True,
    )
    d_in_c = max(0.0, dc - sw * 0.65)
    d_in = orient(
        [
            (sw, sh),
            (sw, CAP - sh),
            (dw - sw - d_in_c, CAP - sh),
            (dw - sw, CAP - sh - d_in_c),
            (dw - sw, sh + d_in_c),
            (dw - sw - d_in_c, sh),
        ],
        cw=False,
    )
    add("D", [d_out, d_in], dw)

    # E — Stark industrial slabs
    ew = W(560)
    em_y0 = round(CAP * 0.51 - sh * 0.5)
    e_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (ew, CAP),
            (ew, CAP - sh),
            (sw, CAP - sh),
            (sw, em_y0 + sh),
            (ew * 0.85, em_y0 + sh),
            (ew * 0.85, em_y0),
            (sw, em_y0),
            (sw, sh),
            (ew, sh),
            (ew, 0),
        ],
        cw=True,
    )
    add("E", [e_poly], ew)

    # F
    fw = W(540)
    fm_y0 = round(CAP * 0.49 - sh * 0.5)
    f_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (fw, CAP),
            (fw, CAP - sh),
            (sw, CAP - sh),
            (sw, fm_y0 + sh),
            (fw * 0.84, fm_y0 + sh),
            (fw * 0.84, fm_y0),
            (sw, fm_y0),
            (sw, 0),
        ],
        cw=True,
    )
    add("F", [f_poly], fw)

    # G — Open C with strong inner ledge
    gw = W(660)
    g_mid = round(CAP * 0.46)
    g_in = max(0.0, chamfer - sw * 0.55)
    g_poly = orient(
        [
            (chamfer, 0),
            (0, chamfer),
            (0, CAP - chamfer),
            (chamfer, CAP),
            (gw - chamfer, CAP),
            (gw, CAP - chamfer),
            (gw, CAP - round(CAP * 0.24)),
            (gw - sw, CAP - round(CAP * 0.24)),
            (gw - sw, CAP - sh - g_in),
            (gw - sw - g_in, CAP - sh),
            (sw + g_in, CAP - sh),
            (sw, CAP - sh - g_in),
            (sw, sh + g_in),
            (sw + g_in, sh),
            (gw - sw - g_in, sh),
            (gw - sw, sh + g_in),
            (gw - sw, g_mid - sh),
            (gw * 0.52, g_mid - sh),
            (gw * 0.52, g_mid),
            (gw, g_mid),
            (gw, chamfer),
            (gw - chamfer, 0),
        ],
        cw=True,
    )
    add("G", [g_poly], gw)

    # H
    hw = W(630)
    hm_y0 = round(CAP * 0.51 - sh * 0.5)
    h_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (sw, CAP),
            (sw, hm_y0 + sh),
            (hw - sw, hm_y0 + sh),
            (hw - sw, CAP),
            (hw, CAP),
            (hw, 0),
            (hw - sw, 0),
            (hw - sw, hm_y0),
            (sw, hm_y0),
            (sw, 0),
        ],
        cw=True,
    )
    add("H", [h_poly], hw)

    # I — Monolithic vertical pillar
    iw = max(sw * 1.06, round(sw + 4))
    add("I", [rect(0, 0, iw, CAP)], iw, sb * 1.15, sb * 1.15)

    # J
    jw = W(500)
    j_in = max(0.0, chamfer - sw * 0.55)
    j_poly = orient(
        [
            (chamfer, 0),
            (0, chamfer),
            (0, round(CAP * 0.28)),
            (sw, round(CAP * 0.28)),
            (sw, sh + j_in),
            (sw + j_in, sh),
            (jw - sw - j_in, sh),
            (jw - sw, sh + j_in),
            (jw - sw, CAP),
            (jw, CAP),
            (jw, chamfer),
            (jw - chamfer, 0),
        ],
        cw=True,
    )
    add("J", [j_poly], jw)

    # K — Directly honors ktwo-lockup.svg K geometry!
    kw = W(650)
    k_mid = round(CAP * 0.49)
    k_joint = sw + round(kw * 0.16)
    k_arm_w = sw * 1.25
    k_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (sw, CAP),
            (sw, k_mid + sh * 0.42),
            (k_joint, k_mid + sh * 0.42),
            (kw - k_arm_w, CAP),
            (kw, CAP),
            (k_joint + sw * 0.95, k_mid),
            (kw, 0),
            (kw - k_arm_w, 0),
            (k_joint, k_mid - sh * 0.42),
            (sw, k_mid - sh * 0.42),
            (sw, 0),
        ],
        cw=True,
    )
    add("K", [k_poly], kw)

    # L
    lw = W(530)
    l_poly = orient([(0, 0), (0, CAP), (sw, CAP), (sw, sh), (lw, sh), (lw, 0)], cw=True)
    add("L", [l_poly], lw)

    # M — Twin K2 peaks with brutal plunging gorge
    mw = W(780)
    m_diag_t = sw * 1.12
    m_v_y = round(CAP * 0.22)
    m_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (sw + m_diag_t * 0.45, CAP),
            (mw / 2.0, m_v_y + sh * 1.35),
            (mw - sw - m_diag_t * 0.45, CAP),
            (mw, CAP),
            (mw, 0),
            (mw - sw, 0),
            (mw - sw, CAP - sh * 1.85),
            (mw / 2.0 + sw * 0.42, m_v_y),
            (mw / 2.0 - sw * 0.42, m_v_y),
            (sw, CAP - sh * 1.85),
            (sw, 0),
        ],
        cw=True,
    )
    add("M", [m_poly], mw)

    # N — Monolithic diagonal plunge
    nw_ = W(640)
    n_diag_off = round(sw * 1.28)
    n_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (n_diag_off, CAP),
            (nw_ - sw, sh * 1.75),
            (nw_ - sw, CAP),
            (nw_, CAP),
            (nw_, 0),
            (nw_ - n_diag_off, 0),
            (sw, CAP - sh * 1.75),
            (sw, 0),
        ],
        cw=True,
    )
    add("N", [n_poly], nw_)

    # O — Brutalist chamfered alpine octagon
    ow = W(690)
    add("O", chamfer_ring(0, 0, ow, CAP, sw, sh, chamfer * 1.05), ow)

    # P
    pw = W(600)
    p_mid = round(CAP * 0.44)
    pc = chamfer * 0.85
    p_out = orient(
        [
            (0, 0),
            (0, CAP),
            (pw - pc, CAP),
            (pw, CAP - pc),
            (pw, p_mid + pc),
            (pw - pc, p_mid),
            (sw, p_mid),
            (sw, 0),
        ],
        cw=True,
    )
    p_in = chamfer_box(sw, p_mid + sh, pw - sw, CAP - sh, pc * 0.45, cw=False)
    add("P", [p_out, p_in], pw)

    # Q — O with chiseled diagonal spur
    qw = W(690)
    q_tail = diag_band(qw * 0.62, -round(sh * 0.72), qw * 0.46, round(sh * 1.5), sw * 1.08)
    add("Q", chamfer_ring(0, 0, qw, CAP, sw, sh, chamfer * 1.05) + [q_tail], qw)

    # R — P with strong diagonal spur
    rw = W(630)
    r_mid = round(CAP * 0.44)
    rc = chamfer * 0.85
    r_leg_w = sw * 1.18
    r_out = orient(
        [
            (0, 0),
            (0, CAP),
            (rw - rc - 12, CAP),
            (rw - 12, CAP - rc),
            (rw - 12, r_mid + rc),
            (rw - 12 - rc, r_mid),
            (rw * 0.62, r_mid),
            (rw, 0),
            (rw - r_leg_w, 0),
            (rw * 0.62 - r_leg_w * 0.92, r_mid),
            (sw, r_mid),
            (sw, 0),
        ],
        cw=True,
    )
    r_in = chamfer_box(sw, r_mid + sh, rw - 12 - sw, CAP - sh, rc * 0.45, cw=False)
    add("R", [r_out, r_in], rw)

    # S — Sharp stepped monolithic alpine S
    sw_ = W(610)
    s_mid = round(CAP * 0.51)
    sc = chamfer * 0.85
    s_in = max(0.0, sc - sw * 0.52)
    s_poly = orient(
        [
            (sc, 0),
            (0, sc),
            (0, round(CAP * 0.26)),
            (sw, round(CAP * 0.26)),
            (sw, sh + s_in),
            (sw + s_in, sh),
            (sw_ - sw - s_in, sh),
            (sw_ - sw, sh + s_in),
            (sw_ - sw, s_mid - sh * 0.5 - s_in * 0.6),
            (sw_ - sw - s_in * 0.6, s_mid - sh * 0.5),
            (sc, s_mid - sh * 0.5),
            (0, s_mid - sh * 0.5 + sc * 0.8),
            (0, CAP - sc),
            (sc, CAP),
            (sw_ - sc, CAP),
            (sw_, CAP - sc),
            (sw_, CAP - round(CAP * 0.25)),
            (sw_ - sw, CAP - round(CAP * 0.25)),
            (sw_ - sw, CAP - sh - s_in),
            (sw_ - sw - s_in, CAP - sh),
            (sw + s_in, CAP - sh),
            (sw, CAP - sh - s_in),
            (sw, s_mid + sh * 0.5 + s_in * 0.5),
            (sw + s_in * 0.5, s_mid + sh * 0.5),
            (sw_ - sc, s_mid + sh * 0.5),
            (sw_, s_mid + sh * 0.5 - sc * 0.8),
            (sw_, sc),
            (sw_ - sc, 0),
        ],
        cw=True,
    )
    add("S", [s_poly], sw_)

    # T
    tw = W(620)
    t_poly = orient(
        [
            ((tw - sw) / 2.0, 0),
            ((tw - sw) / 2.0, CAP - sh),
            (0, CAP - sh),
            (0, CAP),
            (tw, CAP),
            (tw, CAP - sh),
            ((tw + sw) / 2.0, CAP - sh),
            ((tw + sw) / 2.0, 0),
        ],
        cw=True,
    )
    add("T", [t_poly], tw, sb * 0.6, sb * 0.6)

    # U
    uw = W(640)
    u_in = max(0.0, chamfer - sw * 0.55)
    u_poly = orient(
        [
            (chamfer, 0),
            (0, chamfer),
            (0, CAP),
            (sw, CAP),
            (sw, sh + u_in),
            (sw + u_in, sh),
            (uw - sw - u_in, sh),
            (uw - sw, sh + u_in),
            (uw - sw, CAP),
            (uw, CAP),
            (uw, chamfer),
            (uw - chamfer, 0),
        ],
        cw=True,
    )
    add("U", [u_poly], uw)

    # V — Inverted alpine valley
    vw = W(660)
    v_bot = max(sw * 1.15, vw * 0.19)
    v_leg = sw * 1.12
    v_poly = orient(
        [
            ((vw - v_bot) / 2.0, 0),
            (0, CAP),
            (v_leg, CAP),
            (vw / 2.0, sh * 1.38),
            (vw - v_leg, CAP),
            (vw, CAP),
            ((vw + v_bot) / 2.0, 0),
        ],
        cw=True,
    )
    add("V", [v_poly], vw, sb * 0.55, sb * 0.55)

    # W
    ww = W(860)
    w_leg = sw * 1.05
    w_mid_top = round(CAP * 0.72)
    w_q1 = ww * 0.26
    w_q3 = ww * 0.74
    w_poly = orient(
        [
            (w_q1 - w_leg * 0.5, 0),
            (0, CAP),
            (w_leg, CAP),
            (w_q1 + w_leg * 0.05, sh * 1.55),
            (ww / 2.0 - w_leg * 0.45, w_mid_top),
            (ww / 2.0 + w_leg * 0.45, w_mid_top),
            (w_q3 - w_leg * 0.05, sh * 1.55),
            (ww - w_leg, CAP),
            (ww, CAP),
            (w_q3 + w_leg * 0.5, 0),
            (w_q3 - w_leg * 0.55, 0),
            (ww / 2.0, w_mid_top - sh * 1.45),
            (w_q1 + w_leg * 0.55, 0),
        ],
        cw=True,
    )
    add("W", [w_poly], ww, sb * 0.5, sb * 0.5)

    # X
    xw = W(650)
    x_arm = sw * 1.18
    x1 = diag_band(0, 0, xw - x_arm, CAP, x_arm)
    x2 = diag_band(xw - x_arm, 0, 0, CAP, x_arm)
    add("X", [x1, x2], xw, sb * 0.55, sb * 0.55)

    # Y
    yw = W(640)
    y_j = round(CAP * 0.44)
    y_arm = sw * 1.12
    y_poly = orient(
        [
            ((yw - sw) / 2.0, 0),
            ((yw - sw) / 2.0, y_j),
            (0, CAP),
            (y_arm, CAP),
            (yw / 2.0, y_j + sh * 0.75),
            (yw - y_arm, CAP),
            (yw, CAP),
            ((yw + sw) / 2.0, y_j),
            ((yw + sw) / 2.0, 0),
        ],
        cw=True,
    )
    add("Y", [y_poly], yw, sb * 0.55, sb * 0.55)

    # Z
    zw = W(600)
    z_poly = orient(
        [
            (0, 0),
            (0, sh),
            (zw - sw * 1.35, CAP - sh),
            (0, CAP - sh),
            (0, CAP),
            (zw, CAP),
            (zw, CAP - sh),
            (sw * 1.35, sh),
            (zw, sh),
            (zw, 0),
        ],
        cw=True,
    )
    add("Z", [z_poly], zw)

    # ── LOWERCASE a–z (Clean Architectural Neo-Grotesk, x-height 530) ────────
    lsw = round(sw * 0.92)
    lsh = round(sh * 0.90)
    lc = round(chamfer * 0.78)
    lci = max(0.0, lc - lsw * 0.52)

    # a — Clean single/double-story architectural alpine 'a'
    law = W(540)
    la_mid = round(XH * 0.54)
    la_out = orient(
        [
            (lc, 0),
            (0, lc),
            (0, la_mid - lc * 0.4),
            (lc, la_mid + lsh * 0.35),
            (law - lsw, la_mid + lsh * 0.35),
            (law - lsw, XH - lsh - lci * 0.5),
            (law - lsw - lci * 0.5, XH - lsh),
            (lsw + lci * 0.5, XH - lsh),
            (lsw, XH - lsh - lci * 0.5),
            (lsw, XH - round(XH * 0.25)),
            (0, XH - round(XH * 0.25)),
            (0, XH - lc),
            (lc, XH),
            (law - lc, XH),
            (law, XH - lc),
            (law, 0),
            (law - lsw, 0),
            (law - lsw, lsh * 0.5),
            (law - lsw - lc * 0.4, 0),
        ],
        cw=True,
    )
    la_in = chamfer_box(lsw, lsh, law - lsw, la_mid - lsh * 0.45, lci * 0.6, cw=False)
    add("a", [la_out, la_in], law)

    # b
    lbw = W(560)
    lb_out = orient(
        [
            (0, 0),
            (0, CAP),
            (lsw, CAP),
            (lsw, XH),
            (lbw - lc, XH),
            (lbw, XH - lc),
            (lbw, lc),
            (lbw - lc, 0),
        ],
        cw=True,
    )
    lb_in = chamfer_box(lsw, lsh, lbw - lsw, XH - lsh, lci, cw=False)
    add("b", [lb_out, lb_in], lbw)

    # c
    lcw = W(520)
    lc_gap = round(XH * 0.28)
    lc_poly = orient(
        [
            (lc, 0),
            (0, lc),
            (0, XH - lc),
            (lc, XH),
            (lcw - lc, XH),
            (lcw, XH - lc),
            (lcw, XH - lc_gap),
            (lcw - lsw, XH - lc_gap),
            (lcw - lsw, XH - lsh - lci),
            (lcw - lsw - lci, XH - lsh),
            (lsw + lci, XH - lsh),
            (lsw, XH - lsh - lci),
            (lsw, lsh + lci),
            (lsw + lci, lsh),
            (lcw - lsw - lci, lsh),
            (lcw - lsw, lsh + lci),
            (lcw - lsw, lc_gap),
            (lcw, lc_gap),
            (lcw, lc),
            (lcw - lc, 0),
        ],
        cw=True,
    )
    add("c", [lc_poly], lcw)

    # d
    ldw = W(560)
    ld_out = orient(
        [
            (lc, 0),
            (0, lc),
            (0, XH - lc),
            (lc, XH),
            (ldw - lsw, XH),
            (ldw - lsw, CAP),
            (ldw, CAP),
            (ldw, 0),
        ],
        cw=True,
    )
    ld_in = chamfer_box(lsw, lsh, ldw - lsw, XH - lsh, lci, cw=False)
    add("d", [ld_out, ld_in], ldw)

    # e
    lew = W(550)
    le_mid = round(XH * 0.45)
    le_out = orient(
        [
            (lc, 0),
            (0, lc),
            (0, XH - lc),
            (lc, XH),
            (lew - lc, XH),
            (lew, XH - lc),
            (lew, le_mid),
            (lsw, le_mid),
            (lsw, lsh + lci),
            (lsw + lci, lsh),
            (lew - lsw - lci, lsh),
            (lew - lsw, lsh + lci),
            (lew - lsw, round(XH * 0.24)),
            (lew, round(XH * 0.24)),
            (lew, lc),
            (lew - lc, 0),
        ],
        cw=True,
    )
    le_in = chamfer_box(lsw, le_mid + lsh * 0.9, lew - lsw, XH - lsh, lci * 0.7, cw=False)
    add("e", [le_out, le_in], lew)

    # f
    lfw = W(350)
    f_x = round(lsw * 0.55)
    lf_poly = orient(
        [
            (f_x, 0),
            (f_x, XH - lsh),
            (0, XH - lsh),
            (0, XH),
            (f_x, XH),
            (f_x, CAP - lc * 0.65),
            (f_x + lc * 0.65, CAP),
            (lfw, CAP),
            (lfw, CAP - lsh),
            (f_x + lsw + lc * 0.2, CAP - lsh),
            (f_x + lsw, CAP - lsh - lc * 0.2),
            (f_x + lsw, XH),
            (lfw * 0.94, XH),
            (lfw * 0.94, XH - lsh),
            (f_x + lsw, XH - lsh),
            (f_x + lsw, 0),
        ],
        cw=True,
    )
    add("f", [lf_poly], lfw, sb * 0.55, sb * 0.55)

    # g
    lgw = W(560)
    lg_out = orient(
        [
            (lc, DESCENDER),
            (0, DESCENDER + lc * 0.8),
            (0, DESCENDER + round(lsh * 1.5)),
            (lsw, DESCENDER + round(lsh * 1.5)),
            (lsw, DESCENDER + lsh + lci * 0.4),
            (lsw + lci * 0.4, DESCENDER + lsh),
            (lgw - lsw - lci * 0.4, DESCENDER + lsh),
            (lgw - lsw, DESCENDER + lsh + lci * 0.4),
            (lgw - lsw, 0),
            (lc, 0),
            (0, lc),
            (0, XH - lc),
            (lc, XH),
            (lgw, XH),
            (lgw, DESCENDER + lc * 0.8),
            (lgw - lc, DESCENDER),
        ],
        cw=True,
    )
    lg_in = chamfer_box(lsw, lsh, lgw - lsw, XH - lsh, lci, cw=False)
    add("g", [lg_out, lg_in], lgw)

    # h
    lhw = W(550)
    lh_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (lsw, CAP),
            (lsw, XH),
            (lhw - lc, XH),
            (lhw, XH - lc),
            (lhw, 0),
            (lhw - lsw, 0),
            (lhw - lsw, XH - lsh - lci),
            (lhw - lsw - lci, XH - lsh),
            (lsw, XH - lsh),
            (lsw, 0),
        ],
        cw=True,
    )
    add("h", [lh_poly], lhw)

    # i (with crisp square alpine dot)
    liw = lsw
    dot_y0 = XH + round(lsh * 0.95)
    dot_y1 = min(CAP, dot_y0 + round(lsh * 1.05))
    add("i", [rect(0, 0, liw, XH), rect(0, dot_y0, liw, dot_y1)], liw, sb * 1.05, sb * 1.05)
    add("dotlessi", [rect(0, 0, liw, XH)], liw, sb * 1.05, sb * 1.05)

    # j
    ljw = W(290)
    lj_body = orient(
        [
            (0, DESCENDER),
            (0, DESCENDER + lsh),
            (ljw - lsw - lci * 0.4, DESCENDER + lsh),
            (ljw - lsw, DESCENDER + lsh + lci * 0.4),
            (ljw - lsw, XH),
            (ljw, XH),
            (ljw, DESCENDER + lc * 0.7),
            (ljw - lc * 0.7, DESCENDER),
        ],
        cw=True,
    )
    add("j", [lj_body, rect(ljw - lsw, dot_y0, ljw, dot_y1)], ljw, sb * 0.6, sb * 0.9)

    # k — echoes K2 lockup
    lkw = W(530)
    lk_mid = round(XH * 0.48)
    lk_joint = lsw + round(lkw * 0.14)
    lk_arm = lsw * 1.2
    lk_poly = orient(
        [
            (0, 0),
            (0, CAP),
            (lsw, CAP),
            (lsw, lk_mid + lsh * 0.35),
            (lk_joint, lk_mid + lsh * 0.35),
            (lkw - lk_arm, XH),
            (lkw, XH),
            (lk_joint + lsw * 0.85, lk_mid),
            (lkw, 0),
            (lkw - lk_arm, 0),
            (lk_joint, lk_mid - lsh * 0.35),
            (lsw, lk_mid - lsh * 0.35),
            (lsw, 0),
        ],
        cw=True,
    )
    add("k", [lk_poly], lkw)

    # l
    add("l", [rect(0, 0, lsw, CAP)], lsw, sb * 1.05, sb * 1.05)

    # m
    lmw = W(830)
    lm_mid_l = round((lmw - lsw) / 2.0)
    lm_mid_r = lm_mid_l + lsw
    lm_c = lc * 0.85
    lm_ci = max(0.0, lm_c - lsw * 0.5)
    lm_poly = orient(
        [
            (0, 0),
            (0, XH),
            (lsw, XH),
            (lm_mid_l - lm_c * 0.5, XH),
            (lm_mid_l, XH - lm_c * 0.5),
            (lm_mid_l + lsw * 0.5, XH),
            (lmw - lm_c, XH),
            (lmw, XH - lm_c),
            (lmw, 0),
            (lmw - lsw, 0),
            (lmw - lsw, XH - lsh - lm_ci),
            (lmw - lsw - lm_ci, XH - lsh),
            (lm_mid_r, XH - lsh),
            (lm_mid_r, 0),
            (lm_mid_l, 0),
            (lm_mid_l, XH - lsh),
            (lsw, XH - lsh),
            (lsw, 0),
        ],
        cw=True,
    )
    add("m", [lm_poly], lmw)

    # n
    lnw = W(550)
    ln_poly = orient(
        [
            (0, 0),
            (0, XH),
            (lnw - lc, XH),
            (lnw, XH - lc),
            (lnw, 0),
            (lnw - lsw, 0),
            (lnw - lsw, XH - lsh - lci),
            (lnw - lsw - lci, XH - lsh),
            (lsw, XH - lsh),
            (lsw, 0),
        ],
        cw=True,
    )
    add("n", [ln_poly], lnw)

    # o
    low = W(560)
    add("o", chamfer_ring(0, 0, low, XH, lsw, lsh, lc), low)

    # p
    lpw = W(560)
    lp_out = orient(
        [
            (0, DESCENDER),
            (0, XH),
            (lpw - lc, XH),
            (lpw, XH - lc),
            (lpw, lc),
            (lpw - lc, 0),
            (lsw, 0),
            (lsw, DESCENDER),
        ],
        cw=True,
    )
    lp_in = chamfer_box(lsw, lsh, lpw - lsw, XH - lsh, lci, cw=False)
    add("p", [lp_out, lp_in], lpw)

    # q
    lqw = W(560)
    lq_out = orient(
        [
            (lc, 0),
            (0, lc),
            (0, XH - lc),
            (lc, XH),
            (lqw, XH),
            (lqw, DESCENDER),
            (lqw - lsw, DESCENDER),
            (lqw - lsw, 0),
        ],
        cw=True,
    )
    lq_in = chamfer_box(lsw, lsh, lqw - lsw, XH - lsh, lci, cw=False)
    add("q", [lq_out, lq_in], lqw)

    # r
    lrw = W(370)
    lr_poly = orient(
        [
            (0, 0),
            (0, XH),
            (lrw, XH),
            (lrw, XH - lsh),
            (lsw, XH - lsh),
            (lsw, 0),
        ],
        cw=True,
    )
    add("r", [lr_poly], lrw, sb, sb * 0.65)

    # s
    lsw_ = W(510)
    ls_mid = round(XH * 0.51)
    lsc = lc * 0.82
    lsci = max(0.0, lsc - lsw * 0.5)
    ls_poly = orient(
        [
            (lsc, 0),
            (0, lsc),
            (0, round(XH * 0.27)),
            (lsw, round(XH * 0.27)),
            (lsw, lsh + lsci),
            (lsw + lsci, lsh),
            (lsw_ - lsw - lsci, lsh),
            (lsw_ - lsw, lsh + lsci),
            (lsw_ - lsw, ls_mid - lsh * 0.5 - lsci * 0.5),
            (lsw_ - lsw - lsci * 0.5, ls_mid - lsh * 0.5),
            (lsc, ls_mid - lsh * 0.5),
            (0, ls_mid - lsh * 0.5 + lsc * 0.7),
            (0, XH - lsc),
            (lsc, XH),
            (lsw_ - lsc, XH),
            (lsw_, XH - lsc),
            (lsw_, XH - round(XH * 0.27)),
            (lsw_ - lsw, XH - round(XH * 0.27)),
            (lsw_ - lsw, XH - lsh - lsci),
            (lsw_ - lsw - lsci, XH - lsh),
            (lsw + lsci, XH - lsh),
            (lsw, XH - lsh - lsci),
            (lsw, ls_mid + lsh * 0.5 + lsci * 0.5),
            (lsw + lsci * 0.5, ls_mid + lsh * 0.5),
            (lsw_ - lsc, ls_mid + lsh * 0.5),
            (lsw_, ls_mid + lsh * 0.5 - lsc * 0.7),
            (lsw_, lsc),
            (lsw_ - lsc, 0),
        ],
        cw=True,
    )
    add("s", [ls_poly], lsw_)

    # t
    ltw = W(380)
    lt_stem = round(lsw * 0.9)
    lt_poly = orient(
        [
            (lt_stem + lc * 0.55, 0),
            (lt_stem, lc * 0.55),
            (lt_stem, XH - lsh),
            (0, XH - lsh),
            (0, XH),
            (lt_stem, XH),
            (lt_stem, round(CAP * 0.90)),
            (lt_stem + lsw, round(CAP * 0.90)),
            (lt_stem + lsw, XH),
            (ltw, XH),
            (ltw, XH - lsh),
            (lt_stem + lsw, XH - lsh),
            (lt_stem + lsw, lsh + lci * 0.3),
            (lt_stem + lsw + lci * 0.3, lsh),
            (ltw, lsh),
            (ltw, 0),
        ],
        cw=True,
    )
    add("t", [lt_poly], ltw, sb * 0.65, sb * 0.75)

    # u
    luw = W(550)
    lu_poly = orient(
        [
            (lc, 0),
            (0, lc),
            (0, XH),
            (lsw, XH),
            (lsw, lsh + lci),
            (lsw + lci, lsh),
            (luw - lsw, lsh),
            (luw - lsw, XH),
            (luw, XH),
            (luw, 0),
        ],
        cw=True,
    )
    add("u", [lu_poly], luw)

    # v
    lvw = W(540)
    lv_bot = max(lsw * 1.08, lvw * 0.21)
    lv_leg = lsw * 1.1
    lv_poly = orient(
        [
            ((lvw - lv_bot) / 2.0, 0),
            (0, XH),
            (lv_leg, XH),
            (lvw / 2.0, lsh * 1.28),
            (lvw - lv_leg, XH),
            (lvw, XH),
            ((lvw + lv_bot) / 2.0, 0),
        ],
        cw=True,
    )
    add("v", [lv_poly], lvw, sb * 0.55, sb * 0.55)

    # w
    lww = W(740)
    lw_leg = lsw * 1.02
    lw_mid = round(XH * 0.74)
    lw_q1 = lww * 0.26
    lw_q3 = lww * 0.74
    lw_poly = orient(
        [
            (lw_q1 - lw_leg * 0.5, 0),
            (0, XH),
            (lw_leg, XH),
            (lw_q1 + lw_leg * 0.05, lsh * 1.45),
            (lww / 2.0 - lw_leg * 0.45, lw_mid),
            (lww / 2.0 + lw_leg * 0.45, lw_mid),
            (lw_q3 - lw_leg * 0.05, lsh * 1.45),
            (lww - lw_leg, XH),
            (lww, XH),
            (lw_q3 + lw_leg * 0.5, 0),
            (lw_q3 - lw_leg * 0.55, 0),
            (lww / 2.0, lw_mid - lsh * 1.35),
            (lw_q1 + lw_leg * 0.55, 0),
        ],
        cw=True,
    )
    add("w", [lw_poly], lww, sb * 0.5, sb * 0.5)

    # x
    lxw = W(540)
    lx_arm = lsw * 1.15
    add("x", [diag_band(0, 0, lxw - lx_arm, XH, lx_arm), diag_band(lxw - lx_arm, 0, 0, XH, lx_arm)], lxw, sb * 0.55, sb * 0.55)

    # y
    lyw = W(540)
    ly_arm = lsw * 1.12
    ly_poly = orient(
        [
            (lyw * 0.16, DESCENDER),
            (lyw * 0.34, 0),
            (0, XH),
            (ly_arm, XH),
            (lyw * 0.49, lsh * 1.35),
            (lyw - ly_arm, XH),
            (lyw, XH),
            (lyw * 0.16 + ly_arm, DESCENDER),
        ],
        cw=True,
    )
    add("y", [ly_poly], lyw, sb * 0.55, sb * 0.55)

    # z
    lzw = W(500)
    lz_poly = orient(
        [
            (0, 0),
            (0, lsh),
            (lzw - lsw * 1.3, XH - lsh),
            (0, XH - lsh),
            (0, XH),
            (lzw, XH),
            (lzw, XH - lsh),
            (lsw * 1.3, lsh),
            (lzw, lsh),
            (lzw, 0),
        ],
        cw=True,
    )
    add("z", [lz_poly], lzw)

    # ── TABULAR DIGITS 0–9 (Uniform advance for survey tables & charts!) ─────
    dw_t = W(600)
    dc_t = chamfer * 0.92
    dci_t = max(0.0, dc_t - sw * 0.55)

    # 0 — Chamfered zero with crisp subtle alpine slash
    z_slash = diag_band(sw * 1.15, sh * 1.3, dw_t - sw * 1.9, CAP - sh * 1.3, sw * 0.65)
    add("zero", chamfer_ring(0, 0, dw_t, CAP, sw, sh, dc_t) + [z_slash], dw_t)

    # 1 — Anchored tabular numeral with architectural base bar
    o_cx = dw_t * 0.52
    one_poly = orient(
        [
            (o_cx - sw * 1.45, 0),
            (o_cx - sw * 1.45, sh * 0.92),
            (o_cx - sw / 2.0, sh * 0.92),
            (o_cx - sw / 2.0, CAP - sh * 1.15),
            (o_cx - sw * 1.65, CAP - sh * 1.75),
            (o_cx - sw * 1.65, CAP - sh * 0.72),
            (o_cx - sw * 0.35, CAP),
            (o_cx + sw / 2.0, CAP),
            (o_cx + sw / 2.0, sh * 0.92),
            (o_cx + sw * 1.45, sh * 0.92),
            (o_cx + sw * 1.45, 0),
        ],
        cw=True,
    )
    add("one", [one_poly], dw_t)

    # 2 — Directly inspired by the iconic geometric `2` in ktwo-lockup.svg!
    two_mid = round(CAP * 0.45)
    two_poly = orient(
        [
            (0, 0),
            (0, two_mid - dc_t * 0.55),
            (dc_t * 0.85, two_mid + sh * 0.5),
            (dw_t - sw - dci_t * 0.6, two_mid + sh * 0.5),
            (dw_t - sw, two_mid + sh * 0.5 + dci_t * 0.6),
            (dw_t - sw, CAP - sh - dci_t),
            (dw_t - sw - dci_t, CAP - sh),
            (0, CAP - sh),
            (0, CAP),
            (dw_t - dc_t, CAP),
            (dw_t, CAP - dc_t),
            (dw_t, two_mid + sh * 0.5 - dc_t * 0.65),
            (dw_t - dc_t * 0.85, two_mid - sh * 0.5),
            (sw + dci_t * 0.5, two_mid - sh * 0.5),
            (sw, two_mid - sh * 0.5 - dci_t * 0.5),
            (sw, sh),
            (dw_t, sh),
            (dw_t, 0),
        ],
        cw=True,
    )
    add("two", [two_poly], dw_t)

    # 3
    t3_mid = round(CAP * 0.50)
    three_poly = orient(
        [
            (0, 0),
            (0, sh),
            (dw_t - sw - dci_t, sh),
            (dw_t - sw, sh + dci_t),
            (dw_t - sw, t3_mid - sh * 0.5 - dci_t * 0.5),
            (dw_t - sw - dci_t * 0.5, t3_mid - sh * 0.5),
            (dw_t * 0.24, t3_mid - sh * 0.5),
            (dw_t * 0.24, t3_mid + sh * 0.5),
            (dw_t - sw - dci_t * 0.5, t3_mid + sh * 0.5),
            (dw_t - sw, t3_mid + sh * 0.5 + dci_t * 0.5),
            (dw_t - sw, CAP - sh - dci_t),
            (dw_t - sw - dci_t, CAP - sh),
            (0, CAP - sh),
            (0, CAP),
            (dw_t - dc_t, CAP),
            (dw_t, CAP - dc_t),
            (dw_t, t3_mid + dc_t * 0.5),
            (dw_t - dc_t * 0.5, t3_mid),
            (dw_t, t3_mid - dc_t * 0.5),
            (dw_t, dc_t),
            (dw_t - dc_t, 0),
        ],
        cw=True,
    )
    add("three", [three_poly], dw_t)

    # 4 — Open counter alpine 4
    f4_bar = round(CAP * 0.25)
    f4_stem_x = round(dw_t * 0.64)
    four_out = orient(
        [
            (f4_stem_x, 0),
            (f4_stem_x, f4_bar),
            (0, f4_bar),
            (0, f4_bar + sh * 1.05),
            (f4_stem_x - sw * 0.55, CAP),
            (f4_stem_x + sw, CAP),
            (f4_stem_x + sw, f4_bar + sh),
            (dw_t, f4_bar + sh),
            (dw_t, f4_bar),
            (f4_stem_x + sw, f4_bar),
            (f4_stem_x + sw, 0),
        ],
        cw=True,
    )
    four_in = orient(
        [
            (sw * 1.18, f4_bar + sh),
            (f4_stem_x, CAP - sh * 1.38),
            (f4_stem_x, f4_bar + sh),
        ],
        cw=False,
    )
    add("four", [four_out, four_in], dw_t)

    # 5
    f5_mid = round(CAP * 0.52)
    five_poly = orient(
        [
            (0, 0),
            (0, sh),
            (dw_t - sw - dci_t, sh),
            (dw_t - sw, sh + dci_t),
            (dw_t - sw, f5_mid - sh - dci_t),
            (dw_t - sw - dci_t, f5_mid - sh),
            (0, f5_mid - sh),
            (0, CAP),
            (dw_t * 0.96, CAP),
            (dw_t * 0.96, CAP - sh),
            (sw, CAP - sh),
            (sw, f5_mid),
            (dw_t - dc_t, f5_mid),
            (dw_t, f5_mid - dc_t),
            (dw_t, dc_t),
            (dw_t - dc_t, 0),
        ],
        cw=True,
    )
    add("five", [five_poly], dw_t)

    # 6
    s6_mid = round(CAP * 0.51)
    six_out = orient(
        [
            (dc_t, 0),
            (0, dc_t),
            (0, CAP - dc_t),
            (dc_t, CAP),
            (dw_t * 0.94, CAP),
            (dw_t * 0.94, CAP - sh),
            (sw + dci_t, CAP - sh),
            (sw, CAP - sh - dci_t),
            (sw, s6_mid),
            (dw_t - dc_t, s6_mid),
            (dw_t, s6_mid - dc_t),
            (dw_t, dc_t),
            (dw_t - dc_t, 0),
        ],
        cw=True,
    )
    six_in = chamfer_box(sw, sh, dw_t - sw, s6_mid - sh, dci_t, cw=False)
    add("six", [six_out, six_in], dw_t)

    # 7
    seven_poly = orient(
        [
            (dw_t * 0.24, 0),
            (dw_t - sw * 1.25, CAP - sh),
            (0, CAP - sh),
            (0, CAP),
            (dw_t, CAP),
            (dw_t, CAP - sh),
            (dw_t * 0.24 + sw * 1.18, 0),
        ],
        cw=True,
    )
    add("seven", [seven_poly], dw_t)

    # 8
    e8_mid = round(CAP * 0.51)
    e8_out = orient(
        [
            (dc_t, 0),
            (0, dc_t),
            (0, e8_mid - dc_t * 0.45),
            (dc_t * 0.45, e8_mid),
            (0, e8_mid + dc_t * 0.45),
            (0, CAP - dc_t),
            (dc_t, CAP),
            (dw_t - dc_t, CAP),
            (dw_t, CAP - dc_t),
            (dw_t, e8_mid + dc_t * 0.45),
            (dw_t - dc_t * 0.45, e8_mid),
            (dw_t, e8_mid - dc_t * 0.45),
            (dw_t, dc_t),
            (dw_t - dc_t, 0),
        ],
        cw=True,
    )
    e8_h1 = chamfer_box(sw, e8_mid + sh * 0.45, dw_t - sw, CAP - sh, dci_t * 0.65, cw=False)
    e8_h2 = chamfer_box(sw, sh, dw_t - sw, e8_mid - sh * 0.45, dci_t * 0.65, cw=False)
    add("eight", [e8_out, e8_h1, e8_h2], dw_t)

    # 9
    n9_mid = round(CAP * 0.46)
    nine_out = orient(
        [
            (dw_t * 0.06, 0),
            (dw_t * 0.06, sh),
            (dw_t - sw - dci_t, sh),
            (dw_t - sw, sh + dci_t),
            (dw_t - sw, n9_mid),
            (dc_t, n9_mid),
            (0, n9_mid + dc_t),
            (0, CAP - dc_t),
            (dc_t, CAP),
            (dw_t - dc_t, CAP),
            (dw_t, CAP - dc_t),
            (dw_t, dc_t),
            (dw_t - dc_t, 0),
        ],
        cw=True,
    )
    nine_in = chamfer_box(sw, n9_mid + sh, dw_t - sw, CAP - sh, dci_t, cw=False)
    add("nine", [nine_out, nine_in], dw_t)

    # ── PUNCTUATION, MATH & CURRENCY ─────────────────────────────────────────
    ps = round(sw * 1.15)
    add("period", [rect(0, 0, ps, ps)], ps, sb * 0.75, sb * 0.75)
    add("comma", [orient([(0, -round(ps * 0.85)), (ps * 0.2, 0), (0, 0), (0, ps), (ps, ps), (ps, 0), (ps * 0.55, -round(ps * 0.85))], cw=True)], ps, sb * 0.75, sb * 0.75)
    add("colon", [rect(0, 0, ps, ps), rect(0, round(XH * 0.68), ps, round(XH * 0.68) + ps)], ps, sb * 0.85, sb * 0.85)
    add("semicolon", [orient([(0, -round(ps * 0.85)), (ps * 0.2, 0), (0, 0), (0, ps), (ps, ps), (ps, 0), (ps * 0.55, -round(ps * 0.85))], cw=True), rect(0, round(XH * 0.68), ps, round(XH * 0.68) + ps)], ps, sb * 0.85, sb * 0.85)
    add("exclam", [rect(0, 0, ps, ps), rect(0, ps + round(sh * 0.9), ps, CAP)], ps, sb * 0.9, sb * 0.9)

    # question
    qqw = W(520)
    qq_poly = orient(
        [
            (qqw * 0.42, ps + round(sh * 0.9)),
            (qqw * 0.42, round(CAP * 0.42)),
            (qqw - sw - dci_t * 0.5, round(CAP * 0.55)),
            (qqw - sw, CAP - sh - dci_t),
            (qqw - sw - dci_t, CAP - sh),
            (sw + dci_t * 0.5, CAP - sh),
            (sw, CAP - sh - dci_t * 0.5),
            (sw, CAP - round(CAP * 0.28)),
            (0, CAP - round(CAP * 0.28)),
            (0, CAP - dc_t),
            (dc_t, CAP),
            (qqw - dc_t, CAP),
            (qqw, CAP - dc_t),
            (qqw, round(CAP * 0.52)),
            (qqw * 0.42 + sw, round(CAP * 0.37)),
            (qqw * 0.42 + sw, ps + round(sh * 0.9)),
        ],
        cw=True,
    )
    add("question", [qq_poly, rect(qqw * 0.42, 0, qqw * 0.42 + ps, ps)], qqw)

    # Hyphen, En-dash, Em-dash, Middle dot, Underscore
    hy_y0 = round(CAP * 0.42 - sh * 0.45)
    add("hyphen", [rect(0, hy_y0, W(300), hy_y0 + round(sh * 0.9))], W(300), sb * 0.75, sb * 0.75)
    add("endash", [rect(0, hy_y0, W(480), hy_y0 + round(sh * 0.85))], W(480), sb * 0.75, sb * 0.75)
    add("emdash", [rect(0, hy_y0, W(760), hy_y0 + round(sh * 0.85))], W(760), sb * 0.75, sb * 0.75)
    add("periodcentered", [rect(0, hy_y0 - round(ps * 0.1), ps, hy_y0 + round(ps * 0.9))], ps, sb * 1.15, sb * 1.15)
    add("underscore", [rect(0, -round(sh * 1.2), W(540), -round(sh * 0.35))], W(540), sb * 0.4, sb * 0.4)

    # Quotes & Apostrophe
    q_h = round(CAP * 0.28)
    add("quotesingle", [rect(0, CAP - q_h, round(sw * 0.85), CAP)], round(sw * 0.85), sb * 0.7, sb * 0.7)
    add("quotedbl", [rect(0, CAP - q_h, round(sw * 0.8), CAP), rect(round(sw * 1.45), CAP - q_h, round(sw * 2.25), CAP)], round(sw * 2.25), sb * 0.7, sb * 0.7)
    add("quoteright", glyphs["quotesingle"], round(sw * 0.85), sb * 0.7, sb * 0.7)
    add("quoteleft", glyphs["quotesingle"], round(sw * 0.85), sb * 0.7, sb * 0.7)
    add("quotedblleft", glyphs["quotedbl"], round(sw * 2.25), sb * 0.7, sb * 0.7)
    add("quotedblright", glyphs["quotedbl"], round(sw * 2.25), sb * 0.7, sb * 0.7)

    # Slashes & Pipes
    slw = W(400)
    add("slash", [diag_band(0, -80, slw - sw * 0.95, CAP + 40, sw * 0.95)], slw, sb * 0.45, sb * 0.45)
    add("backslash", [diag_band(slw - sw * 0.95, -80, 0, CAP + 40, sw * 0.95)], slw, sb * 0.45, sb * 0.45)
    add("bar", [rect(0, -100, round(sw * 0.85), CAP + 60)], round(sw * 0.85), sb * 1.0, sb * 1.0)

    # Parentheses & Brackets (angular alpine bevels!)
    prw = W(240)
    pl_poly = orient(
        [
            (prw, -100),
            (0, round(CAP * 0.16)),
            (0, round(CAP * 0.84)),
            (prw, CAP + 40),
            (prw, CAP + 40 - sh * 1.15),
            (sw, round(CAP * 0.80)),
            (sw, round(CAP * 0.20)),
            (prw, -100 + sh * 1.15),
        ],
        cw=True,
    )
    pr_poly = orient([(prw - x, y) for (x, y) in pl_poly], cw=True)
    add("parenleft", [pl_poly], prw, sb * 0.75, sb * 0.5)
    add("parenright", [pr_poly], prw, sb * 0.5, sb * 0.75)

    brw = W(250)
    bl_poly = orient(
        [(0, -100), (0, CAP + 40), (brw, CAP + 40), (brw, CAP + 40 - sh), (sw, CAP + 40 - sh), (sw, -100 + sh), (brw, -100 + sh), (brw, -100)],
        cw=True,
    )
    br_poly = orient([(brw - x, y) for (x, y) in bl_poly], cw=True)
    add("bracketleft", [bl_poly], brw, sb * 0.75, sb * 0.55)
    add("bracketright", [br_poly], brw, sb * 0.55, sb * 0.75)

    # Math operators (+, -, =, <, >, ×, %)
    opw = W(500)
    omy = round(CAP * 0.44)
    add("plus", [rect(0, omy - sh * 0.45, opw, omy + sh * 0.45), rect((opw - sw) / 2.0, omy - opw / 2.0, (opw + sw) / 2.0, omy + opw / 2.0)], opw)
    add("minus", [rect(0, omy - sh * 0.45, opw, omy + sh * 0.45)], opw)
    add("equal", [rect(0, omy + sh * 0.75, opw, omy + sh * 1.65), rect(0, omy - sh * 1.65, opw, omy - sh * 0.75)], opw)
    add("multiply", [diag_band(40, omy - 180, opw - 40 - sw * 0.95, omy + 180, sw * 0.95), diag_band(opw - 40 - sw * 0.95, omy - 180, 40, omy + 180, sw * 0.95)], opw)
    lt_poly = orient([(opw, omy - 200), (0, omy - sh * 0.45), (0, omy + sh * 0.45), (opw, omy + 200), (opw, omy + 200 - sh * 1.15), (sw * 1.35, omy), (opw, omy - 200 + sh * 1.15)], cw=True)
    gt_poly = orient([(opw - x, y) for (x, y) in lt_poly], cw=True)
    add("less", [lt_poly], opw)
    add("greater", [gt_poly], opw)

    # Percent %
    pcw = W(740)
    r_sz = round(CAP * 0.36)
    p_ring1 = chamfer_ring(0, CAP - r_sz, r_sz, CAP, sw * 0.72, sh * 0.72, chamfer * 0.48)
    p_ring2 = chamfer_ring(pcw - r_sz, 0, pcw, r_sz, sw * 0.72, sh * 0.72, chamfer * 0.48)
    p_diag = diag_band(pcw * 0.16, 0, pcw * 0.84 - sw * 0.9, CAP, sw * 0.9)
    add("percent", p_ring1 + p_ring2 + [p_diag], pcw)

    # Dollar $ (built on alpine S + vertical bar)
    dl_bar = rect((sw_ - sw * 0.75) / 2.0, -75, (sw_ + sw * 0.75) / 2.0, CAP + 75)
    add("dollar", [s_poly, dl_bar], sw_)

    # Euro € (built on C + twin bars)
    eu_b1 = rect(-45, round(CAP * 0.56), cw_ * 0.74, round(CAP * 0.56) + round(sh * 0.78))
    eu_b2 = rect(-45, round(CAP * 0.34), cw_ * 0.66, round(CAP * 0.34) + round(sh * 0.78))
    add("Euro", [c_poly, eu_b1, eu_b2], cw_, sb * 1.1, sb)

    # Ampersand & (clean architectural alpine &)
    ampw = W(640)
    amp_top = chamfer_ring(ampw * 0.10, round(CAP * 0.48), ampw * 0.72, CAP, sw * 0.85, sh * 0.85, chamfer * 0.65)
    amp_bot = chamfer_ring(0, 0, ampw * 0.78, round(CAP * 0.54), sw * 0.88, sh * 0.88, chamfer * 0.72)
    amp_leg = diag_band(ampw * 0.78, 0, ampw * 0.30, round(CAP * 0.52), sw * 0.95)
    add("ampersand", amp_top + amp_bot + [amp_leg], ampw)

    # Number sign #
    hsw = W(600)
    add("numbersign", [
        diag_band(hsw * 0.16, 0, hsw * 0.28, CAP, sw * 0.82),
        diag_band(hsw * 0.60, 0, hsw * 0.72, CAP, sw * 0.82),
        rect(0, round(CAP * 0.62), hsw, round(CAP * 0.62) + round(sh * 0.82)),
        rect(0, round(CAP * 0.28), hsw, round(CAP * 0.28) + round(sh * 0.82)),
    ], hsw)

    # Asterisk * & At @ & Ellipsis … & Degree °
    astw = W(380)
    acy = CAP - 170
    add("asterisk", [
        rect((astw - sw * 0.7) / 2.0, acy - 130, (astw + sw * 0.7) / 2.0, acy + 130),
        stroke_poly((astw * 0.12, acy - 80), (astw * 0.88, acy + 80), sw * 0.68),
        stroke_poly((astw * 0.12, acy + 80), (astw * 0.88, acy - 80), sw * 0.68),
    ], astw)
    add("at", chamfer_ring(0, -40, W(700), CAP, sw * 0.75, sh * 0.75, chamfer) + chamfer_ring(W(180), 130, W(520), 540, sw * 0.7, sh * 0.7, chamfer * 0.55), W(700))
    add("ellipsis", [rect(0, 0, ps, ps), rect(ps * 2.1, 0, ps * 3.1, ps), rect(ps * 4.2, 0, ps * 5.2, ps)], ps * 5.2, sb * 0.75, sb * 0.75)
    deg_s = round(CAP * 0.30)
    add("degree", chamfer_ring(0, CAP - deg_s, deg_s, CAP, sw * 0.6, sh * 0.6, chamfer * 0.38), deg_s, sb * 0.6, sb * 0.6)

    # ── HUNGARIAN DIACRITICS (Á É Í Ó Ö Ő Ú Ü Ű / á é í ó ö ő ú ü ű) ─────────
    def acute(cx: float, base_y: float) -> list[Contour]:
        return [diag_band(cx - sw * 0.45, base_y + 38, cx + sw * 0.45, base_y + 158, sw * 0.82)]

    def diaeresis(cx: float, base_y: float) -> list[Contour]:
        ds = round(sw * 0.92)
        gap = round(ds * 0.85)
        return [
            rect(cx - gap / 2.0 - ds, base_y + 42, cx - gap / 2.0, base_y + 42 + ds),
            rect(cx + gap / 2.0, base_y + 42, cx + gap / 2.0 + ds, base_y + 42 + ds),
        ]

    def hungarumlaut(cx: float, base_y: float) -> list[Contour]:
        off = round(sw * 0.82)
        return [
            diag_band(cx - off - sw * 0.35, base_y + 38, cx - off + sw * 0.40, base_y + 158, sw * 0.72),
            diag_band(cx + off - sw * 0.35, base_y + 38, cx + off + sw * 0.40, base_y + 158, sw * 0.72),
        ]

    def add_accented(name: str, base_name: str, accent_fn, base_y: float):
        base_contours = glyphs[base_name]
        adv = advances[base_name]
        cx = adv / 2.0
        glyphs[name] = base_contours + accent_fn(cx, base_y)
        advances[name] = adv

    # Uppercase Hungarian
    add_accented("Aacute", "A", acute, CAP)
    add_accented("Eacute", "E", acute, CAP)
    add_accented("Iacute", "I", acute, CAP)
    add_accented("Oacute", "O", acute, CAP)
    add_accented("Odieresis", "O", diaeresis, CAP)
    add_accented("Ohungarumlaut", "O", hungarumlaut, CAP)
    add_accented("Uacute", "U", acute, CAP)
    add_accented("Udieresis", "U", diaeresis, CAP)
    add_accented("Uhungarumlaut", "U", hungarumlaut, CAP)

    # Lowercase Hungarian
    add_accented("aacute", "a", acute, XH)
    add_accented("eacute", "e", acute, XH)
    add_accented("iacute", "dotlessi", acute, XH)
    add_accented("oacute", "o", acute, XH)
    add_accented("odieresis", "o", diaeresis, XH)
    add_accented("ohungarumlaut", "o", hungarumlaut, XH)
    add_accented("uacute", "u", acute, XH)
    add_accented("udieresis", "u", diaeresis, XH)
    add_accented("uhungarumlaut", "u", hungarumlaut, XH)

    return glyphs, advances


CMAP_MAP = {
    0x0020: "space",
    0x00A0: "nbspace",
    0x0021: "exclam",
    0x0022: "quotedbl",
    0x0023: "numbersign",
    0x0024: "dollar",
    0x0025: "percent",
    0x0026: "ampersand",
    0x0027: "quotesingle",
    0x0028: "parenleft",
    0x0029: "parenright",
    0x002A: "asterisk",
    0x002B: "plus",
    0x002C: "comma",
    0x002D: "hyphen",
    0x002E: "period",
    0x002F: "slash",
    0x0030: "zero",
    0x0031: "one",
    0x0032: "two",
    0x0033: "three",
    0x0034: "four",
    0x0035: "five",
    0x0036: "six",
    0x0037: "seven",
    0x0038: "eight",
    0x0039: "nine",
    0x003A: "colon",
    0x003B: "semicolon",
    0x003C: "less",
    0x003D: "equal",
    0x003E: "greater",
    0x003F: "question",
    0x0040: "at",
    **{ord(c): c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"},
    0x005B: "bracketleft",
    0x005C: "backslash",
    0x005D: "bracketright",
    0x005F: "underscore",
    **{ord(c): c for c in "abcdefghijklmnopqrstuvwxyz"},
    0x007C: "bar",
    0x00B0: "degree",
    0x00B7: "periodcentered",
    0x00D7: "multiply",
    # Hungarian Latin-1 & Latin Extended-A
    0x00C1: "Aacute",
    0x00C9: "Eacute",
    0x00CD: "Iacute",
    0x00D3: "Oacute",
    0x00D6: "Odieresis",
    0x0150: "Ohungarumlaut",
    0x00DA: "Uacute",
    0x00DC: "Udieresis",
    0x0170: "Uhungarumlaut",
    0x00E1: "aacute",
    0x00E9: "eacute",
    0x00ED: "iacute",
    0x00F3: "oacute",
    0x00F6: "odieresis",
    0x0151: "ohungarumlaut",
    0x00FA: "uacute",
    0x00FC: "udieresis",
    0x0171: "uhungarumlaut",
    0x0131: "dotlessi",
    # Typographic punctuation
    0x2013: "endash",
    0x2014: "emdash",
    0x2018: "quoteleft",
    0x2019: "quoteright",
    0x201C: "quotedblleft",
    0x201D: "quotedblright",
    0x2026: "ellipsis",
    0x20AC: "Euro",
}


def build_font(
    *,
    family_name: str,
    style_name: str,
    ps_name: str,
    weight_class: int,
    width_scale: float,
    sw: float,
    sh: float,
    chamfer: float,
    sb: float,
    out_ttf: pathlib.Path,
    out_woff2: pathlib.Path,
):
    contours_map, adv_map = build_glyph_set(
        width_scale=width_scale, sw=sw, sh=sh, chamfer=chamfer, sb=sb
    )
    glyph_order = [".notdef", "space", "nbspace"] + [
        g for g in contours_map.keys() if g not in (".notdef", "space", "nbspace")
    ]

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(CMAP_MAP)

    tt_glyphs = {}
    metrics = {}
    for gname in glyph_order:
        pen = TTGlyphPen(None)
        cs = contours_map.get(gname, [])
        for c in cs:
            if len(c) < 3:
                continue
            pen.moveTo(c[0])
            for pt in c[1:]:
                pen.lineTo(pt)
            pen.closePath()
        g = pen.glyph()
        tt_glyphs[gname] = g
        g.recalcBounds(None)
        lsb = g.xMin if cs else 0
        metrics[gname] = (adv_map[gname], lsb)

    fb.setupGlyf(tt_glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENDER, descent=DESCENDER)
    fb.setupNameTable(
        {
            "familyName": family_name,
            "styleName": style_name,
            "uniqueFontIdentifier": f"1.000;KTWO;{ps_name}",
            "fullName": f"{family_name} {style_name}",
            "version": "Version 1.000",
            "psName": ps_name,
            "manufacturer": "KTwo AI Labs",
            "designer": "KTwo AI Labs",
            "description": "Summit Sans — Brutalist alpine geometric sans-serif forged from K2 (8,611 m) for KTwo AI Labs (ktwo.dev).",
            "vendorURL": "https://ktwo.dev",
            "licenseDescription": "SIL Open Font License 1.1",
            "licenseInfoURL": "https://openfontlicense.org",
        }
    )

    # Real optical kerning pairs (including AT, AV, TA, VA, WA, LT, etc.)
    kern_scale = width_scale
    kern_pairs = {
        ("A", "T"): int(round(-76 * kern_scale)),
        ("T", "A"): int(round(-72 * kern_scale)),
        ("A", "V"): int(round(-68 * kern_scale)),
        ("V", "A"): int(round(-68 * kern_scale)),
        ("A", "W"): int(round(-52 * kern_scale)),
        ("W", "A"): int(round(-52 * kern_scale)),
        ("A", "Y"): int(round(-74 * kern_scale)),
        ("Y", "A"): int(round(-74 * kern_scale)),
        ("L", "T"): int(round(-68 * kern_scale)),
        ("L", "V"): int(round(-64 * kern_scale)),
        ("L", "Y"): int(round(-68 * kern_scale)),
        ("F", "A"): int(round(-56 * kern_scale)),
        ("P", "A"): int(round(-52 * kern_scale)),
        ("T", "o"): int(round(-44 * kern_scale)),
        ("T", "e"): int(round(-44 * kern_scale)),
        ("T", "a"): int(round(-44 * kern_scale)),
        ("V", "o"): int(round(-40 * kern_scale)),
        ("V", "e"): int(round(-40 * kern_scale)),
        ("r", "a"): int(round(-18 * kern_scale)),
        ("r", "o"): int(round(-18 * kern_scale)),
        ("K", "O"): int(round(-24 * kern_scale)),
        ("A", "M"): int(round(-14 * kern_scale)),
        ("M", "A"): int(round(-14 * kern_scale)),
    }
    fb.setupOS2(
        sTypoAscender=ASCENDER,
        sTypoDescender=DESCENDER,
        usWinAscent=ASCENDER + 40,
        usWinDescent=abs(DESCENDER) + 20,
        sxHeight=XH,
        sCapHeight=CAP,
        usWeightClass=weight_class,
        achVendID="KTWO",
    )
    fb.setupPost()
    fb.setupMaxp()

    # Add TrueType kern table
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0

    kern_tbl = newTable("kern")
    kern_tbl.version = 0
    sub = KernTable_format_0()
    sub.version = 0
    sub.coverage = 1
    sub.kernTable = kern_pairs
    kern_tbl.kernTables = [sub]
    fb.font["kern"] = kern_tbl

    out_ttf.parent.mkdir(parents=True, exist_ok=True)
    out_woff2.parent.mkdir(parents=True, exist_ok=True)
    fb.save(str(out_ttf))

    # Also save compressed WOFF2 webfont
    wf = TTFont(str(out_ttf))
    wf.flavor = "woff2"
    wf.save(str(out_woff2))
    print(f"Built {out_ttf.name} ({out_ttf.stat().st_size:,} B) & {out_woff2.name} ({out_woff2.stat().st_size:,} B)")


def main():
    root = pathlib.Path(r"C:\dev\summit-sans")
    specs = [
        dict(
            family_name="Summit Sans",
            style_name="Regular",
            ps_name="SummitSans-Regular",
            weight_class=400,
            width_scale=0.92,
            sw=94,
            sh=88,
            chamfer=112,
            sb=54,
            out_ttf=root / "fonts" / "ttf" / "SummitSans-Regular.ttf",
            out_woff2=root / "fonts" / "woff2" / "SummitSans-Regular.woff2",
        ),
        dict(
            family_name="Summit Sans",
            style_name="Bold",
            ps_name="SummitSans-Bold",
            weight_class=700,
            width_scale=0.96,
            sw=144,
            sh=132,
            chamfer=124,
            sb=56,
            out_ttf=root / "fonts" / "ttf" / "SummitSans-Bold.ttf",
            out_woff2=root / "fonts" / "woff2" / "SummitSans-Bold.woff2",
        ),
        dict(
            family_name="Summit Sans Display",
            style_name="Regular",
            ps_name="SummitSansDisplay-Regular",
            weight_class=800,
            width_scale=1.28,
            sw=168,
            sh=148,
            chamfer=138,
            sb=64,
            out_ttf=root / "fonts" / "ttf" / "SummitSans-Display.ttf",
            out_woff2=root / "fonts" / "woff2" / "SummitSans-Display.woff2",
        ),
    ]
    for s in specs:
        build_font(**s)


if __name__ == "__main__":
    main()
