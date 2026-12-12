#!/usr/bin/env python3
"""The fridge at 3 a.m.: the leftovers' secret poker night.

Pure-stdlib PNG renderer (zlib + struct), deterministic, no fonts.
The cheese is cheating: spare aces are tucked behind its back.
"""
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersample, then box-downsample for smooth edges
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


def put(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i:i + 3] = bytes(col)


def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + max(0, x0)) * 3
        px[i:i + len(row)] = row[:max(0, min(CH, x1) - max(0, x0)) * 3]


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < CH:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * (1 - t * t) ** 0.5
        x0, x1 = max(0, int(cx - dx)), min(CW, int(cx + dx) + 1)
        i = (y * CW + x0) * 3
        px[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(pts, col):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0, x1 = max(0, int(nodes[k])), min(CW, int(nodes[k + 1]) + 1)
            i = (y * CW + x0) * 3
            px[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def line(x0, y0, x1, y1, w, col):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
    for s in range(steps + 1):
        t = s / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def outline_ellipse(cx, cy, rx, ry, w, col):
    for a in range(0, 3600):
        import math
        t = a * math.pi / 1800
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), w / 2, col)


# palette
NAVY = C("101a33"); WALL = C("bfe3ea"); WALL2 = C("9fcdd9")
FRAME = C("33566b"); SHELF = C("e8f6f8"); DARK = C("1c2430")
GLOW = C("ffe9a3"); YELLOW = C("ffd23f"); ORANGE = C("f4842c")
GREEN = C("2e9e5b"); DGREEN = C("177245"); RED = C("e23b3b")
WHITE = C("ffffff"); BLUE = C("3a7bd5"); PINK = C("f7a8b8")
BROWN = C("8a5a33"); CREAM = C("fff3d6")


def card(x, y, ang_col, pip):
    # axis-aligned playing card with coloured pip
    rrect(x - 34, y - 48, x + 34, y + 48, 10, DARK)
    rrect(x - 29, y - 43, x + 29, y + 43, 8, WHITE)
    circle(x, y, 13, pip)
    circle(x - 16, y - 26, 6, pip)
    circle(x + 16, y + 26, 6, pip)


def face(cx, cy, mood, eye_dx=26):
    for s in (-1, 1):
        circle(cx + s * eye_dx, cy, 14, DARK)
        circle(cx + s * eye_dx, cy, 11, WHITE)
        circle(cx + s * eye_dx + (4 if mood != "worried" else -4), cy + 2, 6.5, DARK)
    if mood == "smug":      # flat smirk
        line(cx - 16, cy + 34, cx + 20, cy + 28, 7, DARK)
    elif mood == "worried":  # wavy mouth
        line(cx - 18, cy + 36, cx - 6, cy + 28, 7, DARK)
        line(cx - 6, cy + 28, cx + 6, cy + 36, 7, DARK)
        line(cx + 6, cy + 36, cx + 18, cy + 28, 7, DARK)
    elif mood == "shock":   # O mouth
        ellipse(cx, cy + 34, 12, 16, DARK)
    else:                   # grin
        ellipse(cx, cy + 30, 19, 12, DARK)
        ellipse(cx, cy + 24, 19, 9, GREEN if cx > 600 else WHITE)


def draw():
    rect(0, 0, W, H, NAVY)
    # fridge interior + frame
    rrect(46, 30, 978, 994, 42, FRAME)
    rrect(84, 66, 940, 958, 30, WALL)
    # back-wall shading bands (shelves behind)
    rect(84, 300, 940, 316, WALL2)
    rect(84, 958 - 16, 940, 958, WALL2)
    # dim jars on the top shelf, either side of the clock
    for x, col in ((150, PINK), (228, GREEN), (712, ORANGE), (792, RED)):
        rrect(x, 196, x + 62, 300, 12, col)
        rect(x + 6, 178, x + 56, 198, DARK)
        ellipse(x + 20, 232, 8, 26, WHITE)
    # fridge light + glow cone
    poly([(446, 66), (578, 66), (760, 540), (264, 540)], C("f7e7b0"))
    rrect(424, 58, 600, 104, 20, YELLOW)
    circle(512, 96, 26, WHITE)
    # clock showing 3:00
    circle(512, 208, 74, DARK)
    circle(512, 208, 64, WHITE)
    for dx, dy in ((0, -50), (50, 0), (0, 50), (-50, 0)):
        circle(512 + dx, 208 + dy, 6, DARK)
    line(512, 208, 512, 164, 10, DARK)   # minute hand up
    line(512, 208, 556, 208, 12, RED)    # hour hand at 3
    circle(512, 208, 9, DARK)

    # ---- players behind the table ----
    # carrot (top-left): orange body, green top
    for dx, tilt in ((-34, -46), (0, -64), (34, -46)):
        line(300, 402, 300 + dx, 402 + tilt, 22, GREEN)
    poly([(238, 410), (362, 410), (300, 668)], ORANGE)
    line(262, 528, 300, 522, 9, C("c75f16"))
    line(282, 566, 322, 560, 9, C("c75f16"))
    face(300, 452, "shock")
    # pickle (top-right): green capsule
    rrect(646, 352, 782, 660, 66, DGREEN)
    rrect(664, 370, 764, 660, 48, GREEN)
    for x, y in ((692, 584), (738, 620), (742, 540)):
        circle(x, y, 9, C("8fd694"))
    face(714, 452, "grin")

    # ---- poker table ----
    ellipse(512, 716, 396, 196, BROWN)
    ellipse(512, 700, 376, 180, DGREEN)
    ellipse(512, 700, 330, 150, GREEN)
    # cards + chip stacks on the felt
    for x, y, col in ((512, 756, RED), (470, 780, BLUE), (556, 782, YELLOW), (512, 806, RED)):
        for k in range(4):
            ellipse(x, y - k * 10, 36, 12, DARK)
            ellipse(x, y - k * 10 - 3, 36, 12, col)
            ellipse(x, y - k * 9 - 3, 13, 5, WHITE)

    # ---- milk carton (left, worried, sweating) ----
    poly([(122, 560), (158, 492), (234, 492), (270, 560)], BLUE)
    rect(158, 482, 234, 496, DARK)          # gable roof
    rrect(122, 556, 270, 846, 14, WHITE)
    rect(122, 700, 270, 846, BLUE)
    circle(196, 776, 34, WHITE)
    face(196, 626, "worried")
    for x, y in ((112, 596), (282, 580), (100, 660)):          # sweat drops
        poly([(x, y - 20), (x - 11, y + 8), (x + 11, y + 8)], BLUE)
        circle(x, y + 8, 11, BLUE)
    line(262, 700, 330, 664, 20, WHITE)                        # arm to cards
    card(352, 648, WHITE, RED)
    card(398, 676, WHITE, DARK)

    # ---- cheese wedge (right, smug, cheating) ----
    # spare aces tucked behind its back, peeking out on the right
    card(872, 580, WHITE, RED)
    card(904, 640, WHITE, DARK)
    poly([(700, 856), (700, 536), (946, 856)], YELLOW)
    poly([(700, 856), (700, 536), (772, 856)], C("f2b705"))
    for x, y, r in ((846, 800, 22), (776, 806, 18), (726, 612, 14)):
        circle(x, y, r, C("e09f00"))
        circle(x - r // 3, y - r // 3, r // 2, C("f7c948"))
    # sunglasses = smug
    rrect(724, 668, 788, 712, 16, DARK)
    rrect(796, 668, 856, 712, 16, DARK)
    line(788, 686, 796, 686, 10, DARK)
    line(752, 748, 812, 736, 9, DARK)                          # smirk
    line(724, 764, 660, 706, 20, YELLOW)                       # arm to cards
    card(646, 676, WHITE, RED)
    card(604, 646, WHITE, DARK)

    # carrot + pickle arms/cards over the table edge
    line(330, 540, 404, 612, 20, ORANGE)
    card(420, 600, WHITE, RED)
    line(676, 546, 612, 606, 20, GREEN)
    card(596, 596, WHITE, DARK)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        write_png(out)
    except OSError:
        write_png("entry.png")


if __name__ == "__main__":
    main()
