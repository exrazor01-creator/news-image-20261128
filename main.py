#!/usr/bin/env python3
"""The Daily World -- front page for Saturday 28 November 2026.

A newspaper front page drawn entirely in code for the make.fun
news-image-20261128 bounty. Pure Python standard library only: no Pillow,
no numpy, no network access, no clock, no randomness. Running the program
twice produces a byte-identical PNG file.

Everything on the page is drawn by this file: a small pixel canvas, a
hand-made 5x7 bitmap font, six illustrated news panels, and a minimal PNG
encoder built on zlib and struct.

Usage:
    MAKEFUN_OUTPUT_DIR=out python3 main.py
Writes out/entry.png (1024 x 1024).
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------------------
# Page geometry and palette
# ---------------------------------------------------------------------------

PAGE_W = 1024
PAGE_H = 1024
MARGIN = 24

PAPER = (244, 237, 220)      # warm newsprint cream
INK = (24, 24, 22)           # near-black ink
RED = (178, 34, 28)          # headline red
RULE = (60, 58, 52)          # thin rule grey
PANEL = (255, 252, 244)      # panel fill, slightly lighter than paper
NAVY = (18, 38, 74)          # ticker bar and night sky
SKY = (196, 216, 228)        # pale daytime sky
GOLD = (232, 178, 44)        # sun and accent gold
ORANGE = (224, 106, 26)      # explosion orange
GREY_MTN = (122, 128, 138)   # mountain grey
DARK_MTN = (96, 102, 116)    # darker mountain grey
GROUND = (178, 152, 108)     # dry ground tan
GREEN = (46, 110, 58)        # flag and chart green
WHITE = (255, 255, 255)
BLACK = (12, 12, 12)
YELLOW = (250, 214, 90)
STEEL = (70, 78, 92)         # warship grey
SEA = (140, 170, 196)        # pale sea blue


# ---------------------------------------------------------------------------
# Pixel canvas
# ---------------------------------------------------------------------------

class Canvas:
    """A plain RGB pixel buffer with small drawing helpers."""

    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)
        r, g, b = colour
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def put(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def fill(self, x, y, w, h, colour):
        """Fill an axis-aligned rectangle, clipped to the page."""
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = colour
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def frame(self, x, y, w, h, colour, thick=2):
        """Draw a rectangular outline of the given thickness."""
        self.fill(x, y, w, thick, colour)
        self.fill(x, y + h - thick, w, thick, colour)
        self.fill(x, y, thick, h, colour)
        self.fill(x + w - thick, y, thick, h, colour)

    def hline(self, x, y, length, colour, thick=1):
        self.fill(x, y, length, thick, colour)

    def vline(self, x, y, length, colour, thick=1):
        self.fill(x, y, thick, length, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham line between two points."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.put(x, y, colour)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, radius, colour):
        """Filled circle."""
        for yy in range(cy - radius, cy + radius + 1):
            for xx in range(cx - radius, cx + radius + 1):
                if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= radius * radius:
                    self.put(xx, yy, colour)

    def ring(self, cx, cy, radius, colour, thick=2):
        """Circle outline, drawn by stepping around the rim."""
        for t in range(thick):
            r = radius - t
            for deg in range(0, 360):
                a = math.radians(deg)
                x = int(cx + r * math.cos(a) + 0.5)
                y = int(cy + r * math.sin(a) + 0.5)
                self.put(x, y, colour)

    def triangle(self, ax, ay, bx, by, cx, cy, colour):
        """Filled triangle, scanline by scanline."""
        top = min(ay, by, cy)
        bottom = max(ay, by, cy)
        edges = ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay))
        for yy in range(top, bottom + 1):
            hits = []
            for (px, py, qx, qy) in edges:
                if py == qy:
                    continue
                if min(py, qy) <= yy < max(py, qy):
                    t = (yy - py) / (qy - py)
                    hits.append(px + t * (qx - px))
            if len(hits) >= 2:
                left = int(min(hits))
                right = int(max(hits))
                for xx in range(left, right + 1):
                    self.put(xx, yy, colour)

    def burst(self, cx, cy, inner, outer, spikes, colour):
        """Starburst: alternating long and short rays around a centre."""
        pts = []
        total = spikes * 2
        for k in range(total):
            ang = math.pi * k / spikes - math.pi / 2
            r = outer if k % 2 == 0 else inner
            pts.append((int(cx + r * math.cos(ang) + 0.5),
                        int(cy + r * math.sin(ang) + 0.5)))
        for k in range(total):
            x0, y0 = pts[k]
            x1, y1 = pts[(k + 1) % total]
            self.triangle(cx, cy, x0, y0, x1, y1, colour)
        self.disc(cx, cy, inner, colour)

# ---------------------------------------------------------------------------
# Hand-made 5x7 bitmap font
#
# Every glyph is seven rows of five cells, "#" for ink and "." for empty.
# All glyphs below were drawn for this file. Text is rendered in capitals;
# lower-case input is upper-cased first, so only one case is stored.
# ---------------------------------------------------------------------------

FONT = {
    "A": (
        ".###.",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ),
    "B": (
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#...#",
        "#...#",
        "####.",
    ),
    "C": (
        ".####",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        ".####",
    ),
    "D": (
        "####.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "####.",
    ),
    "E": (
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#####",
    ),
    "F": (
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#....",
    ),
    "G": (
        ".####",
        "#....",
        "#....",
        "#.###",
        "#...#",
        "#...#",
        ".###.",
    ),
    "H": (
        "#...#",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ),
    "I": (
        ".###.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".###.",
    ),
    "J": (
        "..###",
        "...#.",
        "...#.",
        "...#.",
        "...#.",
        "#..#.",
        ".##..",
    ),
    "K": (
        "#...#",
        "#..#.",
        "#.#..",
        "##...",
        "#.#..",
        "#..#.",
        "#...#",
    ),
    "L": (
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#####",
    ),
    "M": (
        "#...#",
        "##.##",
        "#.#.#",
        "#.#.#",
        "#...#",
        "#...#",
        "#...#",
    ),
    "N": (
        "#...#",
        "##..#",
        "#.#.#",
        "#..##",
        "#...#",
        "#...#",
        "#...#",
    ),
    "O": (
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ),
    "P": (
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#....",
        "#....",
        "#....",
    ),
    "Q": (
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "#..#.",
        ".##.#",
    ),
    "R": (
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#.#..",
        "#..#.",
        "#...#",
    ),
    "S": (
        ".####",
        "#....",
        "#....",
        ".###.",
        "....#",
        "....#",
        "####.",
    ),
    "T": (
        "#####",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ),
    "U": (
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ),
    "V": (
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
    ),
    "W": (
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "#.#.#",
        "##.##",
        "#...#",
    ),
    "X": (
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        ".#.#.",
        "#...#",
        "#...#",
    ),
    "Y": (
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ),
    "Z": (
        "#####",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        "#....",
        "#####",
    ),
    "0": (
        ".###.",
        "#...#",
        "#..##",
        "#.#.#",
        "##..#",
        "#...#",
        ".###.",
    ),
    "1": (
        "..#..",
        ".##..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".###.",
    ),
    "2": (
        ".###.",
        "#...#",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        "#####",
    ),
    "3": (
        "####.",
        "....#",
        "....#",
        ".###.",
        "....#",
        "....#",
        "####.",
    ),
    "4": (
        "...#.",
        "..##.",
        ".#.#.",
        "#..#.",
        "#####",
        "...#.",
        "...#.",
    ),
    "5": (
        "#####",
        "#....",
        "####.",
        "....#",
        "....#",
        "#...#",
        ".###.",
    ),
    "6": (
        ".###.",
        "#....",
        "#....",
        "####.",
        "#...#",
        "#...#",
        ".###.",
    ),
    "7": (
        "#####",
        "....#",
        "...#.",
        "...#.",
        "..#..",
        "..#..",
        "..#..",
    ),
    "8": (
        ".###.",
        "#...#",
        "#...#",
        ".###.",
        "#...#",
        "#...#",
        ".###.",
    ),
    "9": (
        ".###.",
        "#...#",
        "#...#",
        ".####",
        "....#",
        "....#",
        ".###.",
    ),
    " ": (
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
    ),
    ".": (
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".##..",
        ".##..",
    ),
    ",": (
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".##..",
        ".#...",
    ),
    ":": (
        ".....",
        ".##..",
        ".##..",
        ".....",
        ".##..",
        ".##..",
        ".....",
    ),
    ";": (
        ".....",
        ".##..",
        ".##..",
        ".....",
        ".##..",
        ".##..",
        ".#...",
    ),
    "!": (
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".....",
        "..#..",
    ),
    "?": (
        ".###.",
        "#...#",
        "....#",
        "...#.",
        "..#..",
        ".....",
        "..#..",
    ),
    "-": (
        ".....",
        ".....",
        ".....",
        "#####",
        ".....",
        ".....",
        ".....",
    ),
    "'": (
        "..#..",
        "..#..",
        ".#...",
        ".....",
        ".....",
        ".....",
        ".....",
    ),
    '"': (
        ".#.#.",
        ".#.#.",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
    ),
    "(": (
        "...#.",
        "..#..",
        ".#...",
        ".#...",
        ".#...",
        "..#..",
        "...#.",
    ),
    ")": (
        ".#...",
        "..#..",
        "...#.",
        "...#.",
        "...#.",
        "..#..",
        ".#...",
    ),
    "/": (
        "....#",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        "#....",
        "#....",
    ),
    "%": (
        "#...#",
        "#..#.",
        "...#.",
        "..#..",
        ".#...",
        ".#..#",
        "#...#",
    ),
    "+": (
        ".....",
        "..#..",
        "..#..",
        "#####",
        "..#..",
        "..#..",
        ".....",
    ),
    "=": (
        ".....",
        ".....",
        "#####",
        ".....",
        "#####",
        ".....",
        ".....",
    ),
    "&": (
        ".###.",
        "#...#",
        "#...#",
        ".#...",
        "#.#.#",
        "#..#.",
        ".##.#",
    ),
    "*": (
        ".....",
        ".#.#.",
        "..#..",
        "#####",
        "..#..",
        ".#.#.",
        ".....",
    ),
    "#": (
        ".#.#.",
        ".#.#.",
        "#####",
        ".#.#.",
        "#####",
        ".#.#.",
        ".#.#.",
    ),
    "_": (
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        "#####",
    ),
    "<": (
        "...#.",
        "..#..",
        ".#...",
        "#....",
        ".#...",
        "..#..",
        "...#.",
    ),
    ">": (
        ".#...",
        "..#..",
        "...#.",
        "....#",
        "...#.",
        "..#..",
        ".#...",
    ),
    "@": (
        ".###.",
        "#...#",
        "#.###",
        "#.#.#",
        "#.###",
        "#....",
        ".###.",
    ),
    "$": (
        "..#..",
        ".####",
        "#.#.#",
        ".#...",
        "..###",
        "#.#.#",
        ".###.",
    ),
}

# ---------------------------------------------------------------------------
# Text rendering
# ---------------------------------------------------------------------------

CHAR_W = 6   # 5 glyph columns plus one blank column
CHAR_H = 7


def glyph_for(ch):
    """Return the 7-row glyph for a character, blank for unknown ones."""
    return FONT.get(ch, FONT[" "])


def text_width(text, scale):
    """Pixel width of a string at the given integer scale."""
    return len(text) * CHAR_W * scale


def draw_text(canvas, x, y, text, scale, colour):
    """Draw one line of text, upper-cased, at integer scale."""
    cx = x
    for ch in text.upper():
        rows = glyph_for(ch)
        for ry in range(CHAR_H):
            row = rows[ry]
            for rx in range(5):
                if row[rx] == "#":
                    canvas.fill(cx + rx * scale, y + ry * scale,
                                scale, scale, colour)
        cx += CHAR_W * scale
    return cx


def draw_text_centred(canvas, cx, y, text, scale, colour):
    """Draw one line centred on the given x coordinate."""
    w = text_width(text, scale)
    draw_text(canvas, cx - w // 2, y, text, scale, colour)


def wrap_text(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur = cur + " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_paragraph(canvas, x, y, width, text, scale, colour, leading=3):
    """Draw a wrapped paragraph; returns the y just below the last line."""
    max_chars = max(1, width // (CHAR_W * scale))
    line_h = CHAR_H * scale + leading
    yy = y
    for line in wrap_text(text, max_chars):
        draw_text(canvas, x, yy, line, scale, colour)
        yy += line_h
    return yy


def draw_headline(canvas, x, y, width, lines, scale, colour):
    """Draw headline lines, each centred inside the given width."""
    line_h = CHAR_H * scale + 4
    yy = y
    for line in lines:
        draw_text_centred(canvas, x + width // 2, yy, line, scale, colour)
        yy += line_h
    return yy

# ---------------------------------------------------------------------------
# Minimal PNG encoder (8-bit RGB, no interlace)
# ---------------------------------------------------------------------------

def png_chunk(kind, payload):
    """One PNG chunk: length, type, data, CRC32."""
    out = struct.pack(">I", len(payload))
    out += kind
    out += payload
    out += struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    return out


def encode_png(canvas):
    """Encode the canvas as PNG bytes, one unfiltered scanline per row."""
    header = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    row_len = canvas.w * 3
    for yy in range(canvas.h):
        raw.append(0)  # filter type 0: none
        start = yy * row_len
        raw += canvas.px[start:start + row_len]
    blob = b"\x89PNG\r\n\x1a\n"
    blob += png_chunk(b"IHDR", header)
    blob += png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    blob += png_chunk(b"IEND", b"")
    return blob


# ---------------------------------------------------------------------------
# The day's stories (verified facts for Saturday 28 November 2026)
# ---------------------------------------------------------------------------

LEAD_KICKER = "AFGHANISTAN  -  KUNAR"
LEAD_HEAD = ["SCHOOL BLAST", "IN KUNAR KILLS", "SEVEN STUDENTS"]
LEAD_BODY = (
    "AN EXPLOSION AT A DEPOT STORING MINING EXPLOSIVES BESIDE A MIDDLE "
    "SCHOOL IN ASADABAD KILLED SEVEN STUDENTS AND HURT NEARLY 100 PEOPLE "
    "ON SATURDAY MORNING. OFFICIALS SAY THE BLAST LOOKS LIKE AN ACCIDENT "
    "AT THE DEPOT."
)

STORY_UKRAINE_KICKER = "UKRAINE  -  DRONE WAR"
STORY_UKRAINE_HEAD = ["RUSSIA SAYS IT DOWNED", "1,246 DRONES OVERNIGHT"]
STORY_UKRAINE_BODY = (
    "RUSSIA SAYS IT SHOT DOWN 1,246 UKRAINIAN DRONES OVERNIGHT, A RECORD "
    "CLAIM THAT COULD NOT BE VERIFIED. KYIV OFFERED A BLACK SEA CEASEFIRE."
)

STORY_SAUDI_KICKER = "SAUDI ARABIA  -  RIYADH"
STORY_SAUDI_HEAD = ["SAUDI DEFENCES DOWN", "HOUTHI MISSILE", "OVER RIYADH"]
STORY_SAUDI_BODY = (
    "SAUDI AIR DEFENCES DESTROYED A HOUTHI CRUISE MISSILE AIMED AT RIYADH, "
    "THE COALITION SAID, THE THIRD ATTACK ON THE KINGDOM IN 72 HOURS."
)

STORY_GAZA_KICKER = "GAZA"
STORY_GAZA_HEAD = ["ISRAELI STRIKE KILLS", "TWO MSF STAFF IN GAZA"]
STORY_GAZA_BODY = (
    "AN ISRAELI STRIKE KILLED TWO MSF STAFF AT A GAZA CITY CLINIC."
)

STORY_AUS_KICKER = "AUSTRALIA  -  VICTORIA"
STORY_AUS_HEAD = ["CONSERVATIVES WIN IN", "VICTORIA AFTER 12 YRS"]
STORY_AUS_BODY = (
    "LANDSLIDE WIN IN VICTORIA. JESS WILSON TO BE PREMIER."
)

STORY_TAIWAN_KICKER = "TAIWAN  -  ELECTION"
STORY_TAIWAN_HEAD = ["TAIWAN VOTES AS CHINA", "SENDS WARPLANES"]
STORY_TAIWAN_BODY = (
    "TAIWAN VOTED IN LOCAL ELECTIONS AS CHINA SENT 33 PLANES AND 8 SHIPS."
)

TICKER_LINES = [
    "GERMANY PASSES RECORD 556BN BUDGET FOR 2027",
    "KENYA: CULT LEADER GUILTY OVER 123 DEATHS",
    "PERU HELICOPTER CRASH KILLS 8 IN VRAEM VALLEY",
]
TICKER_SMALL = (
    "SPAIN VOTES SUNDAY IN SNAP ELECTION  *  US DISABLES SHIP IN GULF OF "
    "OMAN  *  UGANDA STARTS FIRST EBOLA MRNA TRIAL"
)

# ---------------------------------------------------------------------------
# Illustrations -- every picture is drawn with canvas primitives
# ---------------------------------------------------------------------------

def draw_lead_art(c, x, y, w, h):
    """Kunar valley: two mountains, a school, a depot, an explosion."""
    c.fill(x, y, w, h, SKY)
    # Far mountain on the left, nearer one on the right.
    c.triangle(x + 10, y + h - 70, x + 130, y + 25, x + 250, y + h - 70,
               GREY_MTN)
    c.triangle(x + 105, y + 40, x + 130, y + 25, x + 155, y + 40, WHITE)
    c.triangle(x + 180, y + h - 70, x + 310, y + 10, x + 430, y + h - 70,
               DARK_MTN)
    # Dry ground strip along the bottom.
    c.fill(x, y + h - 70, w, 70, GROUND)
    # The school: cream walls, red roof, dark windows and door.
    sx, sy = x + 30, y + h - 130
    c.fill(sx, sy, 130, 60, PANEL)
    c.fill(sx - 6, sy - 10, 142, 10, RED)
    for wx in (sx + 12, sx + 42, sx + 72, sx + 102):
        c.fill(wx, sy + 12, 16, 16, NAVY)
    c.fill(sx + 56, sy + 34, 18, 26, INK)
    draw_text(c, sx + 8, sy - 26, "SCHOOL", 1, INK)
    # The depot shed, smaller and brown.
    dx, dy = x + 290, y + h - 108
    c.fill(dx, dy, 90, 38, (122, 84, 48))
    c.triangle(dx - 6, dy, dx + 45, dy - 22, dx + 96, dy, (92, 62, 34))
    draw_text(c, dx + 22, dy + 12, "DEPOT", 1, WHITE)
    # Green flag on a pole between the two buildings.
    c.vline(x + 210, y + h - 150, 60, INK, 3)
    c.fill(x + 213, y + h - 150, 34, 20, GREEN)
    # Explosion burst above the right mountain.
    bx, by = x + 330, y + 62
    c.burst(bx, by, 22, 52, 10, ORANGE)
    c.burst(bx, by, 12, 30, 8, GOLD)
    c.disc(bx, by, 10, YELLOW)
    # Smoke puffs drifting up from the burst.
    c.disc(bx - 34, by - 34, 12, (110, 110, 110))
    c.disc(bx - 12, by - 44, 14, (130, 130, 130))
    c.disc(bx + 14, by - 40, 11, (110, 110, 110))
    # Thin smoke trails down toward the depot.
    c.line(bx - 20, by + 30, dx + 40, dy - 24, (120, 120, 120))
    c.line(bx + 8, by + 34, dx + 60, dy - 24, (120, 120, 120))


def draw_ukraine_art(c, x, y, w, h):
    """Night city under a drone swarm, lit by one explosion."""
    c.fill(x, y, w, h, NAVY)
    # Stars, kept in the upper sky.
    for sx, sy in ((14, 12), (52, 26), (96, 10), (140, 28), (170, 14),
                   (30, 38), (120, 36), (160, 40), (76, 32)):
        c.fill(x + sx, y + sy, 3, 3, WHITE)
        c.fill(x + sx + 1, y + sy - 3, 1, 7, WHITE)
        c.fill(x + sx - 3, y + sy + 1, 7, 1, WHITE)
    # A pale moon.
    c.disc(x + w - 28, y + 26, 14, GOLD)
    # Drones: small dark bodies with four rotor dots and a red light.
    for dx, dy in ((24, 34), (78, 26), (128, 40), (52, 44), (104, 32)):
        c.fill(x + dx, y + dy, 22, 5, BLACK)
        c.fill(x + dx - 4, y + dy - 4, 6, 3, WHITE)
        c.fill(x + dx + 20, y + dy - 4, 6, 3, WHITE)
        c.fill(x + dx + 9, y + dy + 2, 4, 4, RED)
    # Explosion over the rooftops.
    ex, ey = x + w // 2, y + h - 34
    c.burst(ex, ey, 10, 24, 8, ORANGE)
    c.disc(ex, ey, 7, YELLOW)
    # City blocks with lit windows, short so the sky stays visible.
    base = y + h - 10
    for bx, bw, bh in ((0, 34, 20), (40, 26, 16), (72, 30, 20),
                       (108, 24, 14), (138, 30, 18), (172, 26, 16)):
        c.fill(x + bx, base - bh, bw, bh, BLACK)
        for wy in range(base - bh + 5, base - 4, 9):
            for wx in range(x + bx + 5, x + bx + bw - 4, 9):
                c.fill(wx, wy, 3, 4, YELLOW)


def draw_saudi_art(c, x, y, w, h):
    """Riyadh towers at dusk, an interceptor meeting a missile."""
    c.fill(x, y, w, h, SKY)
    c.disc(x + w - 26, y + 24, 16, GOLD)
    # Towers of different heights, darkest in front.
    for bx, bw, bh in ((0, 30, 52), (36, 24, 68), (66, 34, 46),
                       (106, 26, 84), (138, 30, 58), (174, 24, 40)):
        c.fill(x + bx, y + h - bh, bw, bh, INK)
        for wy in range(y + h - bh + 6, y + h - 5, 10):
            for wx in range(x + bx + 5, x + bx + bw - 4, 9):
                c.fill(wx, wy, 3, 4, YELLOW)
    # Missile trail arcing down from the right, interceptor rising.
    c.line(x + w - 8, y + 34, x + 96, y + 78, WHITE)
    c.line(x + 22, y + h - 8, x + 96, y + 78, WHITE)
    c.burst(x + 96, y + 78, 10, 24, 8, ORANGE)
    c.disc(x + 96, y + 78, 7, YELLOW)
    c.fill(x + w - 16, y + 26, 10, 5, RED)
    c.fill(x + 16, y + h - 14, 10, 5, GREEN)


def draw_gaza_art(c, x, y, w, h):
    """A small clinic with a red cross, and a rising toll line."""
    c.fill(x, y, w, h, (232, 222, 198))
    # Clinic block.
    c.fill(x + 12, y + 16, 120, 30, WHITE)
    c.frame(x + 12, y + 16, 120, 30, INK, 2)
    c.fill(x + 12, y + 16, 120, 6, RED)
    for wx in (x + 22, x + 46, x + 70, x + 94, x + 114):
        c.fill(wx, y + 28, 10, 10, NAVY)
    # Red cross sign above the door.
    c.fill(x + 66, y + 2, 6, 12, RED)
    c.fill(x + 62, y + 5, 14, 6, RED)
    # A line chart climbing to the right, ending at the toll number.
    pts = [(x + 150, y + h - 16), (x + 180, y + h - 26), (x + 210, y + h - 22),
           (x + 240, y + h - 34), (x + 268, y + h - 44)]
    for (px, py), (qx, qy) in zip(pts, pts[1:]):
        c.line(px, py, qx, qy, GREEN)
    for px, py in pts:
        c.disc(px, py, 3, GREEN)
    draw_text(c, x + 150, y + 6, "MSF TOLL: 17", 1, RED)


def draw_aus_art(c, x, y, w, h):
    """Ballot box and a bar chart that climbs, then one red bar."""
    c.fill(x, y, w, h, (232, 222, 198))
    # Ballot box with a slot and a folded ballot going in.
    c.fill(x + 14, y + 12, 74, 30, NAVY)
    c.fill(x + 10, y + 8, 82, 6, RED)
    c.fill(x + 42, y + 10, 26, 3, BLACK)
    c.line(x + 48, y + 10, x + 56, y + 0, INK)
    c.line(x + 56, y + 0, x + 64, y + 6, INK)
    draw_text(c, x + 16, y + 22, "VOTE", 2, WHITE)
    # Bars: four rising, the last one red and tallest.
    bars = [(118, 12), (150, 18), (182, 24), (214, 32)]
    for i, (bx, bh) in enumerate(bars):
        colour = RED if i == 3 else NAVY
        c.fill(x + bx, y + h - 10 - bh, 22, bh, colour)
    c.hline(x + 110, y + h - 10, 140, INK, 2)
    draw_text(c, x + 118, y + 4, "SEATS", 1, INK)


def draw_taiwan_art(c, x, y, w, h):
    """Ballot paper, a warplane above, a warship below on the sea."""
    c.fill(x, y, w, h, SEA)
    # Ballot paper with a ticked box.
    c.fill(x + 12, y + 6, 84, 36, WHITE)
    c.frame(x + 12, y + 6, 84, 36, INK, 2)
    c.frame(x + 20, y + 12, 14, 14, INK, 2)
    c.line(x + 22, y + 19, x + 26, y + 24, RED)
    c.line(x + 26, y + 24, x + 33, y + 14, RED)
    c.fill(x + 42, y + 14, 44, 3, INK)
    c.fill(x + 42, y + 22, 34, 3, INK)
    c.fill(x + 42, y + 30, 44, 3, INK)
    # Warplane silhouette: fuselage, swept wings, tail.
    px, py = x + 150, y + 8
    c.fill(px, py + 4, 92, 5, INK)
    c.triangle(px + 30, py + 4, px + 52, py - 8, px + 62, py + 4, INK)
    c.triangle(px + 30, py + 9, px + 48, py + 20, px + 60, py + 9, INK)
    c.triangle(px + 78, py + 4, px + 92, py - 4, px + 94, py + 4, INK)
    c.fill(px + 8, py + 2, 6, 9, INK)
    # Warship: hull, deck house, mast, and a wake line.
    sx, sy = x + 140, y + h - 26
    c.fill(sx, sy, 120, 10, STEEL)
    c.triangle(sx, sy, sx + 118, sy, sx + 128, sy + 10, STEEL)
    c.fill(sx + 34, sy - 12, 44, 12, (52, 58, 70))
    c.vline(sx + 52, sy - 24, 12, INK, 3)
    c.fill(sx + 55, sy - 24, 14, 4, RED)
    c.hline(sx - 14, sy + 14, 150, WHITE, 2)
    draw_text(c, x + 12, y + h - 16, "33 PLANES - 8 SHIPS", 1, NAVY)

# ---------------------------------------------------------------------------
# Page layout
# ---------------------------------------------------------------------------

def story_panel(c, x, y, w, h, kicker, head, head_scale, body, art_fn, art_h):
    """One news panel: kicker, headline, body, illustration at the bottom."""
    c.fill(x, y, w, h, PANEL)
    c.frame(x, y, w, h, INK, 2)
    pad = 14
    draw_text(c, x + pad, y + 10, kicker, 1, RED)
    yy = y + 28
    line_h = CHAR_H * head_scale + 4
    for line in head:
        draw_text(c, x + pad, yy, line, head_scale, INK)
        yy += line_h
    yy += 2
    art_y = y + h - 8 - art_h
    body_line_h = CHAR_H * 2 + 3
    max_chars = max(1, (w - 2 * pad) // (CHAR_W * 2))
    for line in wrap_text(body, max_chars):
        if yy + body_line_h > art_y - 4:
            break
        draw_text(c, x + pad, yy, line, 2, INK)
        yy += body_line_h
    if art_fn is not None and art_h > 20:
        art_fn(c, x + pad, art_y, w - 2 * pad, art_h)


def draw_masthead(c):
    """Newspaper name, dateline row, and double rule."""
    draw_text_centred(c, PAGE_W // 2, 26, "THE DAILY WORLD", 7, INK)
    draw_text(c, MARGIN + 4, 92, "VOL. 1 - NO. 332", 1, INK)
    draw_text_centred(c, PAGE_W // 2, 90, "SATURDAY 28 NOVEMBER 2026", 2, INK)
    right = "WORLD EDITION"
    draw_text(c, PAGE_W - MARGIN - 4 - text_width(right, 1), 92,
              right, 1, INK)
    c.hline(MARGIN, 112, PAGE_W - 2 * MARGIN, INK, 3)
    c.hline(MARGIN, 118, PAGE_W - 2 * MARGIN, INK, 1)


def draw_lead(c, x, y, w, h):
    """Lead story: headline and body on the left, valley art on the right."""
    c.fill(x, y, w, h, PANEL)
    c.frame(x, y, w, h, INK, 2)
    left_w = 500
    draw_text(c, x + 16, y + 12, LEAD_KICKER, 1, RED)
    yy = y + 36
    for line in LEAD_HEAD:
        draw_text(c, x + 16, yy, line, 4, INK)
        yy += CHAR_H * 4 + 6
    c.hline(x + 16, yy + 4, left_w - 16, RULE, 2)
    body_y = yy + 12
    draw_paragraph(c, x + 16, body_y, left_w - 16, LEAD_BODY,
                   2, INK, leading=2)
    draw_lead_art(c, x + left_w + 20, y + 16, w - left_w - 36, h - 32)


def draw_ticker(c, x, y, w, h):
    """Dark ticker bar with the rest of the day's news."""
    c.fill(x, y, w, h, NAVY)
    c.frame(x, y, w, h, INK, 2)
    yy = y + 12
    for line in TICKER_LINES:
        draw_text(c, x + 16, yy, line, 2, WHITE)
        yy += CHAR_H * 2 + 8
    draw_text(c, x + 16, y + h - 22, TICKER_SMALL, 1, GOLD)


def build_page():
    """Compose the whole front page and return the canvas."""
    c = Canvas(PAGE_W, PAGE_H, PAPER)
    c.frame(8, 8, PAGE_W - 16, PAGE_H - 16, INK, 2)
    draw_masthead(c)

    # Lead story, full width.
    draw_lead(c, MARGIN, 130, PAGE_W - 2 * MARGIN, 256)

    # Second row: Ukraine and Saudi Arabia, side by side.
    row2_y, row2_h = 402, 272
    half = (PAGE_W - 2 * MARGIN - 20) // 2
    story_panel(c, MARGIN, row2_y, half, row2_h,
                STORY_UKRAINE_KICKER, STORY_UKRAINE_HEAD, 3,
                STORY_UKRAINE_BODY, draw_ukraine_art, 84)
    story_panel(c, MARGIN + half + 20, row2_y, half, row2_h,
                STORY_SAUDI_KICKER, STORY_SAUDI_HEAD, 3,
                STORY_SAUDI_BODY, draw_saudi_art, 84)

    # Third row: Gaza, Australia, Taiwan in three columns.
    row3_y, row3_h = 690, 184
    third = (PAGE_W - 2 * MARGIN - 2 * 12) // 3
    story_panel(c, MARGIN, row3_y, third, row3_h,
                STORY_GAZA_KICKER, STORY_GAZA_HEAD, 2,
                STORY_GAZA_BODY, draw_gaza_art, 48)
    story_panel(c, MARGIN + third + 12, row3_y, third, row3_h,
                STORY_AUS_KICKER, STORY_AUS_HEAD, 2,
                STORY_AUS_BODY, draw_aus_art, 48)
    story_panel(c, MARGIN + 2 * (third + 12), row3_y, third, row3_h,
                STORY_TAIWAN_KICKER, STORY_TAIWAN_HEAD, 2,
                STORY_TAIWAN_BODY, draw_taiwan_art, 48)

    # Ticker bar along the bottom.
    draw_ticker(c, MARGIN, 890, PAGE_W - 2 * MARGIN, 110)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = build_page()
    data = encode_png(canvas)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
