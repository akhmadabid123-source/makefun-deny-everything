"""Deny Everything: a golden retriever, one exploded sofa cushion, no regrets.

Writes one 1024x1024 PNG to /output/entry.png. Standard library only,
no network, no randomness: the same bytes come out on every run. The
cartoon is drawn from vector shapes rasterised at 2x and downsampled.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
INK = (43, 36, 48)
CREAM = (250, 238, 214)
WALL = (246, 226, 190)
FLOOR = (196, 138, 96)
TEAL = (38, 128, 133)
TEAL_D = (27, 99, 105)
TEAL_L = (72, 160, 161)
GOLD = (238, 178, 84)
GOLD_D = (196, 124, 42)
GOLD_L = (247, 196, 106)
CHEST = (253, 232, 190)
FLUFF = (255, 253, 247)
FLUFF_SH = (232, 224, 205)
PINK = (238, 140, 140)
RED = (201, 74, 62)

px = bytearray(W * SS * H * SS * 3)


def put(x, y, c):
    if 0 <= x < W * SS and 0 <= y < H * SS:
        i = (y * W * SS + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * SS), int(y1 * SS)):
        base = y * W * SS * 3
        row = bytes(c) * (int(x1 * SS) - int(x0 * SS))
        px[base + int(x0 * SS) * 3: base + int(x1 * SS) * 3] = row


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H * SS, int(max(ys)) + 1)):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0 = max(0, int(nodes[i])); x1 = min(W * SS, int(nodes[i + 1]) + 1)
            if x1 > x0:
                base = y * W * SS * 3
                px[base + x0 * 3: base + x1 * 3] = bytes(c) * (x1 - x0)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    pts = []
    for i in range(56):
        a = 2 * math.pi * i / 56
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                    cy + ex * math.sin(rot) + ey * math.cos(rot)))
    poly(pts, c)


def capsule(x1, y1, x2, y2, r, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, c)


def line(points, r, c):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], r, c)


def bezier(p0, p1, p2, p3, r, c):
    pts = []
    for i in range(41):
        t = i / 40
        pts.append(tuple((1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * p1[k]
                         + 3 * (1 - t) * t * t * p2[k] + t ** 3 * p3[k] for k in (0, 1)))
    line(pts, r, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


def outlined_ellipse(cx, cy, rx, ry, fill, rot=0.0, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def cloud(cx, cy, s, seed=0):
    """A puff of cushion stuffing: overlapping white lobes, ink outline."""
    lobes = [(-1.0, 0.15, 0.55), (-0.45, -0.35, 0.7), (0.25, -0.45, 0.8),
             (0.85, -0.1, 0.62), (0.45, 0.35, 0.6), (-0.35, 0.4, 0.58), (0.0, 0.05, 0.75)]
    for dx, dy, r in lobes:
        ellipse(cx + dx * s, cy + dy * s, r * s + 4, r * s * 0.82 + 4, INK)
    for dx, dy, r in lobes:
        ellipse(cx + dx * s, cy + dy * s, r * s, r * s * 0.82, FLUFF)
    # soft inner curls
    for dx, dy, r in lobes[1:4]:
        pts = []
        for i in range(17):
            a = math.pi * (0.15 + 0.7 * i / 16)
            pts.append((cx + dx * s + r * s * 0.55 * math.cos(a),
                        cy + dy * s - r * s * 0.3 * math.sin(a)))
        line(pts, 2.2, FLUFF_SH)


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'O': ["01110","10001","10001","10001","10001","10001","01110"],
    'U': ["10001","10001","10001","10001","10001","10001","01110"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    '?': ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    '.': ["00000","00000","00000","00000","00000","00000","00110"],
    ' ': ["00000"] * 7,
}


def text(cx, cy, s, scale, c=INK):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == '1':
                    rect(x + col * scale, cy + row * scale,
                         x + (col + 1) * scale, cy + (row + 1) * scale, c)
        x += 6 * scale


def draw():
    # ---- room ----
    rect(0, 0, W, 800, WALL)
    rect(0, 800, W, H, FLOOR)
    line([(0, 800), (W, 800)], 4, INK)
    for i in range(6):
        line([(0, 845 + i * 36), (W, 830 + i * 36)], 2, (172, 116, 78))
    # crooked picture frame, knocked askew by the blast
    poly([(96, 120), (300, 92), (322, 268), (118, 296)], INK)
    poly([(112, 132), (288, 108), (306, 254), (130, 278)], CREAM)
    ellipse(210, 182, 46, 34, GOLD_L, -0.14)
    poly([(140, 262), (196, 196), (238, 238), (268, 210), (298, 248)], TEAL_L)
    # rug
    outlined_ellipse(512, 928, 430, 66, (172, 74, 66), ow=4)
    outlined_ellipse(512, 928, 372, 50, (201, 96, 78), ow=3)

    # ---- sofa ----
    # back
    rrect(112, 392, 912, 700, 56, INK)
    rrect(122, 402, 902, 692, 48, TEAL)
    # back cushions (left/right intact, centre gone)
    rrect(150, 428, 386, 640, 34, INK)
    rrect(158, 436, 378, 632, 28, TEAL_L)
    rrect(638, 428, 874, 640, 34, INK)
    rrect(646, 436, 866, 632, 28, TEAL_L)
    for cx in (268, 756):
        ellipse(cx, 534, 10, 10, TEAL_D)
    # arms
    rrect(84, 540, 216, 796, 52, INK)
    rrect(94, 550, 206, 788, 44, TEAL_D)
    rrect(808, 540, 940, 796, 52, INK)
    rrect(818, 550, 930, 788, 44, TEAL_D)
    # seat base + intact seat cushions
    rrect(150, 648, 874, 806, 30, INK)
    rrect(158, 656, 866, 798, 24, TEAL)
    rrect(168, 652, 392, 742, 26, INK)
    rrect(176, 660, 384, 734, 20, TEAL_L)
    rrect(632, 652, 856, 742, 26, INK)
    rrect(640, 660, 848, 734, 20, TEAL_L)
    # legs
    rect(170, 800, 202, 852, INK)
    rect(822, 800, 854, 852, INK)

    # ---- exploded centre cushion: jagged burst, torn flaps ----
    burst = []
    for i in range(28):
        a = 2 * math.pi * i / 28
        r = 262 if i % 2 == 0 else 172
        burst.append((512 + r * 1.22 * math.cos(a), 628 + r * 0.66 * math.sin(a)))
    poly([(x, y + 7) for x, y in burst], INK)
    poly(burst, FLUFF)
    # torn teal flaps peeling off the burst
    for pts in ([(356, 576), (248, 598), (296, 702), (404, 678)],
                [(694, 600), (782, 528), (730, 664), (646, 682)],
                [(420, 516), (452, 428), (540, 486), (512, 548)],
                [(606, 522), (596, 436), (668, 500), (640, 560)]):
        poly(pts, INK)
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        poly([(cx + (x - cx) * 0.86, cy + (y - cy) * 0.86) for x, y in pts], TEAL)
    # burst seam stitches, snapped
    for i in range(9):
        a = math.pi * (0.08 + i * 0.105)
        x, y = 512 + 215 * math.cos(a), 636 + 104 * math.sin(a)
        line([(x - 12, y - 8), (x + 12, y + 8)], 3.5, RED)

    # the cushion itself, split open along the front seam, stuffing spilling out
    for pts in ([(512, 726), (330, 700), (300, 792), (500, 812)],
                [(512, 726), (694, 700), (724, 792), (524, 812)]):
        poly(pts, INK)
        cx = sum(q[0] for q in pts) / 4; cy = sum(q[1] for q in pts) / 4
        poly([(cx + (x - cx) * 0.92, cy + (y - cy) * 0.88) for x, y in pts], TEAL_D)
    cloud(512, 756, 58)

    # fluff drifts behind / around the dog
    cloud(232, 478, 44)
    cloud(836, 436, 40)
    cloud(146, 706, 40)
    cloud(890, 714, 42)

    # ---- the dog, planted proudly in the wreckage ----
    # tail, wagging out to the right, fluff on the tip
    bezier((618, 700), (740, 720), (800, 640), (776, 548), 30, INK)
    bezier((618, 700), (740, 720), (800, 640), (776, 548), 22, GOLD)
    cloud(778, 532, 34)
    # haunches
    outlined_ellipse(392, 706, 96, 78, GOLD, 0.25)
    outlined_ellipse(634, 706, 96, 78, GOLD, -0.25)
    # body, upright and regal
    body = [(512, 428), (612, 500), (646, 640), (622, 758), (512, 782),
            (402, 758), (378, 640), (412, 500)]
    poly([(x, y + 6) for x, y in body], INK)
    poly(body, GOLD)
    # cream chest
    chest = [(512, 500), (578, 560), (584, 690), (512, 756), (440, 690), (446, 560)]
    poly(chest, CHEST)
    for i in range(4):
        y = 596 + i * 40
        line([(478, y), (512, y + 22), (546, y)], 4, GOLD_L)
    # front legs, straight as table legs; paws planted in fluff
    for x in (448, 562):
        rrect(x - 40, 636, x + 40, 794, 32, INK)
        rrect(x - 31, 645, x + 31, 788, 26, GOLD)
        outlined_ellipse(x, 798, 54, 26, GOLD_L)
        for dx in (-16, 0, 16):
            line([(x + dx, 784), (x + dx, 804)], 3.5, INK)
    # one paw raised in polite objection ("stop right there")
    bezier((606, 574), (716, 556), (764, 478), (750, 404), 36, INK)
    bezier((606, 574), (716, 556), (764, 478), (750, 404), 27, GOLD)
    outlined_ellipse(750, 372, 50, 56, GOLD_L, 0.12)
    for dx, dy in ((-30, -44), (-10, -56), (12, -56), (32, -42)):
        outlined_ellipse(750 + dx, 372 + dy, 16, 21, GOLD_L, dx / 90)
    outlined_ellipse(750, 388, 21, 16, PINK, 0.1, ow=3)
    for dx, dy in ((-30, -22), (0, -30), (30, -22)):
        ellipse(750 + dx, 372 + dy, 9, 11, PINK)

    # head
    # ears, long and unbothered
    outlined_ellipse(392, 392, 58, 118, GOLD_D, 0.28)
    outlined_ellipse(632, 392, 58, 118, GOLD_D, -0.28)
    outlined_ellipse(400, 404, 34, 88, GOLD, 0.28, ow=3)
    outlined_ellipse(624, 404, 34, 88, GOLD, -0.28, ow=3)
    outlined_ellipse(512, 372, 138, 126, GOLD)
    # muzzle
    outlined_ellipse(512, 446, 82, 58, CHEST)
    outlined_ellipse(512, 414, 34, 24, INK, ow=0)
    ellipse(500, 406, 11, 7, (120, 112, 130), -0.4)
    line([(512, 436), (512, 458)], 5, INK)
    # smug little smirk, off to one side
    bezier((512, 458), (540, 478), (576, 474), (592, 448), 5.5, INK)
    bezier((512, 458), (492, 472), (468, 470), (458, 456), 5.5, INK)
    # eyes: heavy-lidded, glancing away from the evidence
    for cx in (452, 572):
        outlined_ellipse(cx, 352, 27, 30, FLUFF, ow=4)
        ellipse(cx + 12, 358, 12, 14, INK)          # pupils slid sideways
        ellipse(cx + 16, 352, 4, 5, FLUFF)
        # lowered lid = supreme calm
        poly([(cx - 32, 322), (cx + 32, 322), (cx + 32, 344), (cx - 32, 350)], GOLD)
        line([(cx - 32, 348), (cx + 32, 342)], 6, INK)
    # one eyebrow raised in disbelief at the accusation
    bezier((420, 296), (448, 278), (480, 278), (500, 292), 7, INK)
    bezier((534, 306), (560, 298), (590, 300), (606, 312), 7, INK)
    # cheeks
    ellipse(404, 430, 26, 15, PINK)
    ellipse(620, 430, 26, 15, PINK)
    # fluff wig on top of the head + a tuft stuck to one ear
    cloud(512, 238, 52)
    cloud(382, 486, 30)
    # stray fluff in the corner of the mouth (the smoking gun)
    cloud(596, 462, 20)

    cloud(512, 842, 42)

    # ---- fluff everywhere else: air, floor, sofa arms ----
    cloud(150, 300, 40)
    cloud(884, 268, 46)
    cloud(742, 150, 34)
    cloud(252, 796, 46)
    cloud(772, 800, 48)
    cloud(512, 886, 52)
    cloud(120, 880, 48)
    cloud(908, 884, 50)
    cloud(150, 556, 34)
    cloud(876, 548, 34)
    for x, y, r in ((330, 210, 13), (664, 300, 11), (206, 620, 12),
                    (828, 640, 12), (420, 120, 10), (612, 96, 12)):
        cloud(x, y, r)

    # ---- speech bubble: the denial ----
    poly([(588, 196), (668, 118), (612, 108)], INK)
    poly([(592, 188), (660, 124), (614, 116)], FLUFF)
    rrect(540, 28, 988, 142, 34, INK)
    rrect(548, 36, 980, 134, 28, FLUFF)
    text(764, 46, "THIS CUSHION?", 5)
    text(764, 92, "NEVER SEEN IT.", 4.6)


def main():
    draw()
    # downsample 2x -> 1024x1024 with box filter
    raw = bytearray()
    stride = W * SS * 3
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * stride
        r1 = (2 * y + 1) * stride
        for x in range(W):
            i = x * 6
            for k in range(3):
                raw.append((px[r0 + i + k] + px[r0 + i + 3 + k]
                            + px[r1 + i + k] + px[r1 + i + 3 + k]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    assert len(png) <= 1048576, len(png)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(png)
    print(f"entry.png {W}x{H} {len(png)} bytes")


if __name__ == "__main__":
    main()
