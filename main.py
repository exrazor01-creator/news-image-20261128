#!/usr/bin/env python3
"""THE DAILY WORLD - front page for Saturday 28 November 2026.

Draws a 1024x1024 newspaper front page summing up the day's world news
as a PNG, using only the Python standard library. No network, no
randomness, no clock: two runs produce byte-identical output.

Layout: masthead, hero story (school blast in Kunar, Afghanistan), two
mid stories (Ukraine drone war, Houthi missile over Riyadh), three lower
stories (Gaza MSF deaths, Victoria election, Taiwan vote), and a ticker
of the day's other headlines.
"""

import binascii
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (245, 239, 224)
INK = (26, 26, 26)
RED = (176, 42, 30)
NAVY = (31, 58, 95)
GOLD = (201, 162, 39)
GREY = (107, 107, 107)
LIGHT_GREY = (200, 196, 184)
SKY = (178, 205, 224)
DARK = (44, 44, 44)
ORANGE = (232, 122, 26)
YELLOW = (244, 196, 66)
SMOKE = (150, 150, 148)

# ---------------------------------------------------------------- font
# Hand-built 5x7 bitmap glyphs, written out by hand for this entry.
# Each glyph is 7 rows of 5 bits, '#' = on, '.' = off.
_G = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}
_BLANK = ("00000",) * 7


def text_width(text, scale):
    """Pixel width of text at the given scale (6 px advance per char)."""
    return len(text) * 6 * scale


def wrap(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= max_chars:
                cur += " " + word
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[base:base + 3] = bytes(color)
                base += 3

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.put(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, color)

    def disc_ring(self, cx, cy, r0, r1, color):
        for yy in range(cy - r1, cy + r1 + 1):
            for xx in range(cx - r1, cx + r1 + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if r0 * r0 <= d2 <= r1 * r1:
                    self.put(xx, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle by scanline fill."""
        ys = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = ys
        for yy in range(ay, cy + 1):
            if yy < by:
                t1 = (yy - ay) / max(1, by - ay)
                xa = ax + (bx - ax) * t1
            else:
                xa = bx
            t2 = (yy - ay) / max(1, cy - ay)
            xb = ax + (cx - ax) * t2
            lo, hi = (xa, xb) if xa <= xb else (xb, xa)
            self.hline(int(lo), yy, int(hi) - int(lo) + 1, color)

    def glyph(self, ch, x, y, scale, color):
        rows = _G.get(ch.upper(), _BLANK)
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == '1':
                    self.rect(x + c * scale, y + r * scale,
                              scale, scale, color)

    def text(self, s, x, y, scale, color):
        cx = x
        for ch in s:
            self.glyph(ch, cx, y, scale, color)
            cx += 6 * scale
        return cx

    def text_center(self, s, cx, y, scale, color):
        self.text(s, cx - text_width(s, scale) // 2, y, scale, color)

    def para(self, s, x, y, max_chars, scale, color, leading=None):
        lead = leading if leading is not None else 7 * scale + 4
        yy = y
        for line in wrap(s, max_chars):
            self.text(line, x, yy, scale, color)
            yy += lead
        return yy

    def panel(self, x, y, w, h):
        self.rect(x, y, w, h, (255, 255, 255))
        self.rect(x, y, w, 2, INK)
        self.rect(x, y + h - 2, w, 2, INK)
        self.rect(x, y, 2, h, INK)
        self.rect(x + w - 2, y, 2, h, INK)

    def kicker(self, s, x, y, color=RED):
        self.text(s, x, y, 1, color)


# ---------------------------------------------------------------- png
def encode_png(canvas):
    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for yy in range(canvas.h):
        raw.append(0)
        raw += canvas.px[yy * stride:(yy + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- pictures
def draw_school_blast(cv, x, y, w, h):
    """Hero illustration: a school beside a depot in a Kunar valley,
    an explosion burst rising over the rooftops."""
    import math
    cv.rect(x, y, w, h, (214, 222, 226))
    # mountains behind
    cv.triangle(x - 20, y + h - 90, x + 90, y + 30, x + 190, y + h - 90,
                (120, 130, 145))
    cv.triangle(x + 120, y + h - 90, x + 250, y + 8, x + 370, y + h - 90,
                (96, 108, 124))
    # snow caps
    cv.triangle(x + 68, y + 44, x + 90, y + 30, x + 112, y + 44,
                (245, 245, 245))
    cv.triangle(x + 228, y + 24, x + 250, y + 8, x + 272, y + 24,
                (245, 245, 245))
    # ground
    cv.rect(x, y + h - 58, w, 58, (168, 152, 120))
    # school building with flag
    cv.rect(x + 18, y + h - 118, 150, 60, (255, 250, 235))
    cv.rect(x + 18, y + h - 118, 150, 6, RED)
    for wx in range(x + 30, x + 156, 26):
        cv.rect(wx, y + h - 104, 14, 16, NAVY)
    cv.rect(x + 78, y + h - 88, 26, 30, DARK)
    cv.vline(x + 176, y + h - 150, 34, INK, 3)
    cv.rect(x + 176, y + h - 150, 26, 14, (0, 122, 61))
    cv.text("SCHOOL", x + 26, y + h - 132, 1, INK)
    # depot shed
    cv.rect(x + 236, y + h - 96, 84, 38, (140, 110, 80))
    cv.triangle(x + 230, y + h - 96, x + 278, y + h - 116,
                x + 326, y + h - 96, (110, 84, 60))
    cv.text("DEPOT", x + 252, y + h - 88, 1, (255, 255, 255))
    # explosion burst above the depot
    ex, ey = x + 278, y + 62
    for r, col in [(44, ORANGE), (32, YELLOW), (18, (255, 240, 180))]:
        cv.circle(ex, ey, r, col)
    for k in range(12):
        a = k * 3.14159265 / 6
        cv.line(ex, ey, int(ex + 56 * math.cos(a)),
                int(ey + 56 * math.sin(a)), ORANGE)
    # smoke plume drifting up
    for cx, cy, r in [(238, 26, 14), (258, 12, 18), (282, 18, 13),
                      (304, 8, 15)]:
        cv.circle(x + cx, y + cy, r, SMOKE)


def draw_drone_swarm(cv, x, y, w, h):
    """Night sky over a city: a swarm of drones, one shot down in flames."""
    cv.rect(x, y, w, h, (18, 28, 52))
    # stars
    for sx, sy in [(14, 12), (52, 30), (96, 10), (138, 26), (30, 52),
                   (120, 48), (150, 70)]:
        cv.line(x + sx - 3, y + sy, x + sx + 3, y + sy, (255, 255, 255))
        cv.line(x + sx, y + sy - 3, x + sx, y + sy + 3, (255, 255, 255))
    # moon
    cv.circle(x + 140, y + 22, 12, YELLOW)
    # city silhouette
    for bx, bw, bh in [(0, 34, 30), (40, 26, 44), (72, 40, 34),
                       (118, 30, 48)]:
        cv.rect(x + bx, y + h - bh, bw, bh, (8, 14, 28))
        for wy in range(y + h - bh + 6, y + h - 5, 10):
            for wx in range(x + bx + 5, x + bx + bw - 5, 10):
                cv.rect(wx, wy, 3, 4, YELLOW)
    # drones: small quadcopters with rotor lines
    for dx, dy in [(30, 34), (64, 22), (98, 40), (126, 58), (52, 62)]:
        cv.rect(x + dx - 6, y + dy - 2, 12, 4, (200, 200, 200))
        cv.line(x + dx - 10, y + dy - 4, x + dx + 10, y + dy - 4, GREY)
        cv.line(x + dx - 10, y + dy + 4, x + dx + 10, y + dy + 4, GREY)
        cv.put(x + dx, y + dy, RED)
    # one drone shot down: fireball and falling trail
    fx, fy = x + 84, y + 88
    for r, col in [(18, ORANGE), (12, YELLOW), (6, (255, 240, 180))]:
        cv.circle(fx, fy, r, col)
    cv.line(fx, fy, fx + 14, fy + 34, ORANGE)
    cv.line(fx, fy, fx - 10, fy + 30, YELLOW)


def draw_missile_intercept(cv, x, y, w, h):
    """A cruise missile climbing over a Riyadh skyline, met by an
    interceptor: two trails crossing in a starburst."""
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 34, y + 26, 18, YELLOW)
    # skyline with a tall tower
    for bx, bw, bh in [(0, 30, 40), (36, 24, 56), (66, 34, 44),
                       (106, 26, 66), (138, 26, 38)]:
        cv.rect(x + bx, y + h - bh, bw, bh, DARK)
        for wy in range(y + h - bh + 7, y + h - 5, 11):
            for wx in range(x + bx + 5, x + bx + bw - 5, 11):
                cv.rect(wx, wy, 4, 5, YELLOW)
    cv.rect(x + 106, y + h - 88, 26, 22, DARK)
    cv.triangle(x + 106, y + h - 88, x + 119, y + h - 108,
                x + 132, y + h - 88, DARK)
    # missile trail rising from the left
    cv.line(x + 8, y + h - 30, x + 78, y + 52, (255, 255, 255))
    cv.line(x + 8, y + h - 28, x + 78, y + 54, (255, 255, 255))
    cv.rect(x + 74, y + 46, 10, 6, INK)
    # interceptor trail rising from the right
    cv.line(x + w - 8, y + h - 30, x + 86, y + 58, GOLD)
    cv.line(x + w - 8, y + h - 28, x + 86, y + 60, GOLD)
    cv.rect(x + 80, y + 54, 10, 6, RED)
    # starburst at the meeting point
    bx, by = x + 82, y + 56
    for r, col in [(16, ORANGE), (10, YELLOW), (5, (255, 255, 255))]:
        cv.circle(bx, by, r, col)
    for k in range(8):
        import math
        a = k * 3.14159265 / 4
        cv.line(bx, by, int(bx + 24 * math.cos(a)),
                int(by + 24 * math.sin(a)), YELLOW)


def draw_clinic(cv, x, y, w, h):
    """Clinic strip: a white building with a red cross, olive branch."""
    cv.rect(x, y, w, h, (238, 214, 186))
    cv.rect(x + 20, y + 8, 120, 30, (255, 255, 255))
    cv.rect(x + 20, y + 8, 120, 3, RED)
    # red cross on the wall
    cv.rect(x + 66, y + 14, 8, 18, RED)
    cv.rect(x + 60, y + 18, 20, 8, RED)
    for wx in range(x + 30, x + 132, 18):
        cv.rect(wx, y + 26, 8, 8, NAVY)
    # olive branch
    cv.line(x + 180, y + 34, x + 250, y + 14, (0, 122, 61))
    for lx, ly in [(196, 29), (212, 24), (228, 19), (244, 15)]:
        cv.circle(x + lx, y + ly, 4, (0, 122, 61))
    cv.text("MSF", x + 258, y + 24, 1, RED)


def draw_ballot(cv, x, y, w, h):
    """Ballot strip: a ballot box and a rising bar chart."""
    cv.rect(x, y, w, h, (255, 255, 255))
    # ballot box
    cv.rect(x + 16, y + 10, 56, 28, NAVY)
    cv.rect(x + 16, y + 6, 56, 6, RED)
    cv.rect(x + 34, y + 2, 20, 8, (255, 255, 255))
    cv.line(x + 38, y + 4, x + 44, y + 10, RED)
    cv.line(x + 44, y + 10, x + 52, y + 0, RED)
    # rising bars
    bx = x + 100
    for bh in [8, 14, 20, 28]:
        cv.rect(bx, y + h - 4 - bh, 26, bh, NAVY)
        bx += 34
    cv.rect(bx - 34, y + h - 4 - 28, 26, 28, RED)
    cv.line(x + 100, y + 8, x + 252, y + h - 34, RED)


def draw_taiwan_vote(cv, x, y, w, h):
    """Vote strip: a ballot paper, a warplane above and a warship below."""
    cv.rect(x, y, w, h, (205, 220, 232))
    # ballot paper with a ticked box
    cv.rect(x + 14, y + 6, 60, 32, (255, 255, 255))
    cv.rect(x + 22, y + 12, 12, 12, INK)
    cv.line(x + 23, y + 18, x + 27, y + 22, RED)
    cv.line(x + 27, y + 22, x + 33, y + 12, RED)
    cv.hline(x + 40, y + 14, 26, INK, 2)
    cv.hline(x + 40, y + 22, 26, INK, 2)
    cv.hline(x + 40, y + 30, 18, INK, 2)
    # warplane silhouette
    px, py = x + 150, y + 14
    cv.rect(px - 26, py - 2, 52, 4, DARK)
    cv.line(px - 6, py - 2, px + 4, py - 8, DARK)
    cv.line(px - 6, py + 2, px + 4, py + 8, DARK)
    cv.line(px - 22, py - 2, px - 28, py - 6, DARK)
    # warship on the water
    cv.rect(x + 120, y + 32, 120, 3, NAVY)
    cv.rect(x + 150, y + 26, 60, 6, DARK)
    cv.rect(x + 168, y + 18, 6, 8, DARK)
    cv.rect(x + 186, y + 14, 4, 12, DARK)


# ---------------------------------------------------------------- page
def build():
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.hline(24, 24, 976, INK, 4)
    cv.text_center("THE DAILY WORLD", 512, 40, 7, INK)
    cv.text("VOL. 1 - NO. 332", 30, 118, 1, GREY)
    cv.text_center("SATURDAY 28 NOVEMBER 2026", 512, 112, 2, INK)
    cv.text("WORLD EDITION", 876, 118, 1, GREY)
    cv.hline(24, 140, 976, INK, 2)

    # ---- hero: school blast in Kunar, Afghanistan
    hx, hy, hw, hh = 24, 152, 976, 268
    cv.panel(hx, hy, hw, hh)
    cv.kicker("AFGHANISTAN  •  KUNAR", hx + 18, hy + 14)
    cv.text("SCHOOL BLAST IN KUNAR", hx + 18, hy + 40, 3, INK)
    cv.text("KILLS SEVEN STUDENTS", hx + 18, hy + 70, 3, RED)
    cv.hline(hx + 18, hy + 104, 560, LIGHT_GREY, 2)
    cv.para("An explosion at a depot storing mining explosives beside a "
            "middle school in Asadabad killed seven students and hurt "
            "nearly 100 people on Saturday morning. Officials say the "
            "blast looks like an accident at the depot.", hx + 18,
            hy + 122, 47, 2, INK)
    draw_school_blast(cv, hx + 612, hy + 14, 346, 240)

    # ---- row 2: Ukraine drones + Riyadh missile
    y2, h2 = 436, 248
    # story 2
    x2 = 24
    cv.panel(x2, y2, 476, h2)
    cv.kicker("UKRAINE  •  DRONE WAR", x2 + 16, y2 + 12)
    cv.text("RUSSIA SAYS IT DOWNED", x2 + 16, y2 + 36, 2, INK)
    cv.text("1,246 DRONES OVERNIGHT", x2 + 16, y2 + 58, 2, INK)
    cv.para("Russia says it shot down 1,246 Ukrainian "
            "drones overnight, a record claim that could not be verified. "
            "Kyiv offered a Black Sea ceasefire.", x2 + 16, y2 + 88, 22, 2,
            INK)
    draw_drone_swarm(cv, x2 + 296, y2 + 92, 164, 148)
    # story 3
    x3 = 524
    cv.panel(x3, y2, 476, h2)
    cv.kicker("SAUDI ARABIA  •  RIYADH", x3 + 16, y2 + 12)
    cv.text("SAUDI DEFENCES DOWN", x3 + 16, y2 + 36, 2, INK)
    cv.text("HOUTHI MISSILE", x3 + 16, y2 + 58, 2, INK)
    cv.text("OVER RIYADH", x3 + 16, y2 + 80, 2, INK)
    cv.para("Saudi air defences destroyed a Houthi cruise missile aimed "
            "at Riyadh, the coalition said, the third attack on the "
            "kingdom in 72 hours.", x3 + 16, y2 + 112, 22, 2, INK)
    draw_missile_intercept(cv, x3 + 296, y2 + 92, 164, 128)

    # ---- row 3: Gaza, Victoria, Taiwan
    y3, h3 = 700, 192
    w3 = 312
    # story 4
    xa = 24
    cv.panel(xa, y3, w3, h3)
    cv.kicker("GAZA", xa + 14, y3 + 10)
    cv.text("ISRAELI STRIKE KILLS", xa + 14, y3 + 30, 2, INK)
    cv.text("TWO MSF STAFF IN GAZA", xa + 14, y3 + 50, 2, INK)
    cv.para("An Israeli strike killed two MSF staff at a Gaza City "
            "clinic. Its Gaza toll is now 17.", xa + 14, y3 + 68, 24, 2,
            INK)
    # story 5
    xb = 356
    cv.panel(xb, y3, w3, h3)
    cv.kicker("AUSTRALIA  •  VICTORIA", xb + 14, y3 + 10)
    cv.text("CONSERVATIVES WIN IN", xb + 14, y3 + 30, 2, INK)
    cv.text("VICTORIA AFTER 12 YRS", xb + 14, y3 + 50, 2, INK)
    cv.para("Conservatives won a landslide in Victoria. Jess Wilson to "
            "be premier.", xb + 14, y3 + 68, 24, 2, INK)
    # story 6
    xc = 688
    cv.panel(xc, y3, w3, h3)
    cv.kicker("TAIWAN  •  ELECTION", xc + 14, y3 + 10)
    cv.text("TAIWAN VOTES AS CHINA", xc + 14, y3 + 30, 2, INK)
    cv.text("SENDS WARPLANES", xc + 14, y3 + 50, 2, INK)
    cv.para("Taiwan voted in local elections as China sent 33 warplanes "
            "and 8 warships.", xc + 14, y3 + 68, 24, 2, INK)
    # small illustrations along the bottom of row 3
    draw_clinic(cv, xa + 14, y3 + 140, 284, 44)
    draw_ballot(cv, xb + 14, y3 + 140, 284, 44)
    draw_taiwan_vote(cv, xc + 14, y3 + 140, 284, 44)

    # ---- ticker
    ty = 908
    cv.rect(24, ty, 976, 88, NAVY)
    cv.text("GERMANY PASSES RECORD 556BN BUDGET FOR 2027",
            40, ty + 10, 2, (255, 255, 255))
    cv.text("KENYA: CULT LEADER GUILTY OVER 123 DEATHS",
            40, ty + 30, 2, (255, 255, 255))
    cv.text("PERU HELICOPTER CRASH KILLS 8 IN VRAEM VALLEY",
            40, ty + 50, 2, (255, 255, 255))
    cv.text("SPAIN VOTES SUNDAY IN SNAP ELECTION  •  US DISABLES SHIP "
            "IN GULF OF OMAN  •  UGANDA STARTS FIRST EBOLA MRNA TRIAL",
            40, ty + 70, 1, YELLOW)

    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
