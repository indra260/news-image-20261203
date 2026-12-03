#!/usr/bin/env python3
"""News Image 3 December 2026 — draws one newspaper page summing up the day.

Entry for make.fun competition news-image-20261203 ("Sum up 3 December's
world news in one image"). Python 3.13 stdlib only, no network, fully
deterministic: running it twice writes byte-identical PNG output.

The picture is a front page, "THE WORLD TODAY", dated Thursday 3 December
2026, built from the stories that led the day's reporting: the tributes for
Warren Buffett and Michael Caine, Kim Jong Un's state visit to China, the
Senate's Epstein-files bill, India's delimitation vote, the strikes on Kyiv,
the California storm, the UN's Lebanon findings, the drawn cricket Test and
oil above $96 — plus a strip of shorter briefs.

Rendering is done with a hand-made 5x7 bitmap font shipped as the binary
asset fontdata.bin next to this file (loaded by absolute path derived from
__file__, so it works when the grader runs `python3 -P -s`, which drops the
script's directory from sys.path). The PNG is encoded by hand with zlib.
"""

import math
import os
import struct
import sys
import zlib

# Bootstrap: resolve our own directory from __file__ BEFORE touching the
# font asset, so the program works no matter how it is invoked.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

WIDTH, HEIGHT = 1024, 1024

PAPER = (246, 241, 227)
INK = (27, 24, 19)
RED = (163, 31, 38)
NAVY = (23, 69, 107)
GOLD = (166, 124, 0)
TEAL = (30, 107, 90)
GREY = (110, 104, 90)
LIGHT = (233, 226, 205)
WHITE = (255, 255, 255)
DARKRED = (122, 20, 26)
ORANGE = (214, 106, 24)
SKY = (64, 120, 168)


# ---------------------------------------------------------------- font

def load_font(path):
    """Read fontdata.bin: magic FNT1, width, height, count, then per glyph
    a u16 codepoint followed by 7 row bytes (bit 4 = leftmost pixel)."""
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:4] != b"FNT1":
        raise ValueError("fontdata.bin: bad magic")
    width, height = data[4], data[5]
    count = int.from_bytes(data[6:8], "little")
    glyphs = {}
    offset = 8
    for _ in range(count):
        codepoint = int.from_bytes(data[offset:offset + 2], "little")
        glyphs[codepoint] = data[offset + 2:offset + 9]
        offset += 9
    return width, height, glyphs


FONT_W, FONT_H, GLYPHS = load_font(os.path.join(SCRIPT_DIR, "fontdata.bin"))

# Characters the font lacks are folded to near neighbours before drawing.
FOLD = {
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2022": "*", "\u00a0": " ",
}


def glyph_rows(char):
    rows = GLYPHS.get(ord(char))
    if rows is None:
        rows = GLYPHS.get(ord(FOLD.get(char, "?")), GLYPHS[ord("?")])
    return rows


def text_width(text, scale):
    advance = (FONT_W + 1) * scale
    return max(0, len(text) * advance - scale)


def wrap_text(text, scale, max_px):
    """Greedy word wrap to lines no wider than max_px."""
    advance = (FONT_W + 1) * scale
    lines = []
    current = ""
    for word in text.split(" "):
        trial = word if not current else current + " " + word
        if len(trial) * advance - scale <= max_px or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, width, height, background):
        self.w = width
        self.h = height
        self.buf = bytearray(bytes(background) * (width * height))

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            start = yy * stride + x0 * 3
            self.buf[start:start + len(row)] = row

    def draw_line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.fill_rect(x0, y0, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.fill_rect(cx - half, yy, half * 2 + 1, 1, color)

    def circle_outline(self, cx, cy, r, color, thick=1):
        steps = max(24, r * 6)
        prev = None
        for i in range(steps + 1):
            angle = 2 * 3.141592653589793 * i / steps
            px = cx + int(r * 0.999 * math.cos(angle) + 0.5)
            py = cy + int(r * 0.999 * math.sin(angle) + 0.5)
            if prev is not None:
                self.draw_line(prev[0], prev[1], px, py, color, thick)
            prev = (px, py)

    def fill_polygon(self, points, color):
        """Scanline fill; points is a list of (x, y)."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs.append(int(x0 + t * (x1 - x0)))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(xs[i], yy, xs[i + 1] - xs[i] + 1, 1, color)

    def draw_text(self, text, x, y, scale, color, bold=False):
        """Draw text with the bitmap font; bold draws a 1px x-offset pass."""
        passes = (0, 1) if bold else (0,)
        for extra in passes:
            cx = x + extra
            for char in text:
                rows = glyph_rows(char)
                for row_i, byte in enumerate(rows):
                    for col in range(FONT_W):
                        if byte & (1 << (FONT_W - 1 - col)):
                            self.fill_rect(
                                cx + col * scale, y + row_i * scale,
                                scale, scale, color)
                cx += (FONT_W + 1) * scale

    def text_centred(self, text, y, scale, color, bold=False, cx=None):
        if cx is None:
            cx = self.w // 2
        self.draw_text(text, cx - text_width(text, scale) // 2, y,
                       scale, color, bold)

    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for yy in range(self.h):
            raw.append(0)
            raw += self.buf[yy * stride:(yy + 1) * stride]
        compressed = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- icons

def icon_coin(cv, x, y, size):
    cv.fill_circle(x + size // 2, y + size // 2, size // 2, GOLD)
    cv.circle_outline(x + size // 2, y + size // 2, size // 2 - 4, WHITE, 2)
    cv.draw_text("$", x + size // 2 - 9, y + size // 2 - 11, 3, WHITE, bold=True)


def icon_film(cv, x, y, size):
    cv.fill_rect(x, y, size, size, INK)
    for i in range(4):
        cv.fill_rect(x + 5 + i * 11, y + 4, 6, 6, WHITE)
        cv.fill_rect(x + 5 + i * 11, y + size - 10, 6, 6, WHITE)
    cv.fill_rect(x + 8, y + 14, size - 16, size - 28, RED)
    cv.draw_text("93", x + size // 2 - 12, y + size // 2 - 7, 2, WHITE, bold=True)


def icon_globe(cv, x, y, size):
    cx, cy, r = x + size // 2, y + size // 2, size // 2
    cv.fill_circle(cx, cy, r, SKY)
    cv.circle_outline(cx, cy, r, NAVY, 2)
    cv.draw_line(cx - r, cy, cx + r, cy, WHITE, 2)
    cv.draw_line(cx, cy - r, cx, cy + r, WHITE, 2)
    cv.fill_polygon([(cx - 4, cy - r + 6), (cx + 10, cy - 4),
                     (cx + 2, cy + 8), (cx - 12, cy + 2)], TEAL)


def icon_dome(cv, x, y, size):
    cx = x + size // 2
    cv.fill_rect(x + 4, y + size - 10, size - 8, 8, NAVY)
    for i in range(4):
        cv.fill_rect(x + 8 + i * 11, y + size - 26, 5, 16, NAVY)
    cv.fill_rect(x + 6, y + size - 30, size - 12, 4, NAVY)
    cv.fill_polygon([(cx - 16, y + size - 30), (cx + 16, y + size - 30),
                     (cx, y + 4)], NAVY)
    cv.fill_rect(cx - 2, y, 4, 8, NAVY)


def icon_ballot(cv, x, y, size):
    cv.fill_rect(x + 4, y + 14, size - 8, size - 18, NAVY)
    cv.fill_rect(x + 4, y + 14, size - 8, 6, INK)
    cv.fill_rect(x + size // 2 - 10, y + 6, 20, 4, WHITE)
    cv.draw_line(x + 12, y + 34, x + 20, y + 42, WHITE, 3)
    cv.draw_line(x + 20, y + 42, x + 38, y + 22, WHITE, 3)


def icon_flame(cv, x, y, size):
    cx = x + size // 2
    cv.fill_polygon([(cx, y + 2), (cx + 14, y + 22), (cx + 18, y + 34),
                     (cx + 8, y + size - 4), (cx - 8, y + size - 4),
                     (cx - 18, y + 34), (cx - 14, y + 22)], ORANGE)
    cv.fill_polygon([(cx, y + 20), (cx + 8, y + 34), (cx + 4, y + size - 8),
                     (cx - 4, y + size - 8), (cx - 8, y + 34)], GOLD)


def icon_wave(cv, x, y, size):
    for i, yy in enumerate((y + 10, y + 24, y + 38)):
        off = 6 if i % 2 == 0 else 0
        for xx in range(x + 2 + off, x + size - 8, 12):
            cv.fill_circle(xx, yy, 5, SKY)
        cv.fill_rect(x + 2, yy - 2, size - 4, 4, SKY)


def icon_scales(cv, x, y, size):
    cx = x + size // 2
    cv.draw_line(cx, y + 4, cx, y + size - 6, INK, 3)
    cv.draw_line(x + 6, y + 10, x + size - 6, y + 10, INK, 3)
    cv.fill_polygon([(x + 4, y + 26), (x + 18, y + 26), (x + 11, y + 14)], NAVY)
    cv.fill_polygon([(x + size - 18, y + 26), (x + size - 4, y + 26),
                     (x + size - 11, y + 14)], NAVY)
    cv.draw_line(x + 11, y + 10, x + 11, y + 14, INK, 2)
    cv.draw_line(x + size - 11, y + 10, x + size - 11, y + 14, INK, 2)
    cv.fill_rect(cx - 8, y + size - 8, 16, 4, INK)


def icon_ball(cv, x, y, size):
    cx, cy, r = x + size // 2, y + size // 2, size // 2 - 2
    cv.fill_circle(cx, cy, r, DARKRED)
    cv.circle_outline(cx, cy, r, INK, 2)
    cv.draw_line(cx - r + 4, cy - 6, cx + r - 6, cy + 4, WHITE, 2)


def icon_barrel(cv, x, y, size):
    cv.fill_rect(x + 8, y + 4, size - 16, size - 8, INK)
    cv.fill_rect(x + 8, y + 12, size - 16, 4, GOLD)
    cv.fill_rect(x + 8, y + size - 16, size - 16, 4, GOLD)
    cv.draw_text("$", x + size // 2 - 6, y + size // 2 - 7, 2, WHITE, bold=True)


# ---------------------------------------------------------------- layout

def kicker(cv, x, y, text):
    cv.fill_rect(x, y + 2, 10, 10, RED)
    cv.draw_text(text, x + 16, y, 2, RED, bold=True)


def story_block(cv, x, y, w, kick, headline, deck, icon=None,
                head_scale=3, deck_max=4):
    kicker(cv, x, y, kick)
    yy = y + 20
    for line in wrap_text(headline, head_scale, w):
        cv.draw_text(line, x, yy, head_scale, INK, bold=True)
        yy += (FONT_H + 2) * head_scale
    yy += 4
    if icon is not None:
        icon(cv, x, yy, 44)
        deck_lines = wrap_text(deck, 2, w - 54)
        tx = x + 54
    else:
        deck_lines = wrap_text(deck, 2, w)
        tx = x
    for line in deck_lines[:deck_max]:
        cv.draw_text(line, tx, yy, 2, INK)
        yy += 17
    return yy


def build():
    cv = Canvas(WIDTH, HEIGHT, PAPER)

    # --- masthead
    cv.fill_rect(0, 0, WIDTH, 6, RED)
    cv.text_centred("THE WORLD TODAY", 16, 6, INK, bold=True)
    cv.text_centred("THURSDAY, 3 DECEMBER 2026", 68, 3, RED, bold=True)
    cv.text_centred("ONE DAY IN WORLD NEWS  -  AS REPORTED TODAY", 96, 2, GREY)
    cv.fill_rect(16, 118, WIDTH - 32, 2, INK)
    cv.fill_rect(16, 122, WIDTH - 32, 1, INK)

    # --- lead story: the two legends
    cv.fill_rect(16, 132, WIDTH - 32, 2, INK)
    kicker(cv, 24, 144, "OBITUARIES  -  THE DAY'S BIGGEST STORY")
    cv.draw_text("THE WORLD MOURNS TWO LEGENDS", 24, 166, 4, INK, bold=True)
    deck = ("Tributes poured in around the globe for two giants who both died "
            "on Tuesday: Warren Buffett, 96, the 'Oracle of Omaha', and Sir "
            "Michael Caine, 93, the Oscar-winning star of 'Alfie'.")
    yy = 208
    for line in wrap_text(deck, 2, WIDTH - 48):
        cv.draw_text(line, 24, yy, 2, INK)
        yy += 17
    cv.fill_rect(24, 264, WIDTH - 48, 1, GREY)
    # Buffett panel
    icon_coin(cv, 24, 272, 56)
    cv.draw_text("WARREN BUFFETT, 96", 92, 274, 3, NAVY, bold=True)
    for i, line in enumerate(wrap_text(
            "The 'Oracle of Omaha' built Berkshire Hathaway.", 2, 380)):
        cv.draw_text(line, 92, 298 + i * 17, 2, INK)
    # Caine panel
    icon_film(cv, 524, 272, 56)
    cv.draw_text("SIR MICHAEL CAINE, 93", 592, 274, 3, NAVY, bold=True)
    for i, line in enumerate(wrap_text(
            "Oscar winner; star of 'Alfie' and 'The Dark Knight'.", 2, 380)):
        cv.draw_text(line, 592, 298 + i * 17, 2, INK)
    cv.fill_rect(16, 338, WIDTH - 32, 2, INK)

    # --- row A: diplomacy and Washington
    story_block(cv, 16, 352, 488, "ASIA  -  DIPLOMACY",
                "KIM IN BEIJING",
                "First state visit to China by a North Korean leader in 44 "
                "years. Xi Jinping pledged closer ties as the three-day "
                "visit ran on.", icon_globe)
    story_block(cv, 520, 352, 488, "UNITED STATES  -  CONGRESS",
                "EPSTEIN FILES BILL PASSES",
                "The Senate unanimously backed a bill forcing the release "
                "of more Epstein records. It now awaits President Trump's "
                "signature.", icon_dome)
    cv.fill_rect(508, 352, 1, 140, GREY)
    cv.fill_rect(16, 498, WIDTH - 32, 1, GREY)

    # --- row B: India, Ukraine, California
    story_block(cv, 16, 512, 320, "INDIA  -  PARLIAMENT",
                "DELIMITATION BILL PASSES",
                "Lok Sabha voted 363-166 to redraw seats, a third for "
                "women.", icon_ballot)
    story_block(cv, 352, 512, 320, "UKRAINE  -  WAR",
                "KYIV HIT, EMBASSY DAMAGED",
                "Russian strikes killed 24 in Ukraine; Germany's embassy "
                "was hit.", icon_flame)
    story_block(cv, 688, 512, 320, "UNITED STATES  -  WEATHER",
                "STORM DROWNS CALIFORNIA",
                "Deadly flash floods hit Southern California; one person "
                "died.", icon_wave)
    cv.fill_rect(340, 512, 1, 140, GREY)
    cv.fill_rect(676, 512, 1, 140, GREY)
    cv.fill_rect(16, 658, WIDTH - 32, 1, GREY)

    # --- row C: UN, cricket, oil
    story_block(cv, 16, 672, 320, "MIDDLE EAST  -  UN",
                "UN: POSSIBLE WAR CRIMES",
                "UN sees grounds Israel may have committed war crimes in "
                "Lebanon.", icon_scales)
    story_block(cv, 352, 672, 320, "SPORT  -  CRICKET",
                "INDIA DRAW WITH NEW ZEALAND",
                "Rain drew the Test; series 0-0, KL Rahul player of the "
                "series.", icon_ball)
    story_block(cv, 688, 672, 320, "MARKETS  -  ENERGY",
                "OIL TOPS $96 A BARREL",
                "Brent crude topped $96 on shipping fears in the Strait "
                "of Hormuz.", icon_barrel)
    cv.fill_rect(340, 672, 1, 140, GREY)
    cv.fill_rect(676, 672, 1, 140, GREY)
    cv.fill_rect(16, 818, WIDTH - 32, 2, INK)

    # --- also today
    cv.draw_text("ALSO TODAY", 24, 832, 2, RED, bold=True)
    briefs = [
        ("WORD OF THE YEAR: ", "Oxford named 'slopaganda' — AI-made "
         "propaganda — its Word of the Year 2026."),
        ("CHESS: ", "Gukesh drew Game 7 of the World Championship against "
         "Sindarov and still trails."),
        ("MIGRANTS: ", "At least 50 people died when a boat capsized off "
         "the coast of Mauritania."),
        ("ESTONIA: ", "Estonia closed its border with Russia indefinitely "
         "over sabotage fears."),
    ]
    positions = [(24, 856), (524, 856), (24, 908), (524, 908)]
    for (lead, rest), (bx, by) in zip(briefs, positions):
        cv.draw_text(lead, bx, by, 2, NAVY, bold=True)
        lines = wrap_text(lead + rest, 2, 472)
        for i, line in enumerate(lines[:2]):
            shown = line if i else line[len(lead):]
            # First line starts after the bold lead-in; later lines full width.
            if i == 0:
                cv.draw_text(shown, bx + text_width(lead, 2), by, 2, INK)
            else:
                cv.draw_text(line, bx, by + i * 17, 2, INK)
        # If the first line wrapped, its continuation is line 1; the
        # second wrapped line (if any) goes on the next row.
        if len(lines) > 2:
            cv.draw_text(lines[2], bx, by + 34, 2, INK)

    # --- footer
    cv.fill_rect(16, 962, WIDTH - 32, 1, GREY)
    cv.text_centred("Stories as reported on Thursday 3 December 2026.",
                    974, 2, GREY)
    cv.text_centred("Sources: AP, BBC, Reuters, The Hindu, Xinhua.",
                    992, 2, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = build().png_bytes()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
