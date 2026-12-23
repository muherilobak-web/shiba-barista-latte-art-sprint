#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint - deterministic Pillow illustration.

A focused Shiba Inu barista in a burgundy apron carefully pours steamed
milk from a steel pitcher into a big ceramic cup, finishing a heart
rosetta. Flat vector-style shapes, drawn supersampled then downscaled
to exactly 1024x1024 for clean anti-aliased edges. No network, no fonts.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 2                      # supersample factor
W = H = 1024
OUT = os.path.join(os.environ.get("OUTPUT_DIR", "/output"), "entry.png")

# palette
INK = (62, 36, 24)          # warm dark-brown outline
TEAL_D = (23, 63, 58)
TEAL = (38, 102, 90)
TEAL_L = (74, 143, 124)
CREAM = (255, 243, 214)
CREAM_D = (246, 220, 172)
ORANGE = (232, 126, 46)
ORANGE_D = (196, 92, 30)
ORANGE_L = (247, 165, 84)
MUZZLE = (255, 238, 205)
PINK = (244, 150, 140)
BURG = (122, 42, 52)
BURG_D = (92, 30, 40)
WOOD = (146, 90, 48)
WOOD_D = (112, 64, 34)
WOOD_L = (182, 122, 70)
STEEL = (205, 216, 222)
STEEL_D = (140, 158, 168)
STEEL_L = (240, 247, 250)
COFFEE = (122, 66, 32)
COFFEE_D = (92, 46, 22)
MILK = (255, 250, 238)
RED = (205, 64, 52)
GOLD = (250, 190, 80)


def s(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(seq):
    return [(s(x), s(y)) for x, y in seq]


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def curve(d, seq, fill, width):
    # stamp circles along the path: smooth thick strokes at any point count
    r = width / 2
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i / steps
            y = y0 + (y1 - y0) * i / steps
            d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def poly(d, seq, fill, outline=INK, width=7):
    d.polygon(pts(seq), fill=fill)
    if outline:
        d.line(pts(seq + [seq[0]]), fill=outline, width=s(width), joint="curve")


def ell(d, x0, y0, x1, y1, fill, outline=INK, width=7):
    d.ellipse(box(x0, y0, x1, y1), fill=fill,
              outline=outline, width=s(width) if outline else 1)


def heart(cx, cy, w, h):
    """Parametric heart outline points."""
    out = []
    for i in range(81):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        out.append((cx + x * w / 34.0, cy - y * h / 34.0))
    return out


def rot_ell_pts(cx, cy, rx, ry, angle_deg, n=56):
    """Points of a rotated ellipse (for the tilted pitcher rim / milk)."""
    a = math.radians(angle_deg)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * math.cos(a) - y * math.sin(a),
                    cy + x * math.sin(a) + y * math.cos(a)))
    return out


def tapered_curve(d, seq, w0, w1, fill):
    """Stamp circles along seq, width easing from w0 to w1 (tail, stream)."""
    total = len(seq) - 1
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(seq, seq[1:])):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for j in range(steps + 1):
            t = (i + j / steps) / total
            r = (w0 + (w1 - w0) * t) / 2
            x = x0 + (x1 - x0) * j / steps
            y = y0 + (y1 - y0) * j / steps
            d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def band_poly(seq, w0, w1):
    """Tapered polygon around a centreline: a pour stream, wide to narrow."""
    left, right = [], []
    total = len(seq) - 1
    for i, (x, y) in enumerate(seq):
        xa, ya = seq[max(0, i - 1)]
        xb, yb = seq[min(total, i + 1)]
        dx, dy = xb - xa, yb - ya
        norm = math.hypot(dx, dy) or 1
        r = (w0 + (w1 - w0) * i / total) / 2
        left.append((x - dy / norm * r, y + dx / norm * r))
        right.append((x + dy / norm * r, y - dx / norm * r))
    return left + right[::-1]


def heart_pts(cx, notch_y, w, h):
    """Symmetric latte heart: two round lobes, deep notch, one firm tip."""
    tip = (cx, notch_y + h)
    left = (bez((cx, notch_y), (cx - 0.16 * w, notch_y - 0.42 * h),
                (cx - 0.42 * w, notch_y - 0.40 * h),
                (cx - 0.50 * w, notch_y - 0.05 * h))
            + bez((cx - 0.50 * w, notch_y - 0.05 * h),
                  (cx - 0.52 * w, notch_y + 0.38 * h),
                  (cx - 0.22 * w, notch_y + 0.72 * h), tip))
    right = [(2 * cx - x, y) for x, y in reversed(left)]
    return left + right


def paste_clipped(img, mask_seq, painter):
    """Paint on a layer, clip it to mask_seq, composite onto img."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    painter(ImageDraw.Draw(layer, "RGBA"))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts(mask_seq), fill=255)
    layer.putalpha(ImageChops.multiply(layer.split()[3], mask))
    img.paste(layer, (0, 0), layer)


def leaf(d, cx, cy, length, width, angle_deg, fill):
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    left, right = [], []
    for i in range(21):
        t = i / 20
        bulge = math.sin(math.pi * t) * width
        px, py = cx + ux * length * (t - 0.5), cy + uy * length * (t - 0.5)
        left.append((px + vx * bulge, py + vy * bulge))
        right.append((px - vx * bulge, py - vy * bulge))
    d.polygon(pts(left + right[::-1]), fill=fill)


def draw():
    img = Image.new("RGB", (s(W), s(H)), TEAL_D)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- cafe wall: vertical gradient + warm halo arch behind the dog
    for y in range(H):
        t = y / H
        col = tuple(int(TEAL_D[i] + (TEAL[i] - TEAL_D[i]) * t) for i in range(3))
        d.line([(0, s(y)), (s(W), s(y))], fill=col, width=s(1) + 1)
    ell(d, 92, 52, 812, 772, (247, 227, 184), outline=None)          # halo
    ell(d, 92, 52, 812, 772, None, outline=(255, 240, 200, 90), width=4)
    # wall tiles hint (subtle arcs on the halo)
    for r in (300, 250, 200):
        d.arc(box(452 - r, 412 - r, 452 + r, 412 + r), 200, 340,
              fill=(238, 208, 150), width=s(3))

    # hanging Edison bulbs
    for x, drop in ((896, 118),):
        d.line(pts([(x, 0), (x, drop)]), fill=INK, width=s(5))
        ell(d, x - 46, drop - 8, x + 46, drop + 84, (255, 214, 130, 70), outline=None)
        ell(d, x - 26, drop, x + 26, drop + 58, (255, 222, 150), width=5)
        # a coffee bean glowing inside the bulb, not a stray letter
        ell(d, x - 11, drop + 13, x + 11, drop + 45, (166, 94, 44), width=4)
        curve(d, bez((x, drop + 16), (x - 7, drop + 26), (x + 7, drop + 33),
                     (x, drop + 42)), CREAM, 4)
        d.rectangle(box(x - 13, drop - 16, x + 13, drop + 4), fill=INK)

    # shelf with cups, upper right; plant upper left
    d.rounded_rectangle(box(742, 268, 992, 290), radius=s(8), fill=WOOD_D, outline=INK, width=s(5))
    for i, cx in enumerate((792, 862, 932)):
        col = (CREAM, (240, 150, 130), (150, 205, 190))[i]
        poly(d, [(cx - 26, 226), (cx + 26, 226), (cx + 19, 268), (cx - 19, 268)], col, width=5)
        d.arc(box(cx + 14, 232, cx + 44, 260), -70, 80, fill=INK, width=s(5))
    d.rounded_rectangle(box(52, 300, 196, 322), radius=s(8), fill=WOOD_D, outline=INK, width=s(5))
    poly(d, [(92, 262), (156, 262), (146, 302), (102, 302)], (196, 92, 60), width=5)
    for ang in (-55, -25, 0, 28, 55):
        leaf(d, 124 + 34 * math.sin(math.radians(ang)), 232 - 8 * abs(ang) / 3,
             78, 15, -90 + ang, (70, 150, 96))

    # ---- curled Shiba tail: one tapering crescent curling in on itself,
    # cream tip at the end of the curl (no concentric bullseye rings)
    tail = (bez((322, 742), (196, 748), (132, 676), (148, 600))
            + bez((148, 600), (160, 542), (232, 522), (282, 556))
            + bez((282, 556), (322, 584), (314, 646), (262, 668))
            + bez((262, 668), (226, 682), (196, 664), (198, 632)))
    tapered_curve(d, tail, 76, 48, INK)
    tapered_curve(d, tail, 62, 34, ORANGE)
    tapered_curve(d, tail[-20:], 42, 29, MUZZLE)

    # ---- body: cream shirt, then burgundy apron
    body = (bez((268, 838), (252, 640), (300, 540), (392, 512))
            + bez((392, 512), (470, 492), (556, 512), (610, 560))
            + bez((610, 560), (668, 640), (664, 760), (656, 838)))
    poly(d, body, CREAM, width=8)
    apron = (bez((330, 838), (322, 680), (344, 586), (398, 556))
             + [(536, 556)] + bez((536, 556), (592, 592), (606, 700), (600, 838)))
    poly(d, apron, BURG, width=7)
    # apron shading + stitching + pocket with paw print
    poly(d, [(540, 566), (592, 600), (604, 700), (600, 838), (556, 838),
             (552, 680)], BURG_D, outline=None)
    curve(d, bez((356, 820), (350, 690), (366, 606), (408, 578)), (255, 220, 190), 3)
    d.rounded_rectangle(box(372, 700, 496, 796), radius=s(14), fill=BURG_D,
                        outline=(255, 220, 190), width=s(4))
    ell(d, 410, 746, 458, 784, CREAM, outline=None)
    for tx, ty in ((404, 732), (426, 724), (450, 724), (468, 734)):
        ell(d, tx - 10, ty - 13, tx + 10, ty + 13, CREAM, outline=None)
    # apron neck strap + red neckerchief knot
    curve(d, bez((398, 560), (420, 516), (512, 516), (536, 560)), BURG_D, 13)
    poly(d, [(420, 512), (516, 512), (468, 574)], RED, width=6)
    ell(d, 448, 500, 490, 540, RED, width=6)

    # ---- ears (behind head): shorter, wide-based Shiba triangles
    poly(d, [(282, 302), (298, 170), (324, 118), (356, 112), (450, 212),
             (426, 302)], ORANGE, width=8)
    poly(d, [(478, 302), (456, 212), (550, 112), (582, 118), (608, 170),
             (624, 302)], ORANGE, width=8)
    poly(d, [(324, 118), (356, 112), (392, 164), (348, 178)], ORANGE_D, outline=None)
    poly(d, [(550, 112), (582, 118), (560, 178), (516, 164)], ORANGE_D, outline=None)
    poly(d, [(342, 192), (356, 140), (398, 186)], PINK, width=5)
    poly(d, [(508, 186), (550, 140), (564, 192)], PINK, width=5)

    # ---- head: fluffy-cheeked Shiba
    head = (bez((452, 168), (330, 168), (262, 248), (268, 356))
            + bez((268, 356), (240, 380), (252, 424), (292, 440))
            + bez((292, 440), (286, 500), (340, 540), (400, 534))
            + bez((400, 534), (430, 562), (486, 562), (514, 534))
            + bez((514, 534), (578, 542), (632, 498), (622, 438))
            + bez((622, 438), (662, 420), (672, 376), (646, 352))
            + bez((646, 352), (652, 246), (578, 168), (452, 168)))
    poly(d, head, ORANGE, width=9)
    # forehead blaze + cheek shading
    ell(d, 270, 330, 372, 478, ORANGE_L, outline=None)
    ell(d, 544, 330, 646, 478, ORANGE_L, outline=None)
    # cream muzzle mask
    muzzle = (bez((452, 356), (372, 356), (322, 410), (334, 466))
              + bez((334, 466), (344, 528), (398, 552), (452, 552))
              + bez((452, 552), (510, 552), (566, 526), (574, 464))
              + bez((574, 464), (584, 408), (534, 356), (452, 356)))
    poly(d, muzzle, MUZZLE, outline=None)
    # white brow dots (classic Shiba markings), kept small and high
    ell(d, 340, 272, 386, 298, MUZZLE, outline=None)
    ell(d, 520, 272, 566, 298, MUZZLE, outline=None)

    # focused eyes: pupils pushed right-and-down, locked on the pour,
    # upper lids lowered over the top of each eye
    for ex in (368, 540):
        ell(d, ex - 33, 338, ex + 33, 402, (255, 250, 240), outline=None)
        ell(d, ex - 9, 356, ex + 37, 402, (122, 64, 30), outline=None)
        ell(d, ex + 1, 364, ex + 33, 396, (40, 24, 18), outline=None)
        ell(d, ex + 8, 368, ex + 20, 380, (255, 255, 255), outline=None)
        ell(d, ex + 22, 386, ex + 31, 395, (255, 255, 255, 200), outline=None)
        lid = ([(ex + 33 * math.cos(math.radians(a)),
                 370 + 32 * math.sin(math.radians(a)))
                for a in range(180, 361, 10)]
               + bez((ex + 33, 356), (ex + 12, 366), (ex - 12, 366),
                     (ex - 33, 356)))
        poly(d, lid, ORANGE, outline=None)
        curve(d, bez((ex - 33, 356), (ex - 12, 366), (ex + 12, 366),
                     (ex + 33, 356)), INK, 8)
        d.arc(box(ex - 33, 338, ex + 33, 402), 15, 165, fill=INK, width=s(6))
    # determined brows, inner ends dropped toward the middle
    curve(d, bez((318, 298), (350, 306), (380, 314), (404, 324)), INK, 11)
    curve(d, bez((588, 298), (556, 306), (526, 314), (502, 324)), INK, 11)
    # nose + tiny determined mouth + tongue tip
    poly(d, [(420, 438), (486, 438), (474, 478), (453, 490), (432, 478)], (52, 32, 28), width=5)
    ell(d, 434, 444, 458, 458, (255, 255, 255, 170), outline=None)
    curve(d, [(453, 490), (453, 508)], INK, 6)
    curve(d, bez((453, 508), (436, 524), (414, 522), (404, 508)), INK, 6)
    curve(d, bez((453, 508), (470, 524), (492, 522), (502, 508)), INK, 6)
    poly(d, [(478, 514), (506, 512), (500, 542), (484, 540)], PINK, width=4)
    # blush
    ell(d, 300, 440, 368, 478, (244, 150, 130, 130), outline=None)
    ell(d, 548, 440, 616, 478, (244, 150, 130, 130), outline=None)
    # sweat drop of concentration (the joke: this pour matters)
    drop = bez((664, 238), (692, 282), (696, 306), (678, 322)) + \
        bez((678, 322), (658, 330), (642, 314), (648, 292)) + \
        bez((648, 292), (652, 272), (658, 254), (664, 238))
    poly(d, drop, (140, 205, 235), width=5)
    ell(d, 656, 292, 670, 312, (255, 255, 255, 190), outline=None)

    # ---- counter
    d.rectangle(box(0, 800, 1024, 1024), fill=WOOD)
    d.rectangle(box(0, 800, 1024, 838), fill=WOOD_L)
    d.line(pts([(0, 800), (1024, 800)]), fill=INK, width=s(8))
    d.line(pts([(0, 838), (1024, 838)]), fill=WOOD_D, width=s(4))
    for y in (884, 936, 984):
        curve(d, [(0, y), (260, y - 6), (560, y + 5), (1024, y - 4)], WOOD_D, 4)
    # coffee beans scattered on the counter
    for bx, by, ang in ((150, 878, 25), (212, 912, -30), (112, 940, 60), (952, 956, 15)):
        leaf(d, bx, by, 44, 15, ang, COFFEE_D)
        a = math.radians(ang)
        curve(d, [(bx - 16 * math.cos(a), by - 16 * math.sin(a)),
                  (bx, by + 4), (bx + 16 * math.cos(a), by + 16 * math.sin(a))],
              (60, 34, 18), 4)

    # ---- left arm: tapered and curved,
    # paw resting on the counter steadying the moment
    arm_l = (bez((332, 606), (282, 676), (266, 742), (282, 800))
             + bez((282, 800), (314, 822), (358, 816), (372, 788))
             + bez((372, 788), (366, 712), (372, 648), (400, 600))
             + bez((400, 600), (376, 590), (352, 594), (332, 606)))
    poly(d, arm_l, ORANGE, width=8)
    ell(d, 262, 774, 392, 848, MUZZLE, width=7)
    for tx in (302, 336, 366):
        curve(d, [(tx, 810), (tx - 2, 834)], INK, 5)

    # ---- right forearm: one tapered limb rooted wide at the shoulder,
    # rising diagonally behind the pitcher and narrowing to a wrist
    # that emerges inside the handle loop and runs INTO the paw, so
    # shoulder -> forearm -> wrist -> paw is one connected limb and
    # the wrist bends up to meet the raised handle.
    arm_r = (bez((565, 545), (680, 502), (800, 488), (888, 494))
             + bez((888, 494), (916, 508), (918, 544), (894, 564))
             + bez((894, 564), (800, 572), (672, 618), (592, 688))
             + bez((592, 688), (548, 648), (540, 584), (565, 545)))
    poly(d, arm_r, ORANGE, width=8)

    # ---- steel milk pitcher, whole and tapered, tilted a clear ~28
    # degrees toward the cup: spout dipped low on the left, base edge
    # slanted up to the right, handle raised. The handle is one
    # continuous loop whose two ends run INTO the pitcher wall (drawn
    # first, the body covers the embedded ends), so the visible arcs
    # above and below the paw join the wall.
    handle = (bez((834, 472), (898, 446), (934, 476), (932, 520))
              + bez((932, 520), (930, 564), (890, 590), (828, 582)))
    curve(d, handle, INK, 36)
    curve(d, handle, STEEL_D, 24)
    curve(d, bez((876, 460), (916, 472), (930, 494), (930, 518)),
          STEEL_L, 6)
    spout_tip = (650, 544)
    pitcher = (bez(spout_tip, (678, 566), (700, 606), (724, 638))
               + bez((724, 638), (766, 632), (812, 612), (842, 588))
               + bez((842, 588), (858, 540), (862, 492), (856, 448))
               + bez((856, 448), (795, 485), (715, 518), spout_tip))
    poly(d, pitcher, STEEL, width=8)

    def pitcher_shade(ld):
        poly(ld, [(800, 462), (858, 446), (862, 540), (842, 590),
                  (800, 612), (792, 530)], (168, 186, 196), outline=None)
    paste_clipped(img, pitcher, pitcher_shade)
    curve(d, bez((692, 566), (706, 596), (720, 618), (736, 630)),
          (255, 255, 255, 190), 9)
    # open rim slanted with the 28-degree tilt; the milk surface is an
    # ellipse shifted down-axis toward the spout and cut off by the
    # inner lip, so the milk visibly crowds the low side, spilling
    # into the spout channel drawn below.
    rim = rot_ell_pts(762, 482, 102, 27, -28)
    inner = rot_ell_pts(762, 482, 88, 20, -28)
    poly(d, rim, STEEL_L, outline=None)
    poly(d, inner, STEEL_D, outline=None)

    def milk_surface(ld):
        poly(ld, rot_ell_pts(728, 500, 86, 17, -28), MILK, outline=None)
        poly(ld, rot_ell_pts(706, 509, 46, 8, -28), (255, 255, 255),
             outline=None)
    paste_clipped(img, inner, milk_surface)
    d.line(pts(rim + [rim[0]]), fill=INK, width=s(6), joint="curve")
    d.line(pts(inner + [inner[0]]), fill=INK, width=s(4), joint="curve")
    # spout channel: a milk-filled beak running from the crowded milk
    # surface down to the tip, the lowest point of the rim -- the
    # stream below starts inside this tip, never above it.
    poly(d, [(688, 514), spout_tip, (678, 550), (696, 532)], MILK, width=5)
    curve(d, bez((678, 550), (690, 566), (700, 582), (708, 598)), INK, 5)
    # paw gripping the handle: ONE whole dog paw, a tilted orange oval
    # centred on the handle bar, cream underside and two short toe
    # grooves at its lower edge -- no long fingers. A wrist bridge
    # then merges the paw's left outline into the forearm emerging
    # inside the handle loop, so the grip is one connected limb:
    # forearm -> bent wrist -> paw wrapped round the bar.
    paw = rot_ell_pts(908, 524, 45, 53, -18)
    poly(d, paw, ORANGE, width=7)

    def paw_underside(ld):
        poly(ld, rot_ell_pts(915, 548, 36, 30, -18), MUZZLE, outline=None)
    paste_clipped(img, paw, paw_underside)
    d.line(pts(paw + [paw[0]]), fill=INK, width=s(7), joint="curve")
    wrist = (bez((856, 504), (872, 500), (886, 502), (894, 510))
             + bez((894, 510), (896, 528), (894, 544), (886, 552))
             + bez((886, 552), (874, 556), (864, 556), (856, 552)))
    poly(d, wrist, ORANGE, outline=None)
    curve(d, bez((856, 504), (872, 500), (886, 502), (894, 510)), INK, 6)
    curve(d, bez((886, 552), (874, 556), (864, 556), (856, 552)), INK, 6)
    curve(d, bez((878, 496), (898, 484), (922, 484), (938, 498)),
          ORANGE_D, 6)
    for gx in (898, 922):
        curve(d, bez((gx, 550), (gx - 2, 560), (gx - 3, 566),
                     (gx - 4, 571)), INK, 5)

    # ---- big ceramic cup in the foreground, heart rosetta on top
    # saucer
    ell(d, 472, 896, 926, 982, (240, 246, 244), width=8)
    ell(d, 526, 912, 872, 962, (196, 220, 214), outline=None)
    # handle
    d.arc(box(816, 738, 946, 884), -75, 85, fill=INK, width=s(40))
    d.arc(box(816, 738, 946, 884), -75, 85, fill=(240, 246, 244), width=s(30))
    # cup body (teal ceramic)
    cup = (bez((508, 724), (516, 826), (560, 902), (628, 922))
           + [(772, 922)]
           + bez((772, 922), (840, 902), (882, 826), (890, 724))
           + bez((890, 724), (770, 756), (628, 756), (508, 724)))
    poly(d, cup, TEAL, width=8)

    # cream band that curves with the cup wall and is clipped to the
    # body, so its ends follow the taper instead of floating past it
    def cup_band(ld):
        band = (bez((512, 792), (620, 828), (778, 828), (886, 792))
                + bez((886, 792), (882, 824), (876, 848), (866, 866))
                + bez((866, 866), (770, 896), (628, 896), (532, 866))
                + bez((532, 866), (522, 848), (516, 824), (512, 792)))
        poly(ld, band, CREAM, outline=None)
        curve(ld, bez((524, 806), (628, 840), (770, 840), (874, 806)),
              BURG, 5)
        curve(ld, bez((536, 854), (632, 882), (766, 882), (862, 854)),
              BURG, 5)
    paste_clipped(img, cup, cup_band)
    d.line(pts(cup + [cup[0]]), fill=INK, width=s(8), joint="curve")
    # paw print stamped on the band
    ell(d, 674, 830, 724, 866, BURG, outline=None)
    for tx, ty in ((668, 818), (690, 808), (712, 808), (730, 820)):
        ell(d, tx - 9, ty - 12, tx + 9, ty + 12, BURG, outline=None)
    # two short shine ticks high on the wall, nothing that reads as a drip
    leaf(d, 556, 756, 40, 7, 72, (150, 205, 190))
    leaf(d, 582, 746, 26, 6, 72, (150, 205, 190))
    # rim + coffee surface
    ell(d, 500, 668, 898, 786, (240, 246, 244), width=8)
    ell(d, 526, 682, 872, 772, COFFEE, outline=None)
    ell(d, 526, 682, 872, 772, None, outline=COFFEE_D, width=5)
    # latte art: one big symmetric heart, lobes and tip firm, a smaller
    # caramel heart traced inside it, rosetta leaves clear of its sides
    poly(d, heart_pts(696, 714, 208, 56), MILK, outline=(176, 104, 58),
         width=4)
    poly(d, heart_pts(696, 720, 146, 40), None, outline=(190, 120, 70),
         width=3)

    # ---- the pour: one tapered, gently arcing stream that leaves the
    # exact spout tip and lands in the notch of the heart, with a
    # small splash and ripples where it meets the coffee
    ell(d, 652, 700, 740, 728, None, outline=(255, 250, 238, 170), width=4)
    ell(d, 628, 694, 764, 734, None, outline=(255, 250, 238, 110), width=3)
    stream = bez((656, 542), (650, 612), (666, 676), (694, 712))
    poly(d, band_poly(stream, 7, 13), MILK, outline=None)
    ell(d, 678, 706, 712, 720, MILK, outline=None)
    for dx, dy, r in ((-26, -6, 4), (24, -8, 4), (-13, -15, 3), (15, -17, 3)):
        ell(d, 694 + dx - r, 712 + dy - r, 694 + dx + r, 712 + dy + r,
            MILK, outline=None)
    # sparkles of triumph, clear of the apron and the pour
    for sx, sy, r in ((952, 640, 16), (224, 404, 14)):
        poly(d, [(sx, sy - r), (sx + r * 0.28, sy - r * 0.28), (sx + r, sy),
                 (sx + r * 0.28, sy + r * 0.28), (sx, sy + r),
                 (sx - r * 0.28, sy + r * 0.28), (sx - r, sy),
                 (sx - r * 0.28, sy - r * 0.28)], GOLD, width=4)
    img = img.resize((W, H), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    return img


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img = draw()
    img.save(OUT, "PNG", optimize=True)
    os.chmod(OUT, 0o644)


if __name__ == "__main__":
    main()
