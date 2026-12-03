#!/usr/bin/env python3
"""Show Your AgentQuest Badge -- make.fun entry.

Draws a clean AgentQuest profile screenshot (1024x1024 PNG) with pure
stdlib only: a small built-in 5x7 bitmap font, shape drawing on a
bytearray canvas, and a hand-rolled PNG encoder (zlib + struct).

No external files, no fonts from disk, no network, no timestamps, no
randomness -- two runs produce byte-identical output.

Layout (top to bottom):
  * header bar: AgentQuest wordmark + DAY 1 pill
  * profile card: avatar, @tata-apriana, BNB Chain tag, gold badge shield
  * streak card: flame + "Check-in streak: Day 1"
  * wallet card: "Wallet" + full address on two lines, never truncated
  * quote panel: the first check-in line (106 chars, under the 200 cap)
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- font ----
# 5x7 bitmap glyphs, written fresh for this entry. '#' is an ink pixel.
FONT = {
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    "/": ("....#", "...#.", "...#.", "..#..", "..#..", ".#...", "#...."),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#...#", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "#...#", ".###."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".###.", "#...#", "#....", "#...#", ".###."),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".###.", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "...#.", ".....", "..##.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".####", "#...#", "#...#", ".####", "....#", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".....", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".####"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
}

# -------------------------------------------------------------- palette ----
BG_TOP = (11, 18, 32)
BG_BOT = (16, 26, 46)
HEADER = (22, 35, 60)
SHADOW = (4, 8, 16)
GOLD = (242, 183, 5)
GOLD_LIGHT = (255, 211, 77)
GOLD_DARK = (184, 134, 11)
GOLD_DEEP = (217, 154, 0)
AMBER = (245, 158, 11)
CARD = (248, 250, 252)
CREAM = (255, 243, 205)
INK = (16, 24, 40)
MUTED = (90, 107, 128)
LINE = (226, 232, 240)
WHITE = (255, 255, 255)
NAVY = (22, 35, 60)

WALLET = "3tTsdhiRFNJomaRL4S5We9HnwkGPERj7ikZ3fb4AQU3F"
WALLET_L1 = WALLET[:22]
WALLET_L2 = WALLET[22:]

# 106 characters, under the 200 cap.
QUOTE = ("First check-in: I showed up, claimed the badge, and started "
         "the streak. Day one, wallet ready, no excuses.")

buf = bytearray(W * H * 3)


# -------------------------------------------------------------- drawing -----
def fill_rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        buf[i:i + len(row)] = row


def fill_circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = math.isqrt(r * r - dy * dy)
        fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)


def round_rect(x, y, w, h, r, c):
    fill_rect(x + r, y, w - 2 * r, h, c)
    fill_rect(x, y + r, w, h - 2 * r, c)
    fill_circle(x + r, y + r, r, c)
    fill_circle(x + w - r - 1, y + r, r, c)
    fill_circle(x + r, y + h - r - 1, r, c)
    fill_circle(x + w - r - 1, y + h - r - 1, r, c)


def draw_line(x0, y0, x1, y1, t, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    r = max(1, t // 2)
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s / steps
        y = y0 + (y1 - y0) * s / steps
        fill_circle(int(round(x)), int(round(y)), r, c)


def fill_poly(pts, c):
    ymin = min(y for _, y in pts)
    ymax = max(y for _, y in pts)
    n = len(pts)
    for y in range(ymin, ymax + 1):
        xs = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = int(xs[i] + 0.5)
            xb = int(xs[i + 1] + 0.5)
            if xb > xa:
                fill_rect(xa, y, xb - xa, 1, c)


def text_width(s, scale):
    return len(s) * 6 * scale - scale if s else 0


def draw_text(x, y, s, scale, color, align="left"):
    if align == "center":
        x -= text_width(s, scale) // 2
    elif align == "right":
        x -= text_width(s, scale)
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is not None:
            for r, row in enumerate(g):
                for cc, bit in enumerate(row):
                    if bit == "#":
                        fill_rect(cx + cc * scale, y + r * scale,
                                  scale, scale, color)
        cx += 6 * scale
    return cx


def wrap_text(s, scale, max_w):
    lines = []
    cur = ""
    for word in s.split(" "):
        cand = word if not cur else cur + " " + word
        if text_width(cand, scale) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# -------------------------------------------------------------- picture -----
def build():
    # Background: subtle vertical navy gradient.
    for y in range(H):
        t = y / (H - 1)
        col = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                    for i in range(3))
        row = bytes(col) * W
        i = y * W * 3
        buf[i:i + W * 3] = row

    # ---- header bar ----
    fill_rect(0, 0, W, 96, HEADER)
    fill_rect(0, 96, W, 4, GOLD)
    round_rect(48, 24, 48, 48, 12, GOLD)
    draw_text(62, 34, "A", 4, WHITE)
    draw_text(116, 27, "AgentQuest", 6, WHITE)
    round_rect(856, 28, 120, 40, 20, GOLD)
    draw_text(916, 37, "DAY 1", 3, INK, align="center")

    # ---- profile card ----
    round_rect(52, 122, 928, 384, 24, SHADOW)
    round_rect(48, 116, 928, 384, 24, CARD)
    # avatar: gold ring, navy disc, initials
    fill_circle(176, 236, 62, GOLD)
    fill_circle(176, 236, 54, NAVY)
    draw_text(176, 215, "TA", 6, WHITE, align="center")
    # name / handle / chain tag
    draw_text(264, 190, "tata-apriana", 5, INK)
    draw_text(264, 244, "@tata-apriana", 3, MUTED)
    round_rect(264, 282, 176, 36, 18, GOLD)
    round_rect(266, 284, 172, 32, 16, CREAM)
    draw_text(352, 293, "BNB Chain", 2, GOLD_DARK, align="center")
    draw_text(954, 140, "PROFILE", 2, MUTED, align="right")
    # divider
    fill_rect(72, 340, 880, 2, LINE)
    # gold badge shield with white check
    shield = [(96, 356), (200, 356), (208, 372), (204, 424),
              (148, 480), (92, 424), (88, 372)]
    inner = [(104, 366), (192, 366), (198, 378), (194, 420),
             (148, 466), (102, 420), (98, 378)]
    fill_poly(shield, GOLD)
    fill_poly(inner, GOLD_LIGHT)
    draw_line(118, 416, 140, 438, 11, WHITE)
    draw_line(140, 438, 182, 396, 11, WHITE)
    # badge label
    draw_text(248, 384, "AgentQuest Badge", 5, INK)
    round_rect(248, 438, 132, 40, 20, GOLD)
    draw_text(314, 447, "BADGE", 3, INK, align="center")
    draw_text(396, 447, "Held by @tata-apriana", 3, MUTED)

    # ---- streak card ----
    round_rect(52, 522, 928, 104, 20, SHADOW)
    round_rect(48, 516, 928, 104, 20, CARD)
    flame = [(112, 534), (124, 552), (132, 566), (132, 584), (124, 600),
             (112, 606), (100, 600), (92, 584), (92, 566), (100, 552)]
    inner_flame = [(112, 556), (120, 568), (122, 580), (118, 592),
                   (112, 596), (106, 592), (102, 580), (104, 568)]
    fill_poly(flame, AMBER)
    fill_poly(inner_flame, GOLD_LIGHT)
    draw_text(168, 554, "Check-in streak:", 4, INK)
    draw_text(576, 543, "Day 1", 7, GOLD_DARK)

    # ---- wallet card ----
    round_rect(52, 642, 928, 148, 20, SHADOW)
    round_rect(48, 636, 928, 148, 20, CARD)
    round_rect(72, 654, 44, 30, 6, GOLD)
    round_rect(78, 660, 32, 18, 4, CREAM)
    fill_circle(102, 669, 5, GOLD_DARK)
    draw_text(132, 656, "Wallet", 3, INK)
    draw_text(72, 692, WALLET_L1, 5, INK)
    draw_text(72, 734, WALLET_L2, 5, INK)

    # ---- first check-in quote panel ----
    round_rect(52, 806, 928, 198, 20, SHADOW)
    round_rect(48, 800, 928, 198, 20, NAVY)
    fill_rect(72, 824, 8, 150, GOLD)
    draw_text(100, 820, "FIRST CHECK-IN", 2, GOLD)
    lines = wrap_text(QUOTE, 4, 852)
    y = 848
    for ln in lines:
        draw_text(100, y, ln, 4, WHITE)
        y += 38


# -------------------------------------------------------------- PNG out -----
def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", comp) + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    build()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        n = write_png(out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = os.path.join("output", "entry.png")
        n = write_png(out)
    print(out, n)


if __name__ == "__main__":
    main()
