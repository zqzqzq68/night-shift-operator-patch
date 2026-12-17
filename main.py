#!/usr/bin/env python3
"""Night Shift Operator: retro-futuristic mission patch.

Pure-stdlib renderer: draws a bold circular mission patch (robot operator,
crescent moon, orbit swoosh, retro sun stripes) and writes a 1024x1024 PNG
to /output/entry.png (falling back to ./entry.png when /output is absent).
"""
import math
import os
import struct
import zlib

W = H = 1024
CX = CY = 512

NAVY = (11, 16, 38)
FIELD = (16, 27, 64)
CREAM = (244, 231, 201)
RED = (214, 64, 48)
ORANGE = (238, 140, 52)
GOLD = (246, 190, 74)
TEAL = (38, 166, 168)
CYAN = (110, 231, 240)
DARK = (8, 12, 30)
STEEL = (58, 74, 110)

px = bytearray(W * H * 3)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(color)


def fill_rect(x0, y0, x1, y1, color):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    for y in range(max(0, int(y0)), min(H, int(y1))):
        i = (y * W + x0) * 3
        px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def fill_circle(cx, cy, r, color):
    for y in range(int(cy - r), int(cy + r) + 1):
        if not 0 <= y < H:
            continue
        dx = math.sqrt(max(0.0, r * r - (y - cy) ** 2))
        x0, x1 = max(0, int(cx - dx)), min(W, int(cx + dx) + 1)
        i = (y * W + x0) * 3
        px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def ring(cx, cy, r_out, r_in, color):
    for y in range(int(cy - r_out), int(cy + r_out) + 1):
        if not 0 <= y < H:
            continue
        dy = y - cy
        dxo = math.sqrt(max(0.0, r_out * r_out - dy * dy))
        spans = [(cx - dxo, cx + dxo)]
        if abs(dy) < r_in:
            dxi = math.sqrt(r_in * r_in - dy * dy)
            spans = [(cx - dxo, cx - dxi), (cx + dxi, cx + dxo)]
        for a, b in spans:
            x0, x1 = max(0, int(a)), min(W, int(b) + 1)
            i = (y * W + x0) * 3
            px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0, x1 = max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)
            j = (y * W + x0) * 3
            px[j:j + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def thick_line(x1, y1, x2, y2, width, color):
    r = width / 2
    vx, vy = x2 - x1, y2 - y1
    length2 = vx * vx + vy * vy or 1
    for y in range(int(min(y1, y2) - r), int(max(y1, y2) + r) + 1):
        for x in range(int(min(x1, x2) - r), int(max(x1, x2) + r) + 1):
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / length2))
            if (x - (x1 + t * vx)) ** 2 + (y - (y1 + t * vy)) ** 2 <= r * r:
                put(x, y, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            qx = max(x0 + r - x, 0, x - (x1 - r))
            qy = max(y0 + r - y, 0, y - (y1 - r))
            if qx * qx + qy * qy <= r * r:
                put(x, y, color)


def star(cx, cy, r, color):
    pts = []
    for i in range(8):
        ang = -math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color)


# 5x7 bitmap glyphs for the lettering used on the patch.
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    " ": ["00000"] * 7,
}


def glyph(ch, cx, cy, scale, color, angle=0.0):
    rows = GLYPHS[ch]
    ca, sa = math.cos(angle), math.sin(angle)
    for gy, row in enumerate(rows):
        for gx, bit in enumerate(row):
            if bit != "1":
                continue
            for oy in range(scale):
                for ox in range(scale):
                    lx = (gx - 2) * scale + ox - scale // 2
                    ly = (gy - 3) * scale + oy - scale // 2
                    tx = int(cx + lx * ca - ly * sa)
                    ty = int(cy + lx * sa + ly * ca)
                    for yy in range(ty - 1, ty + 2):
                        for xx in range(tx - 1, tx + 2):
                            put(xx, yy, color)


def arc_text(text, radius, center_angle, spread, scale, color, flip=False):
    n = len(text)
    for i, ch in enumerate(text):
        frac = 0.5 if n == 1 else i / (n - 1)
        ang = center_angle + (frac - 0.5) * spread * (-1 if flip else 1)
        x = CX + radius * math.cos(ang)
        y = CY + radius * math.sin(ang)
        glyph(ch, x, y, scale, color, ang + (math.pi / 2 if not flip else -math.pi / 2) + (math.pi if flip else 0))


def straight_text(text, cx, cy, scale, color, tracking=2):
    step = 5 * scale + tracking * scale
    start = cx - step * (len(text) - 1) / 2
    for i, ch in enumerate(text):
        glyph(ch, start + i * step, cy, scale, color)


def draw():
    fill_rect(0, 0, W, H, NAVY)
    # faint background stars outside the patch
    seed = 7
    for _ in range(140):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x, y = seed % W, (seed // 1024) % H
        if math.hypot(x - CX, y - CY) > 492:
            fill_circle(x, y, 2, STEEL)

    # patch body: cream rim, red ring, navy field, stitched inner ring
    fill_circle(CX, CY, 478, CREAM)
    fill_circle(CX, CY, 452, RED)
    fill_circle(CX, CY, 424, FIELD)
    for i in range(72):
        if i % 2 == 0:
            a = i * math.pi / 36
            fill_circle(CX + 465 * math.cos(a), CY + 465 * math.sin(a), 4, NAVY)

    # retro sun: striped semicircle low behind the robot
    sun_cy, sun_r = 700, 300
    stripes = [(GOLD, 0), (ORANGE, 46), (RED, 92), (RED, 138)]
    for color, off in stripes:
        for y in range(sun_cy - sun_r + off, sun_cy + 10):
            dy = y - sun_cy
            if abs(dy) >= sun_r:
                continue
            dx = math.sqrt(sun_r ** 2 - dy ** 2)
            field_dx = math.sqrt(max(0.0, 420 ** 2 - (y - CY) ** 2))
            dx = min(dx, field_dx)
            fill_rect(CX - dx, y, CX + dx, y + 1, color)
        fill_rect(CX - sun_r, sun_cy - sun_r + off + 34, CX + sun_r, sun_cy - sun_r + off + 46, FIELD)
    # horizon band
    polygon([(150, 724), (874, 724), (820, 800), (204, 800)], TEAL)
    polygon([(150, 724), (874, 724), (862, 744), (162, 744)], CYAN)

    # crescent moon + stars in the field
    fill_circle(742, 300, 62, GOLD)
    fill_circle(772, 282, 54, FIELD)
    for x, y, r in [(250, 300, 16), (330, 218, 11), (690, 196, 12),
                    (800, 430, 10), (214, 452, 10), (620, 262, 8)]:
        star(x, y, r, CREAM)

    # orbit swoosh behind robot
    for i in range(361):
        a = math.radians(i)
        ex, ey = 360 * math.cos(a), 118 * math.sin(a)
        rot = math.radians(-18)
        x = CX + ex * math.cos(rot) - ey * math.sin(rot)
        y = 560 + ex * math.sin(rot) + ey * math.cos(rot)
        if math.sin(a) < 0.25:
            fill_circle(x, y, 7, CYAN)
    fill_circle(196, 640, 17, ORANGE)
    fill_circle(196, 640, 8, CREAM)

    # robot torso
    polygon([(372, 800), (402, 612), (622, 612), (652, 800)], TEAL)
    polygon([(372, 800), (402, 612), (452, 612), (440, 800)], (28, 128, 134))
    rounded_rect(452, 648, 572, 762, 18, CREAM)
    fill_circle(492, 690, 20, RED)
    fill_circle(492, 690, 9, CREAM)
    fill_circle(540, 690, 20, NAVY)
    thick_line(540, 690, 552, 676, 6, GOLD)
    for i, c in enumerate([RED, GOLD, TEAL]):
        fill_circle(478 + i * 34, 734, 10, c)
    # shoulders / arms
    fill_circle(392, 640, 46, ORANGE)
    fill_circle(632, 640, 46, ORANGE)
    fill_circle(392, 640, 22, GOLD)
    fill_circle(632, 640, 22, GOLD)

    # neck + head
    fill_rect(482, 576, 542, 624, STEEL)
    thick_line(512, 330, 512, 252, 12, CREAM)
    fill_circle(512, 240, 22, RED)
    fill_circle(512, 240, 9, GOLD)
    rounded_rect(356, 322, 668, 592, 92, CREAM)
    rounded_rect(356, 322, 668, 592, 92, CREAM)
    # ear cups / headset
    rounded_rect(322, 420, 372, 530, 24, ORANGE)
    rounded_rect(652, 420, 702, 530, 24, ORANGE)
    fill_circle(347, 475, 14, RED)
    fill_circle(677, 475, 14, RED)
    # visor
    rounded_rect(396, 392, 628, 522, 58, DARK)
    fill_circle(466, 452, 27, CYAN)
    fill_circle(558, 452, 27, CYAN)
    fill_circle(466, 452, 11, DARK)
    fill_circle(558, 452, 11, DARK)
    fill_circle(474, 444, 6, CREAM)
    fill_circle(566, 444, 6, CREAM)
    # mouth grille + cheek lights
    for i in range(5):
        fill_rect(472 + i * 18, 540, 482 + i * 18, 566, STEEL)
    fill_circle(414, 552, 10, RED)
    fill_circle(610, 552, 10, RED)
    # forehead badge
    star(512, 356, 20, RED)

    # orbit swoosh front arc
    for i in range(361):
        a = math.radians(i)
        if math.sin(a) < 0.25:
            continue
        ex, ey = 360 * math.cos(a), 118 * math.sin(a)
        rot = math.radians(-18)
        x = CX + ex * math.cos(rot) - ey * math.sin(rot)
        y = 560 + ex * math.sin(rot) + ey * math.cos(rot)
        fill_circle(x, y, 7, CYAN)

    # lettering: arc title, ribbon word, small unit line
    arc_text("NIGHT SHIFT", 372, -math.pi / 2, math.radians(96), 9, CREAM)
    polygon([(232, 806), (792, 806), (756, 884), (268, 884)], RED)
    polygon([(232, 806), (268, 884), (206, 884), (196, 820)], (160, 40, 32))
    polygon([(792, 806), (756, 884), (818, 884), (828, 820)], (160, 40, 32))
    straight_text("OPERATOR", CX, 846, 10, CREAM)
    straight_text("UNIT 07", CX, 908, 5, GOLD)
    star(372, 908, 11, GOLD)
    star(652, 908, 11, GOLD)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    write_png(out)
    print(out)
