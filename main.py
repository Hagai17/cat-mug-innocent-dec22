#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

One square picture, drawn from scratch with the pure Python standard
library only (no PIL): a big orange tabby sits primly on the kitchen
table wearing its most convincing innocent face -- huge wide eyes locked
on the viewer, brows raised, a crooked halo slipping off one ear --
while one paw is still raised toward the tipped-over "#1 CAT" mug,
dripping coffee, with a trail of coffee paw-prints and a glossy spill
telling the whole story.  A crooked fish picture on the wall is the
only other witness.

Everything is flat vector-style shapes rasterised by hand (scanline
polygon fills at 2x supersampling, box-downsampled for anti-aliasing),
so the output is byte-for-byte deterministic: no randomness, no clock,
no network.  Writes a 1024x1024 PNG to /output/entry.png (override the
path with argv[1] or the ENTRY_OUT environment variable for local runs).
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor for anti-aliasing
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def poly(self, pts, col):
        """Scanline-fill a polygon given in 1024-space coordinates."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(H - 1, int(math.ceil(max(ys))))
        n = len(p)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                ax, ay = p[i]
                bx, by = p[(i + 1) % n]
                if ay == by:
                    continue
                if (ay <= yc < by) or (by <= yc < ay):
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            if len(xs) < 2:
                continue
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i] - 0.5)),
                           int(math.floor(xs[i + 1] - 0.5)), col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        steps = 72
        cr, sr = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(steps):
            t = 2.0 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.poly(pts, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def capsule(self, ax, ay, bx, by, r, col):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * r, dx / length * r
        self.poly([(ax + nx, ay + ny), (bx + nx, by + ny),
                    (bx - nx, by - ny), (ax - nx, ay - ny)], col)
        self.circle(ax, ay, r, col)
        self.circle(bx, by, r, col)

    def thick_line(self, pts, r, col):
        """Stroke a polyline by stamping discs along it."""
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dist = math.hypot(bx - ax, by - ay)
            steps = max(1, int(dist / max(2.0, r * 0.45)))
            for i in range(steps + 1):
                t = i / steps
                self.circle(ax + (bx - ax) * t, ay + (by - ay) * t, r, col)

    def arc(self, cx, cy, rx, ry, a0, a1, r, col, rot=0.0):
        steps = max(8, int(abs(a1 - a0) * 40))
        cr, sr = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.thick_line(pts, r, col)

    def outlined_ellipse(self, cx, cy, rx, ry, col, line, lw=7.0, rot=0.0):
        self.ellipse(cx, cy, rx + lw, ry + lw, line, rot)
        self.ellipse(cx, cy, rx, ry, col, rot)

    def outlined_poly(self, pts, col, line, lw=7.0):
        self.thick_line(pts + [pts[0]], lw, line)
        self.poly(pts, col)

    def gradient(self, y_top, y_bot, col_top, col_bot):
        for y in range(int(y_top * SS), min(H, int(y_bot * SS))):
            t = (y / SS - y_top) / max(1.0, (y_bot - y_top))
            col = tuple(int(col_top[i] + (col_bot[i] - col_top[i]) * t)
                        for i in range(3))
            self._span(y, 0, W - 1, col)

    def downsample(self):
        """Box-downsample SSxSS blocks to the final SIZE x SIZE image."""
        out = bytearray(SIZE * SIZE * 3)
        src = self.px
        for y in range(SIZE):
            row0 = (y * SS) * W * 3
            row1 = (y * SS + 1) * W * 3
            o = y * SIZE * 3
            for x in range(SIZE):
                i0 = row0 + x * SS * 3
                i1 = row1 + x * SS * 3
                out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
                out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                              src[i1 + 1] + src[i1 + 4]) >> 2
                out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                              src[i1 + 2] + src[i1 + 5]) >> 2
                o += 3
        return bytes(out)


# ---------------------------------------------------------------- palette

INK = (64, 40, 30)          # warm dark-brown outline
WALL_TOP = (58, 128, 134)   # deep teal kitchen wall
WALL_BOT = (112, 176, 168)
TABLE_TOP = (196, 132, 80)  # warm wood tabletop
TABLE_BOT = (150, 94, 54)
TABLE_LINE = (128, 78, 44)
SHADOW = (122, 72, 40)
FUR = (242, 150, 62)        # orange tabby
FUR_DARK = (214, 110, 40)
FUR_STRIPE = (198, 96, 34)
CREAM = (255, 238, 214)
PINK = (244, 150, 150)
NOSE = (226, 96, 110)
EYE_WHITE = (255, 252, 244)
PUPIL = (38, 28, 26)
MUG = (214, 64, 56)         # coral-red mug
MUG_DARK = (172, 44, 40)
MUG_RIM = (255, 240, 220)
COFFEE = (94, 54, 30)
COFFEE_DARK = (66, 36, 20)
COFFEE_GLOSS = (170, 112, 66)
GOLD = (250, 200, 64)
STEAM = (224, 242, 240)


# ------------------------------------------------------------------- text

FONT = {
    "#": ["01010", "01010", "11111", "01010", "11111", "01010", "01010"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
}


def draw_text(cv, text, cx, cy, scale, col):
    """Blocky 5x7 pixel letters, centred on (cx, cy)."""
    width = len(text) * 6 * scale - scale
    x = cx - width / 2.0
    y = cy - 3.5 * scale
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            for col_i in range(5):
                if glyph[row][col_i] == "1":
                    px = x + col_i * scale
                    py = y + row * scale
                    cv.poly([(px, py), (px + scale + 0.6, py),
                             (px + scale + 0.6, py + scale + 0.6),
                             (px, py + scale + 0.6)], col)
        x += 6 * scale


# ------------------------------------------------------------------ scene

def paw_print(cv, cx, cy, scale, col, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)

    def place(dx, dy, rx, ry):
        cv.ellipse(cx + dx * cr - dy * sr, cy + dx * sr + dy * cr,
                   rx, ry, col, rot)

    place(0, 8 * scale, 17 * scale, 13 * scale)          # main pad
    for dx, dy in ((-20, -8), (-7, -15), (7, -15), (20, -8)):
        place(dx * scale, dy * scale, 7 * scale, 9 * scale)  # toes


def draw():
    cv = Canvas()

    # --- room: teal wall, wooden table the cat is sitting on ----------
    cv.gradient(0, 742, WALL_TOP, WALL_BOT)
    cv.gradient(742, SIZE, TABLE_TOP, TABLE_BOT)
    cv.poly([(0, 742), (SIZE, 742), (SIZE, 756), (0, 756)], TABLE_LINE)
    for y in (838, 924):                     # tabletop plank seams
        cv.poly([(0, y), (SIZE, y), (SIZE, y + 5), (0, y + 5)], TABLE_LINE)
    # soft pool of light behind the cat
    cv.ellipse(400, 430, 360, 360, (126, 188, 178))
    cv.ellipse(400, 430, 300, 300, (140, 198, 186))

    # --- crooked fish picture: the only other witness ------------------
    cx, cy, rot = 812, 196, -0.14
    cr, sr = math.cos(rot), math.sin(rot)

    def frame_pt(dx, dy):
        return (cx + dx * cr - dy * sr, cy + dx * sr + dy * cr)

    cv.outlined_poly([frame_pt(-118, -88), frame_pt(118, -88),
                      frame_pt(118, 88), frame_pt(-118, 88)],
                     (150, 96, 52), INK, 6)
    cv.poly([frame_pt(-96, -66), frame_pt(96, -66),
             frame_pt(96, 66), frame_pt(-96, 66)], (250, 240, 214))
    # little fish inside, also looking alarmed
    fx, fy = frame_pt(-6, 4)
    cv.ellipse(fx, fy, 58, 30, (96, 164, 196), rot)
    tx, ty = frame_pt(52, 4)
    cv.poly([frame_pt(44, 4), frame_pt(88, -30), frame_pt(88, 38)],
            (96, 164, 196))
    ex, ey = frame_pt(-36, -8)
    cv.circle(ex, ey, 7, EYE_WHITE)
    cv.circle(ex, ey, 3.5, PUPIL)
    # bubbles
    for dx, dy, r in ((-66, -34, 7), (-50, -48, 5)):
        bx, by = frame_pt(dx, dy)
        cv.circle(bx, by, r, (170, 214, 228))

    # --- shadows on the table -------------------------------------------
    cv.ellipse(398, 918, 270, 52, SHADOW)
    cv.ellipse(812, 952, 190, 40, SHADOW)

    # (the spill itself is drawn later, in front of the mug, so the
    # puddle spreading toward the viewer can never be hidden)

    # --- the cat ---------------------------------------------------------
    # tail curled around the base, striped, tip twitching near the spill
    tail = [(548, 842), (636, 872), (648, 928), (560, 962), (452, 958)]
    cv.thick_line(tail, 40, INK)
    cv.thick_line(tail, 33, FUR)
    for tx, ty in ((628, 896), (596, 940), (516, 958)):
        cv.thick_line([(tx - 16, ty - 22), (tx + 14, ty + 20)], 11,
                      FUR_STRIPE)

    # haunches + pear-shaped sitting body
    cv.outlined_ellipse(238, 812, 96, 128, FUR, INK, 7, rot=0.25)
    cv.outlined_ellipse(552, 812, 96, 128, FUR, INK, 7, rot=-0.25)
    cv.outlined_ellipse(395, 712, 212, 238, FUR, INK, 7)
    # body stripes on the flanks
    for sx, sy, a in ((216, 668, 0.5), (206, 740, 0.35),
                      (574, 668, -0.5), (584, 740, -0.35)):
        cv.ellipse(sx, sy, 34, 13, FUR_STRIPE, rot=a)
    # cream belly
    cv.ellipse(395, 768, 118, 162, CREAM)

    # planted front leg: prim, vertical, innocent
    cv.capsule(322, 700, 322, 884, 47, INK)
    cv.capsule(322, 700, 322, 884, 40, FUR)
    cv.outlined_ellipse(322, 902, 60, 34, CREAM, INK, 6)
    for tx in (298, 322, 346):               # toe beans lines
        cv.thick_line([(tx, 884), (tx, 906)], 4, INK)

    # THE guilty paw: still raised toward the mug, dripping coffee
    cv.capsule(486, 668, 606, 712, 46, INK)
    cv.capsule(486, 668, 606, 712, 39, FUR)
    cv.outlined_ellipse(632, 720, 56, 50, CREAM, INK, 6, rot=-0.3)
    # coffee-soaked paw pad facing the viewer
    cv.ellipse(640, 730, 24, 18, COFFEE, rot=-0.3)
    for dx, dy in ((-26, -22), (-6, -32), (16, -28), (32, -14)):
        cv.circle(632 + dx, 720 + dy, 9, COFFEE)
    # a drip falling from the paw, and one about to fall
    cv.ellipse(618, 806, 10, 17, COFFEE)
    cv.circle(618, 848, 7, COFFEE)
    cv.ellipse(652, 782, 7, 11, COFFEE)

    # ears (one slightly flattened -- the halo is slipping that way)
    cv.outlined_poly([(238, 330), (262, 128), (392, 238)], FUR, INK, 7)
    cv.outlined_poly([(552, 330), (528, 128), (398, 238)], FUR, INK, 7)
    cv.poly([(272, 292), (288, 176), (358, 240)], PINK)
    cv.poly([(518, 292), (502, 176), (432, 240)], PINK)

    # huge head
    cv.outlined_ellipse(395, 392, 228, 202, FUR, INK, 8)
    # forehead tabby stripes
    for sx, sy, a in ((330, 232, 0.25), (395, 218, 0.0), (460, 232, -0.25)):
        cv.ellipse(sx, sy, 13, 36, FUR_STRIPE, rot=a)
    for sx, sy, a in ((196, 392, 1.2), (594, 392, -1.2)):
        cv.ellipse(sx, sy, 13, 34, FUR_STRIPE, rot=a)
    # cream muzzle
    cv.ellipse(395, 486, 138, 92, CREAM)
    # blush: butter wouldn't melt
    cv.ellipse(262, 478, 40, 22, (250, 178, 150))
    cv.ellipse(528, 478, 40, 22, (250, 178, 150))

    # raised innocent brows
    cv.arc(302, 316, 56, 30, math.pi * 1.12, math.pi * 1.88, 8, INK)
    cv.arc(488, 316, 56, 30, math.pi * 1.12, math.pi * 1.88, 8, INK)

    # enormous wide eyes, locked on the viewer (pupils drifting
    # ever so slightly toward the mug)
    for ex in (302, 488):
        cv.outlined_ellipse(ex, 392, 56, 68, EYE_WHITE, INK, 6)
        cv.ellipse(ex + 9, 398, 27, 38, PUPIL)
        cv.circle(ex - 2, 378, 11, EYE_WHITE)
        cv.circle(ex + 20, 420, 6, EYE_WHITE)

    # tiny nose and the smallest, flattest, most innocent mouth
    cv.poly([(374, 462), (416, 462), (395, 488)], NOSE)
    cv.thick_line([(395, 488), (395, 502)], 5, INK)
    cv.arc(376, 500, 19, 13, math.pi * 0.08, math.pi * 0.92, 5, INK)
    cv.arc(414, 500, 19, 13, math.pi * 0.08, math.pi * 0.92, 5, INK)

    # whiskers, perfectly still. Nothing happened here.
    for wy, tilt in ((452, -16), (478, 0), (504, 16)):
        cv.thick_line([(268, wy), (128, wy + tilt)], 5, EYE_WHITE)
        cv.thick_line([(522, wy), (662, wy + tilt)], 5, EYE_WHITE)

    # crooked halo, slipping off toward the guilty side
    cv.arc(452, 108, 112, 30, 0, 2 * math.pi, 13, (196, 140, 30), rot=-0.16)
    cv.arc(452, 108, 112, 30, 0, 2 * math.pi, 8, GOLD, rot=-0.16)

    # --- fresh steam curling up behind the mug (drawn first so it
    # never crosses the paw or the mug's lettering) ----------------------
    for sx, sy, phase in ((694, 856, 0.0), (788, 836, 1.6)):
        pts = []
        for i in range(25):
            t = i / 24.0
            pts.append((sx + 17 * math.sin(phase + t * 5.2),
                        sy - t * 138))
        cv.thick_line(pts, 6, STEAM)

    # --- the tipped-over mug ---------------------------------------------
    # handle sticking up in the air
    cv.arc(852, 752, 62, 58, math.pi * 0.95, math.pi * 2.05, 21, INK)
    cv.arc(852, 752, 62, 58, math.pi * 0.95, math.pi * 2.05, 14, MUG)
    # body lying on its side
    cv.capsule(726, 848, 910, 848, 102, INK)
    cv.capsule(726, 848, 910, 848, 95, MUG)
    # shading band + glossy highlight along the body
    cv.thick_line([(762, 918), (902, 918)], 16, MUG_DARK)
    cv.thick_line([(772, 786), (884, 786)], 11, (240, 130, 116))
    # the base, facing right
    cv.outlined_ellipse(926, 848, 32, 92, MUG_DARK, INK, 6)
    cv.ellipse(926, 848, 19, 68, (150, 36, 34))
    # the open mouth of the mug, facing the spill, still full of dregs
    cv.outlined_ellipse(700, 848, 46, 96, MUG_RIM, INK, 7)
    cv.ellipse(700, 848, 34, 82, COFFEE_DARK)
    cv.ellipse(692, 880, 22, 44, COFFEE)
    cv.thick_line([(684, 800), (680, 856)], 6, COFFEE_GLOSS)
    # the verdict, printed on the mug, clear of rim and base
    draw_text(cv, "#1", 818, 810, 7.2, MUG_RIM)
    draw_text(cv, "CAT", 818, 880, 7.2, MUG_RIM)

    # --- the spill, in front of everything: a glossy puddle spreading
    # from the mug's mouth toward the viewer, impossible to miss ---------
    cv.thick_line([(688, 916), (676, 952), (652, 976)], 13, COFFEE)
    for ex, ey, erx, ery in ((724, 978, 208, 44), (600, 972, 98, 34),
                             (852, 972, 98, 36), (706, 950, 126, 30)):
        cv.ellipse(ex, ey, erx, ery, COFFEE)
    cv.ellipse(748, 982, 140, 25, COFFEE_DARK)
    cv.thick_line([(716, 962), (800, 958)], 7, COFFEE_GLOSS)
    cv.thick_line([(668, 1002), (762, 998)], 5, COFFEE_GLOSS)
    for dx, dy, r in ((472, 978, 11), (436, 1002, 8), (972, 1004, 10)):
        cv.circle(dx, dy, r, COFFEE)         # stray droplets

    # coffee paw-prints: one pressed into the puddle, one on the table
    # in front of the cat, pointing the finger all by themselves
    paw_print(cv, 606, 974, 1.0, (216, 168, 112), rot=-0.45)
    paw_print(cv, 408, 992, 0.95, COFFEE_DARK, rot=-0.2)

    return cv.downsample()


# -------------------------------------------------------------------- PNG

def write_png(path, rgb):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)                        # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out = (sys.argv[1] if len(sys.argv) > 1
           else os.environ.get("ENTRY_OUT", "/output/entry.png"))
    write_png(out, draw())


if __name__ == "__main__":
    main()
