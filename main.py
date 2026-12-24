#!/usr/bin/env python3
"""One Image: Dog Pretending It Never Touched the Sofa Cushion.

Pure-stdlib renderer: draws the whole cartoon scene with a small scanline
rasteriser at 2x supersampling, box-downsamples to 1024x1024 and writes a
PNG with zlib+struct. No third-party packages (the grader is stock Python).
Output defaults to /output/entry.png; ENTRY_OUT overrides it for local tests.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersample factor
CW, CH = W * SS, H * SS
buf = bytearray(CW * CH * 3)


def C(hexstr):
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


# ---------------------------------------------------------------- palette
WALL_TOP, WALL_BOT = C("#f6dfba"), C("#eec99a")
FLOOR, FLOOR_D = C("#a06a3c"), C("#7d4f27")
RUG, RUG_D, RUG_C = C("#b5493f"), C("#8e332c"), C("#f0d9ae")
SOFA, SOFA_L, SOFA_D, SOFA_O = C("#2e7d78"), C("#3f9a93"), C("#1f5a56"), C("#173f3c")
GOLD, GOLD_D, GOLD_L = C("#e3a63d"), C("#bd7c22"), C("#f4c15e")
CREAM, CREAM_D = C("#ffedc4"), C("#f2d79b")
EAR = C("#c98a2e")
INK = C("#5d3814")
NOSE = C("#33231c")
WHITE, FLUFF_SH, FLUFF_LN = C("#ffffff"), C("#d9e2ea"), C("#aebfce")
PINK = C("#f2a18e")
RED = C("#c93b31")


def _px(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i:i + 3] = bytes(col)


def _span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, int(x * SS), int((x + w) * SS) - 1, col)


def ellipse(cx, cy, rx, ry, col, outline=None, ow=5):
    if outline:
        ellipse(cx, cy, rx, ry, outline)
        rx, ry = rx - ow, ry - ow
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)


def poly(pts, col, outline=None, ow=5):
    P = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in P]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(P)):
            x1, y1 = P[i]; x2, y2 = P[(i + 1) % len(P)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), col)
    if outline:
        for i in range(len(pts)):
            line(pts[i], pts[(i + 1) % len(pts)], outline, ow)


def line(a, b, col, w=5):
    (x1, y1), (x2, y2) = a, b
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
    for i in range(n + 1):
        t = i / n
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, col)


def curve(p0, p1, p2, col, w=5):
    prev = None
    for i in range(61):
        t = i / 60
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        if prev:
            line(prev, (x, y), col, w)
        prev = (x, y)


def rot_ellipse(cx, cy, rx, ry, deg, col, outline=None, ow=5):
    a = math.radians(deg)
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                    cy + ex * math.sin(a) + ey * math.cos(a)))
    poly(pts, col, outline, ow)


def rrect(x, y, w, h, r, col, outline=None, ow=5):
    if outline:
        rrect(x, y, w, h, r, outline)
        x, y, w, h, r = x + ow, y + ow, w - 2 * ow, h - 2 * ow, max(2, r - ow)
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)]:
        ellipse(cx, cy, r, r, col)


# ---------------------------------------------------------------- helpers
def fluff(cx, cy, s=1.0, shadow=True):
    """One cloud-like puff of cushion stuffing."""
    blobs = [(-34, 8, 30), (-12, -14, 36), (16, -12, 34), (36, 10, 27),
             (2, 14, 34), (-24, -4, 26), (26, -2, 26)]
    if shadow:
        for dx, dy, r in blobs:
            ellipse(cx + dx * s, cy + (dy + 9) * s, r * s, r * 0.82 * s, FLUFF_SH)
    for dx, dy, r in blobs:
        ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.85 * s, WHITE)
    curve((cx - 26 * s, cy + 12 * s), (cx - 8 * s, cy + 22 * s),
          (cx + 14 * s, cy + 14 * s), FLUFF_LN, max(2, 3.4 * s))
    curve((cx + 4 * s, cy - 16 * s), (cx + 20 * s, cy - 22 * s),
          (cx + 34 * s, cy - 8 * s), FLUFF_LN, max(2, 3 * s))


def feather(cx, cy, deg, s=1.0):
    rot_ellipse(cx, cy, 34 * s, 11 * s, deg, WHITE, FLUFF_LN, 2.5)
    a = math.radians(deg)
    line((cx - 34 * s * math.cos(a), cy - 34 * s * math.sin(a)),
         (cx + 40 * s * math.cos(a), cy + 40 * s * math.sin(a)), FLUFF_LN, 3)


FONT = {
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def text(x, y, s, msg, col):
    for ch in msg:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    rect(x + c * s, y + r * s, s, s, col)
        x += 6 * s


def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col)


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):  # wall gradient
        t = y / 700
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * min(1, t))
                    for i in range(3))
        rect(0, y, W, 1, col)
    rect(0, 688, W, 336, FLOOR)                       # floor
    for i, y in enumerate(range(712, 1024, 52)):      # planks
        rect(0, y, W, 5, FLOOR_D)
        for x in range((i * 173) % 340, 1024, 340):
            rect(x, y, 5, 52, FLOOR_D)
    rect(0, 672, W, 18, C("#fff3da"))                 # skirting
    rect(0, 688, W, 5, C("#c9a06b"))
    # window, left, with curtains and a sunny garden blob
    rrect(58, 62, 236, 300, 14, C("#8a5a33"), C("#5f3c1e"), 7)
    rect(78, 82, 196, 260, C("#bfe3f2"))
    ellipse(226, 140, 34, 34, C("#ffd94d"))
    ellipse(120, 322, 96, 44, C("#7fbf6a"))
    ellipse(248, 330, 80, 38, C("#66a854"))
    rect(170, 82, 10, 260, C("#8a5a33")); rect(78, 204, 196, 10, C("#8a5a33"))
    poly([(58, 52), (128, 52), (112, 372), (66, 372)], C("#c94f43"), INK, 4)
    poly([(294, 52), (224, 52), (240, 372), (286, 372)], C("#c94f43"), INK, 4)
    rect(44, 40, 264, 14, C("#5f3c1e"))
    # crooked picture of a bone, right -- knocked askew by the "accident"
    poly([(742, 84), (962, 118), (936, 286), (716, 252)], C("#fff6e0"), C("#8a5a33"), 12)
    line((790, 196), (872, 164), C("#d9b77c"), 26)
    for cx, cy in [(778, 184), (786, 212), (884, 152), (876, 180)]:
        ellipse(cx, cy, 22, 22, C("#d9b77c"), C("#b28c4e"), 4)
    # floor lamp, far right, shade tilted
    line((972, 700), (972, 392), C("#5f3c1e"), 10)
    ellipse(972, 706, 44, 12, C("#5f3c1e"))
    poly([(916, 396), (1030, 372), (1002, 272), (944, 292)], C("#f4c15e"), INK, 5)
    # rug
    ellipse(512, 902, 472, 116, RUG, RUG_D, 7)
    ellipse(512, 902, 408, 90, RUG_D)
    ellipse(512, 902, 356, 72, RUG)
    for x in range(212, 830, 76):
        star(x, 902, 15, RUG_C)


def sofa():
    ellipse(512, 762, 452, 50, C("#6e4525"))  # soft shadow under the sofa
    # backrest
    rrect(112, 356, 800, 300, 64, SOFA, SOFA_O, 8)
    rrect(146, 386, 344, 238, 44, SOFA_L, SOFA_D, 6)      # left back cushion
    rrect(534, 386, 344, 238, 44, SOFA_L, SOFA_D, 6)      # right back cushion
    for cx in (318, 706):                                  # buttons
        for cy in (452, 548):
            ellipse(cx, cy, 11, 11, SOFA_D)
    # seat base
    rrect(132, 600, 760, 150, 40, SOFA, SOFA_O, 8)
    rrect(196, 584, 300, 96, 34, SOFA_L, SOFA_D, 6)       # left seat cushion (intact)
    # right seat cushion: TORN OPEN, jagged hole, stuffing bursting out
    rrect(528, 584, 300, 96, 34, C("#35857f"), SOFA_D, 6)
    hole = [(580, 612), (636, 596), (676, 620), (724, 600), (762, 632),
            (800, 618), (812, 652), (764, 664), (720, 646), (676, 668),
            (632, 648), (592, 662), (566, 638)]
    poly(hole, C("#123331"))
    fluff(690, 622, 1.15)
    fluff(618, 640, 0.8)
    fluff(766, 636, 0.85)
    poly([(596, 606), (648, 590), (636, 626)], SOFA_L, SOFA_O, 4)   # fabric flap
    poly([(748, 606), (806, 622), (764, 644)], SOFA_L, SOFA_O, 4)
    # arms
    rrect(76, 486, 150, 282, 58, SOFA, SOFA_O, 8)
    rrect(798, 486, 150, 282, 58, SOFA, SOFA_O, 8)
    ellipse(151, 512, 62, 40, SOFA_L, SOFA_D, 5)
    ellipse(873, 512, 62, 40, SOFA_L, SOFA_D, 5)
    for x in (168, 824):                                   # feet
        poly([(x, 756), (x + 34, 756), (x + 26, 796), (x + 8, 796)], C("#5f3c1e"))
    # a second cushion hurled onto the floor, split at the seam
    rot_ellipse(168, 846, 118, 52, -14, SOFA_L, SOFA_O, 7)
    poly([(96, 820), (150, 838), (196, 818), (238, 846), (190, 862),
          (140, 848), (104, 862)], C("#123331"))
    fluff(168, 838, 0.95)
    fluff(96, 884, 0.7)


def dog():
    # ---- tail, curled round the right side, tip wagging (motion arcs)
    curve((640, 820), (800, 860), (846, 748), GOLD_D, 64)
    curve((640, 820), (800, 860), (846, 748), GOLD, 48)
    curve((846, 748), (862, 700), (838, 668), GOLD_L, 34)
    for r in (70, 104):  # wag motion arcs beside the tail tip
        curve((858, 640 - r * 0.35), (896, 668 - r * 0.3), (892, 706), INK, 6)
    # ---- haunches (sitting, knees out)
    rot_ellipse(352, 792, 108, 128, 18, GOLD, INK, 7)
    rot_ellipse(672, 792, 108, 128, -18, GOLD, INK, 7)
    rot_ellipse(352, 800, 66, 92, 18, GOLD_L)
    rot_ellipse(672, 800, 66, 92, -18, GOLD_L)
    # hind paws peeking out at the sides
    for cx, flip in [(300, 1), (724, -1)]:
        ellipse(cx, 918, 72, 34, GOLD, INK, 6)
        for i in (-1, 0, 1):
            line((cx + flip * (18 + i * 22), 896), (cx + flip * (18 + i * 22), 922), INK, 5)
    # ---- body: proud upright chest
    poly([(512, 452), (648, 560), (676, 780), (640, 918), (384, 918),
          (348, 780), (376, 560)], GOLD, INK, 7)
    ellipse(512, 690, 168, 238, GOLD)
    # cream chest bib with zigzag fur edge
    bib = [(512, 500), (596, 580), (566, 620), (606, 676), (562, 716),
           (598, 786), (548, 830), (512, 884), (476, 830), (426, 786),
           (462, 716), (418, 676), (458, 620), (428, 580)]
    poly(bib, CREAM)
    curve((470, 640), (512, 676), (554, 640), CREAM_D, 6)
    curve((462, 742), (512, 782), (562, 742), CREAM_D, 6)
    # ---- front legs, ramrod straight, paws planted primly together
    for x in (440, 528):
        rrect(x, 700, 56, 208, 26, GOLD, INK, 6)
        ellipse(x + 28, 916, 46, 30, GOLD_L, INK, 6)
        for i in (-14, 14):
            line((x + 28 + i, 898), (x + 28 + i, 926), INK, 5)
    # red collar with a gold tag
    poly([(436, 490), (588, 490), (598, 526), (426, 526)], RED, INK, 6)
    ellipse(512, 552, 26, 26, C("#ffd94d"), INK, 5)
    star(512, 552, 13, C("#c9930a"))
    # ---- ears: long floppy retriever ears framing the face
    rot_ellipse(340, 356, 74, 158, 14, EAR, INK, 7)
    rot_ellipse(684, 356, 74, 158, -14, EAR, INK, 7)
    rot_ellipse(348, 380, 42, 116, 14, GOLD_D)
    rot_ellipse(676, 380, 42, 116, -14, GOLD_D)
    curve((330, 300), (316, 400), (338, 486), GOLD_D, 7)
    curve((694, 300), (708, 400), (686, 486), GOLD_D, 7)
    # ---- head, held high
    ellipse(512, 336, 188, 172, GOLD, INK, 8)
    ellipse(512, 300, 158, 128, GOLD_L)
    # soft cheek fur, sweeping down into the ears
    for sx in (-1, 1):
        curve((512 + sx * 150, 392), (512 + sx * 196, 440), (512 + sx * 158, 492),
              GOLD_D, 8)
    # small forehead tuft
    poly([(468, 192), (492, 150), (512, 184), (536, 148), (554, 192),
          (524, 176), (512, 200), (498, 174)], GOLD_L, INK, 5)
    # ---- muzzle
    ellipse(512, 428, 108, 82, CREAM, INK, 6)
    ellipse(512, 398, 74, 50, C("#fff6dd"))
    # nose, with a guilty tuft of fluff stuck on it
    ellipse(512, 392, 44, 32, NOSE)
    ellipse(496, 380, 15, 9, C("#7a5c4d"))
    fluff(556, 366, 0.42)
    line((512, 422), (512, 448), INK, 6)
    # tiny tight "nothing to see here" mouth, pressed shut
    curve((512, 448), (486, 464), (458, 452), INK, 7)
    curve((512, 448), (538, 464), (566, 452), INK, 7)
    # ---- eyes: HUGE, wide, pupils sliding sideways away from the wreckage
    for cx in (428, 596):
        ellipse(cx, 316, 52, 58, WHITE, INK, 7)
        ellipse(cx - 24, 300, 21, 24, NOSE)          # pupil up-and-away
        ellipse(cx - 31, 290, 8, 8, WHITE)           # catchlight
        ellipse(cx - 14, 312, 4, 4, WHITE)
        curve((cx - 52, 292), (cx, 256), (cx + 52, 292), INK, 9)   # upper lid
    # raised innocent eyebrows
    curve((372, 238), (428, 210), (484, 234), GOLD_D, 13)
    curve((540, 234), (596, 210), (652, 238), GOLD_D, 13)
    # blush + freckle dots
    ellipse(392, 414, 34, 18, PINK)
    ellipse(632, 414, 34, 18, PINK)
    for cx, cy in [(452, 430), (470, 444), (572, 430), (554, 444)]:
        ellipse(cx, cy, 4, 4, GOLD_D)
    # fluff stuck on one ear and on top of the head
    fluff(330, 262, 0.5)
    fluff(596, 196, 0.45)


def explosion():
    """Fluff everywhere: mid-air, on the dog, and piled on the rug."""
    # burst rays around the torn seat cushion, right of the dog
    for a in (-58, -34, -12, 12, 36):
        rad = math.radians(a - 90)
        line((752 + 96 * math.cos(rad), 612 + 74 * math.sin(rad)),
             (752 + 150 * math.cos(rad), 612 + 116 * math.sin(rad)), C("#f7c948"), 9)
    # a ripped-open cushion chunk on the rug, front right, guts spilling out
    poly([(742, 856), (846, 822), (922, 868), (906, 940), (792, 956), (728, 916)],
         SOFA_L, SOFA_O, 7)
    poly([(776, 868), (824, 850), (852, 880), (884, 862), (888, 904),
          (836, 916), (800, 896), (770, 908)], C("#123331"))
    fluff(832, 884, 0.9)
    poly([(760, 856), (812, 838), (796, 878)], SOFA, SOFA_O, 4)  # peeled fabric flap
    # airborne puffs
    for cx, cy, s in [(176, 452, 0.85), (262, 560, 0.65), (828, 300, 0.8),
                      (908, 452, 0.95), (884, 596, 0.7), (140, 640, 0.75),
                      (742, 470, 0.6), (300, 300, 0.55), (640, 128, 0.6),
                      (396, 120, 0.5), (120, 180, 0.55)]:
        fluff(cx, cy, s)
    for cx, cy, d, s in [(238, 398, -30, 1.0), (792, 392, 24, 1.1),
                         (866, 690, -18, 0.9), (196, 726, 32, 0.85),
                         (700, 210, -40, 0.9), (330, 640, 14, 0.8)]:
        feather(cx, cy, d, s)
    # piles on the rug, burying the dog's dignity
    for cx, cy, s in [(512, 968, 1.25), (330, 950, 1.1), (688, 952, 1.05),
                      (196, 932, 0.9), (440, 984, 1.0), (612, 986, 1.05)]:
        fluff(cx, cy, s)
    fluff(392, 742, 0.62)   # on the haunch
    fluff(648, 700, 0.55)   # on the chest side
    feather(512, 660, 18, 0.85)  # one feather, centre chest, unnoticed


def speech():
    # bubble top-right, tail pointing at the dog
    poly([(700, 128), (648, 196), (742, 168)], WHITE, INK, 6)
    rrect(640, 36, 348, 118, 52, WHITE, INK, 7)
    poly([(700, 128), (648, 196), (742, 168)], WHITE)
    line((700, 128), (648, 196), INK, 6)
    line((648, 196), (742, 168), INK, 6)
    text(672, 72, 6, "WHO, ME?", INK)
    # halo of innocence above the head
    curve((436, 108), (512, 74), (588, 108), C("#ffd94d"), 12)
    curve((436, 108), (512, 138), (588, 108), C("#f0b429"), 8)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    sofa()
    explosion_back = [(250, 700, 0.8), (790, 712, 0.85)]
    for cx, cy, s in explosion_back:
        fluff(cx, cy, s)
    dog()
    explosion()
    speech()
    # thin warm border to finish the square
    for i in range(6):
        rect(0, i, W, 1, INK); rect(0, H - 1 - i, W, 1, INK)
        rect(i, 0, 1, H, INK); rect(W - 1 - i, 0, 1, H, INK)
    out = os.environ.get("ENTRY_OUT") or (sys.argv[1] if len(sys.argv) > 1
                                          else "/output/entry.png")
    size = write_png(out, downsample())
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
