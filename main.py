#!/usr/bin/env python3
"""Editorial cartoon: a golden retriever denies everything.

Pure-stdlib deterministic raster drawing. Writes a 1024x1024 PNG to
/output/entry.png (falling back to ./entry.png when /output is absent).
"""
import math
import os
import struct
import zlib

W = H = 1024
INK = (43, 32, 26)
WALL = (246, 231, 200)
WALL_D = (232, 211, 168)
FLOOR = (190, 132, 84)
FLOOR_D = (164, 108, 64)
RUG = (178, 74, 62)
RUG_D = (146, 56, 48)
SOFA = (31, 111, 107)
SOFA_L = (47, 139, 132)
SOFA_D = (22, 82, 80)
GOLD = (232, 163, 61)
GOLD_L = (247, 200, 115)
GOLD_D = (185, 111, 36)
CREAM = (255, 241, 214)
FLUFF = (255, 255, 255)
FLUFF_S = (222, 228, 235)
RED = (198, 52, 52)
PINK = (240, 150, 150)

px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c)


def ellipse_o(cx, cy, rx, ry, c, ink=INK, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, ink)
    ellipse(cx, cy, rx, ry, c)


def rrect(x0, y0, x1, y1, r, c):
    for y in range(int(y0), int(y1) + 1):
        if y < y0 + r:
            dy = y0 + r - y
            inset = r - math.sqrt(max(0, r * r - dy * dy))
        elif y > y1 - r:
            dy = y - (y1 - r)
            inset = r - math.sqrt(max(0, r * r - dy * dy))
        else:
            inset = 0
        span(y, x0 + inset, x1 - inset, c)


def rrect_o(x0, y0, x1, y1, r, c, ink=INK, ow=7):
    rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, ink)
    rrect(x0, y0, x1, y1, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], c)


def poly_o(points, c, ink=INK, ow=7):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    big = []
    for x, y in points:
        d = math.hypot(x - cx, y - cy) or 1
        big.append((x + (x - cx) / d * ow, y + (y - cy) / d * ow))
    poly(big, ink)
    poly(points, c)


def stamp(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def line(points, width, c):
    r = width / 2
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for s in range(steps + 1):
            t = s / steps
            stamp(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    pts = []
    for i in range(41):
        a = math.radians(a0 + (a1 - a0) * i / 40)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    line(pts, width, c)


def fluff(cx, cy, s):
    """One cloud puff of cushion stuffing."""
    for dx, dy, r in ((-0.55, 0.12, 0.42), (0, -0.18, 0.55), (0.55, 0.12, 0.42),
                      (-0.25, 0.28, 0.4), (0.28, 0.28, 0.4)):
        ellipse(cx + dx * s, cy + dy * s, r * s + 4, r * s * 0.82 + 4, (150, 160, 175))
    for dx, dy, r in ((-0.55, 0.12, 0.42), (0, -0.18, 0.55), (0.55, 0.12, 0.42),
                      (-0.25, 0.28, 0.4), (0.28, 0.28, 0.4)):
        ellipse(cx + dx * s, cy + dy * s, r * s, r * s * 0.82, FLUFF)
    ellipse(cx - 0.1 * s, cy + 0.22 * s, 0.34 * s, 0.16 * s, FLUFF_S)


FONT = {
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def text(cx, cy, s, scale, c=INK):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, cy + gy * scale,
                         x + gx * scale + scale - 1, cy + gy * scale + scale - 1, c)
        x += 6 * scale


def draw():
    # Room
    rect(0, 0, W - 1, 800, WALL)
    rect(0, 800, W - 1, H - 1, FLOOR)
    for y in (845, 895, 950):
        rect(0, y, W - 1, y + 5, FLOOR_D)
    rect(0, 788, W - 1, 802, WALL_D)
    ellipse(512, 945, 430, 78, RUG_D)
    ellipse(512, 938, 420, 72, RUG)
    ellipse(512, 938, 330, 50, (190, 92, 76))

    # Crooked picture frame with a paw print
    poly_o([(70, 90), (300, 60), (325, 265), (95, 300)], (120, 78, 44), ow=6)
    poly([(95, 112), (282, 86), (300, 245), (116, 272)], CREAM)
    ellipse(198, 195, 42, 34, GOLD_D)
    for dx, dy in ((-52, -38), (-18, -55), (18, -55), (52, -38)):
        ellipse(198 + dx, 195 + dy, 15, 20, GOLD_D)

    # Sofa
    rrect_o(125, 300, 899, 700, 70, SOFA)
    rrect(165, 335, 475, 610, 55, SOFA_L)
    rrect(549, 335, 859, 610, 55, SOFA_L)
    for x in (250, 390, 634, 774):
        stamp(x, 470, 10, SOFA_D)
    rrect_o(150, 655, 874, 825, 35, SOFA_D)
    rrect_o(190, 620, 470, 745, 32, SOFA_L)          # intact left cushion
    rrect_o(554, 620, 834, 745, 32, SOFA_L)          # intact right cushion
    # Exploded centre: dark torn crater between the cushions
    poly([(400, 640), (470, 605), (540, 645), (620, 605), (660, 680),
          (610, 750), (500, 775), (410, 745), (370, 685)], (24, 52, 52))
    # Torn fabric flaps
    poly_o([(395, 650), (320, 600), (345, 700), (405, 720)], SOFA_L, ow=5)
    poly_o([(640, 650), (720, 595), (700, 705), (632, 722)], SOFA_L, ow=5)
    line([(340, 615), (380, 665), (360, 705)], 5, CREAM)
    line([(700, 612), (668, 668), (688, 700)], 5, CREAM)
    # Arms
    rrect_o(78, 475, 238, 815, 60, SOFA)
    rrect_o(786, 475, 946, 815, 60, SOFA)
    ellipse_o(158, 520, 72, 52, SOFA_L)
    ellipse_o(866, 520, 72, 52, SOFA_L)
    rect(205, 825, 245, 875, INK)
    rect(779, 825, 819, 875, INK)

    # The two torn halves of the exploded cushion, flanking the crater
    poly_o([(215, 605), (395, 590), (360, 640), (410, 665), (355, 700),
            (405, 735), (230, 750), (200, 675)], SOFA_L, ow=6)
    poly_o([(809, 605), (629, 590), (664, 640), (614, 665), (669, 700),
            (619, 735), (794, 750), (824, 675)], SOFA_L, ow=6)
    # Cream stuffing bursting from the jagged tears
    for cx, cy in ((385, 625), (375, 685), (395, 725), (639, 625),
                   (649, 685), (629, 725)):
        fluff(cx, cy, 46)
    # Pale torn lining along the jagged edges
    line([(395, 590), (360, 640), (410, 665), (355, 700), (405, 735)], 10, CREAM)
    line([(629, 590), (664, 640), (614, 665), (669, 700), (619, 735)], 10, CREAM)
    # Exposed springs boinging out of the wreck
    for cx in (300, 724):
        pts = [(cx + 26 * math.sin(i * 1.5), 640 - i * 11) for i in range(9)]
        line(pts, 7, (120, 128, 140))

    # Fluff mound the dog is planted in (behind dog)
    for cx, cy, s in ((300, 735, 95), (410, 700, 110), (620, 700, 110),
                      (730, 735, 95), (512, 675, 120), (215, 790, 80),
                      (815, 790, 80)):
        fluff(cx, cy, s)

    # Tail, wagging out to the right, fluff stuck to it
    line([(640, 760), (760, 800), (845, 760)], 58, INK)
    line([(640, 760), (760, 800), (845, 760)], 42, GOLD)
    fluff(852, 752, 42)

    # Dog body, sitting proudly
    ellipse_o(512, 705, 205, 175, GOLD)              # haunches / body
    ellipse_o(335, 775, 95, 80, GOLD)                # left haunch
    ellipse_o(689, 775, 95, 80, GOLD)                # right haunch
    ellipse(512, 650, 128, 155, GOLD_L)              # chest
    ellipse(512, 665, 92, 125, CREAM)
    # Front legs planted straight down
    rrect_o(428, 650, 492, 845, 28, GOLD)
    rrect_o(532, 650, 596, 845, 28, GOLD)
    ellipse_o(460, 852, 58, 34, GOLD_L)              # paws
    ellipse_o(564, 852, 58, 34, GOLD_L)
    for cx in (460, 564):
        line([(cx - 20, 838), (cx - 20, 862)], 6, INK)
        line([(cx + 20, 838), (cx + 20, 862)], 6, INK)
    # Hind paws splayed
    ellipse_o(300, 855, 72, 36, GOLD_L)
    ellipse_o(724, 855, 72, 36, GOLD_L)

    # Collar
    arc(512, 520, 128, 78, 15, 165, 34, INK)
    arc(512, 520, 128, 78, 15, 165, 22, RED)
    ellipse_o(512, 600, 24, 24, (245, 197, 66), ow=5)

    # Head
    ellipse_o(348, 430, 62, 150, GOLD_D)             # ears
    ellipse_o(676, 430, 62, 150, GOLD_D)
    ellipse(352, 445, 34, 112, (160, 90, 30))
    ellipse(672, 445, 34, 112, (160, 90, 30))
    ellipse_o(512, 395, 188, 168, GOLD)
    ellipse(512, 330, 150, 95, GOLD_L)               # forehead light
    # Cheeks / snout
    ellipse_o(512, 468, 102, 70, CREAM, ow=5)
    ellipse_o(512, 438, 40, 28, (58, 40, 36), ow=4)  # nose
    ellipse(498, 428, 13, 8, (140, 115, 105))
    line([(512, 464), (512, 488)], 7, INK)
    arc(478, 478, 36, 26, 15, 130, 8, INK)           # smug little mouth
    arc(546, 478, 36, 26, 50, 165, 8, INK)
    ellipse(392, 478, 34, 20, PINK)                  # blush
    ellipse(632, 478, 34, 20, PINK)
    # A shred of teal cushion fabric dangling from his mouth corner
    poly_o([(575, 500), (625, 520), (600, 545), (628, 575), (580, 585),
            (565, 540)], SOFA_L, ow=4)

    # Eyes glancing sideways, lids half down: total innocence
    for cx in (440, 584):
        ellipse_o(cx, 372, 36, 40, FLUFF, ow=6)
        ellipse(cx - 15, 378, 15, 19, INK)           # pupils look away (left)
        stamp(cx - 20, 370, 5, FLUFF)
        arc(cx, 360, 40, 34, 180, 360, 13, GOLD_D)   # heavy lid
        arc(cx, 318, 42, 26, 195, 345, 11, INK)      # raised brow
    # A tuft of fluff stuck on his head: the smoking gun
    fluff(585, 238, 58)
    fluff(455, 252, 34)

    # Foreground fluff: drifts on sofa, floor and in the air
    for cx, cy, s in ((245, 715, 52), (780, 715, 52), (345, 880, 58),
                      (680, 880, 58), (512, 915, 72), (165, 915, 62),
                      (865, 915, 62), (115, 815, 46), (915, 815, 46),
                      (285, 955, 52), (740, 955, 52)):
        fluff(cx, cy, s)
    for cx, cy, s in ((255, 380, 34), (790, 330, 40), (880, 430, 30),
                      (170, 540, 28), (700, 210, 26), (350, 170, 24)):
        fluff(cx, cy, s)
    # Fluff stuck to a front paw
    fluff(585, 820, 36)

    # Speech bubble: the denial
    poly_o([(690, 205), (640, 300), (745, 225)], FLUFF, ow=6)
    rrect_o(628, 48, 982, 222, 55, FLUFF)
    text(805, 72, "WHAT", 10)
    text(805, 152, "CUSHION?", 7)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    size = write_png(out)
    print(out, size)


if __name__ == "__main__":
    main()
