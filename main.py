#!/usr/bin/env python3.13
"""Deny Everything - editorial cartoon of a golden retriever sitting
proudly in the middle of an exploded sofa cushion.
Pure Python 3.13 standard library. Draws 1024x1024 RGB and writes a
PNG to /output/entry.png using its own zlib-based encoder.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
BG      = (233, 188, 98)    # warm tan background
SHADOW  = (205, 158, 66)    # ground shadow
INK     = (28, 22, 18)      # confident black outline
CUSH    = (240, 154, 51)    # cushion orange (top)
CUSH_D  = (216, 126, 31)    # cushion orange (front / dark)
CUSH_DD = (186, 104, 24)    # torn flap dark orange
DOG     = (242, 184, 75)    # golden retriever
DOG_D   = (217, 142, 43)    # darker gold (ears, shading)
DOG_L   = (250, 214, 140)   # cream chest
MUZZLE  = (252, 226, 170)   # cream muzzle
NOSE    = (43, 32, 24)
EYE     = (46, 32, 22)
FLUFF   = (255, 255, 255)
FLUFF_S = (226, 226, 226)   # fluff shading
BUBBLE  = (255, 255, 255)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _idx(self, x, y):
        return (y * W + x) * 3

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = self._idx(x, y)
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def hline(self, x0, x1, y, c):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = self._idx(x0, y)
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(c) * n

    def fill(self, c):
        self.px[:] = bytes(c) * (W * H)

    # --- filled polygon (scanline) --------------------------------------
    def poly(self, pts, fill):
        pts = [(int(round(x)), int(round(y))) for x, y in pts]
        if len(pts) < 3:
            return
        edges = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if y0 == y1:
                continue
            edges.append((min(y0, y1), max(y0, y1), x0, y0, x1, y1))
        if not edges:
            return
        ymin = min(e[0] for e in edges)
        ymax = max(e[1] for e in edges)
        for y in range(max(0, ymin), min(H, ymax + 1)):
            xs = []
            for (ya, yb, x0, y0, x1, y1) in edges:
                if ya <= y < yb:
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, fill)

    def poly_outline(self, pts, color, width=5):
        n = len(pts)
        for i in range(n):
            self.line(pts[i][0], pts[i][1], pts[(i + 1) % n][0],
                      pts[(i + 1) % n][1], color, width)

    # --- filled ellipse ---------------------------------------------------
    def ellipse(self, cx, cy, rx, ry, fill, outline=None, ow=5):
        if outline is not None:
            self._ellipse_fill(cx, cy, rx + ow, ry + ow, outline)
        self._ellipse_fill(cx, cy, rx, ry, fill)

    def _ellipse_fill(self, cx, cy, rx, ry, c):
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            self.hline(int(math.ceil(cx - dx)), int(math.floor(cx + dx)), y, c)

    def circle(self, cx, cy, r, fill, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, fill, outline, ow)

    # --- thick line (circle stamps) ---------------------------------------
    def line(self, x0, y0, x1, y1, color, width=5):
        r = max(1, width // 2)
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1, r // 2)))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self._ellipse_fill(int(round(x)), int(round(y)), r, r, color)

    def polyline(self, pts, color, width=5):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      color, width)

    # --- bezier ------------------------------------------------------------
    def bezier(self, p0, p1, p2, p3, steps=24):
        out = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
                 + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
            y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
                 + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
            out.append((x, y))
        return out

    def arc(self, cx, cy, rx, ry, a0, a1, steps=24):
        return [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
                 cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
                for i in range(steps + 1)]


# ---------------------------------------------------------------- fluff
def puff(cv, cx, cy, r, ow=4):
    """A cartoon stuffing puff: cluster of circles, black outline."""
    blobs = [(0.00, 0.00, 0.62), (-0.55, 0.10, 0.45), (0.55, 0.08, 0.48),
             (-0.30, -0.42, 0.45), (0.32, -0.40, 0.46), (-0.15, 0.42, 0.42),
             (0.20, 0.44, 0.40), (-0.72, -0.25, 0.32), (0.74, -0.22, 0.33)]
    for dx, dy, rr in blobs:
        cv.circle(int(cx + dx * r), int(cy + dy * r), int(rr * r) + ow,
                  INK)
    for dx, dy, rr in blobs:
        cv.circle(int(cx + dx * r), int(cy + dy * r), int(rr * r), FLUFF)
    # soft grey shading at the bottom
    cv.circle(int(cx + 0.15 * r), int(cy + 0.40 * r), int(0.20 * r), (238, 238, 238))
    cv.circle(int(cx - 0.25 * r), int(cy + 0.42 * r), int(0.15 * r), (238, 238, 238))


def burst_lines(cv, cx, cy, r, n=7):
    """Short black speed dashes radiating from a burst point."""
    for i in range(n):
        a = math.pi * 2 * i / n + 0.35
        x0 = cx + math.cos(a) * r
        y0 = cy + math.sin(a) * r
        x1 = cx + math.cos(a) * (r + 26)
        y1 = cy + math.sin(a) * (r + 26)
        cv.line(x0, y0, x1, y1, INK, 4)


# ---------------------------------------------------------------- tiny font
# 5x7 bitmaps, rows top to bottom, '1' = ink
FONT = {
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    't': ["00100", "00100", "01110", "00100", "00100", "00100", "00110"],
    'w': ["00000", "00000", "10101", "10101", "10101", "11011", "10101"],
    'a': ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    's': ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    'n': ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    'm': ["00000", "00000", "11010", "10101", "10101", "10101", "10101"],
    'e': ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(cv, text, x, y, scale=3, color=INK):
    cx = x
    for ch in text:
        g = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col in range(5):
                if g[row][col] == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            cv.set(cx + col * scale + dx,
                                   y + row * scale + dy, color)
        cx += 6 * scale


def text_width(text, scale=3):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------- drawing
def draw(cv):
    cv.fill(BG)

    # ---- speech bubble, top left -------------------------------------
    bx0, by0, bx1, by1 = 44, 52, 352, 152
    cv.poly([(bx0 + 28, by0), (bx1 - 28, by0), (bx1, by0 + 28),
             (bx1, by1 - 28), (bx1 - 28, by1), (bx0 + 28, by1),
             (bx0, by1 - 28), (bx0, by0 + 28)], BUBBLE)
    cv.poly_outline([(bx0 + 28, by0), (bx1 - 28, by0), (bx1, by0 + 28),
                     (bx1, by1 - 28), (bx1 - 28, by1), (bx0 + 28, by1),
                     (bx0, by1 - 28), (bx0, by0 + 28)], INK, 5)
    # bubble tail pointing at the dog
    cv.poly([(218, 148), (300, 148), (392, 216)], BUBBLE)
    cv.line(218, 148, 392, 216, INK, 5)
    cv.line(300, 148, 392, 216, INK, 5)
    msg = "It wasn't me."
    draw_text(cv, msg, bx0 + (bx1 - bx0 - text_width(msg, 4)) // 2,
              by0 + 34, scale=4)

    # ---- ground shadow -------------------------------------------------
    cv.ellipse(512, 946, 420, 26, SHADOW)

    # ---- back fluff bursts (behind the dog) ----------------------------
    puff(cv, 205, 480, 78)
    puff(cv, 128, 585, 48)
    puff(cv, 292, 372, 38)
    puff(cv, 828, 470, 82)
    puff(cv, 905, 585, 50)
    puff(cv, 742, 350, 40)
    burst_lines(cv, 205, 480, 95, 6)
    burst_lines(cv, 828, 470, 100, 6)

    # ---- torn jagged flaps bursting out behind the cushion -------------
    cv.poly([(140, 700), (235, 610), (205, 690), (305, 640), (250, 715),
             (340, 685), (245, 775), (160, 762)], CUSH_DD)
    cv.poly_outline([(140, 700), (235, 610), (205, 690), (305, 640),
                     (250, 715), (340, 685), (245, 775), (160, 762)],
                    INK, 5)
    cv.poly([(884, 700), (790, 602), (820, 690), (720, 632), (775, 715),
             (685, 685), (780, 775), (864, 760)], CUSH_DD)
    cv.poly_outline([(884, 700), (790, 602), (820, 690), (720, 632),
                     (775, 715), (685, 685), (780, 775), (864, 760)],
                    INK, 5)

    # ---- cushion --------------------------------------------------------
    # top face
    cv.poly([(150, 716), (874, 716), (896, 748), (860, 806), (164, 806),
             (128, 748)], CUSH)
    cv.poly_outline([(150, 716), (874, 716), (896, 748), (860, 806),
                     (164, 806), (128, 748)], INK, 6)
    # front face
    cv.poly([(140, 806), (884, 806), (884, 902), (860, 922), (164, 922),
             (140, 902)], CUSH_D)
    cv.poly_outline([(140, 806), (884, 806), (884, 902), (860, 922),
                     (164, 922), (140, 902)], INK, 6)
    # piping line along the top edge of the front face
    cv.line(148, 818, 876, 818, INK, 4)
    # X stitches along the seam
    for sx in range(190, 860, 62):
        cv.line(sx - 8, 812, sx + 8, 828, INK, 4)
        cv.line(sx + 8, 812, sx - 8, 828, INK, 4)

    # ---- torn seam with loose stitching, front face ----------------------
    # jagged rip running down the front, left of centre: dark torn interior
    cv.poly([(308, 806), (368, 806), (352, 840), (372, 864), (344, 890),
             (360, 922), (316, 922), (302, 890), (326, 864), (304, 838)],
            (120, 70, 16))
    cv.polyline([(308, 806), (352, 840), (372, 864), (344, 890), (360, 922)],
                INK, 6)
    cv.polyline([(368, 806), (352, 840), (372, 864), (344, 890), (360, 922)],
                INK, 4)
    # white fluff bursting out of the rip, offset so the tear stays visible
    puff(cv, 322, 846, 24)
    puff(cv, 312, 906, 20)
    # loose dangling threads
    cv.polyline(cv.bezier((356, 838), (376, 858), (348, 878), (370, 898)),
                INK, 3)
    cv.polyline(cv.bezier((306, 860), (288, 884), (314, 904), (294, 922)),
                INK, 3)
    # hanging torn flap on the right front, draping over the edge
    cv.poly([(728, 806), (828, 806), (842, 862), (814, 884), (848, 926),
             (812, 950), (774, 964), (746, 922), (766, 878), (726, 846)],
            CUSH_DD)
    cv.poly_outline([(728, 806), (828, 806), (842, 862), (814, 884),
                     (848, 926), (812, 950), (774, 964), (746, 922),
                     (766, 878), (726, 846)], INK, 5)
    cv.polyline([(782, 812), (788, 862), (776, 902), (792, 942)], INK, 3)

    # ---- dog -------------------------------------------------------------
    # haunches
    cv.ellipse(356, 712, 84, 96, DOG, INK, 5)
    cv.ellipse(668, 712, 84, 96, DOG, INK, 5)
    # body / torso - tall, upright
    cv.ellipse(512, 606, 156, 190, DOG, INK, 6)
    # cream chest
    cv.ellipse(512, 596, 100, 136, DOG_L)
    # chest fur tufts (dark zigzag strokes)
    for (fx, fy) in [(452, 520), (572, 520), (470, 600), (554, 600),
                     (512, 660)]:
        cv.polyline([(fx - 12, fy - 14), (fx, fy + 4), (fx + 12, fy - 14)],
                    DOG_D, 4)
    # front legs
    cv.poly([(438, 560), (506, 560), (502, 748), (442, 748)], DOG)
    cv.poly([(518, 560), (586, 560), (582, 748), (522, 748)], DOG)
    cv.line(438, 560, 442, 748, INK, 5)
    cv.line(506, 560, 502, 748, INK, 5)
    cv.line(518, 560, 522, 748, INK, 5)
    cv.line(586, 560, 582, 748, INK, 5)
    # paws
    cv.ellipse(472, 756, 46, 26, DOG, INK, 5)
    cv.ellipse(552, 756, 46, 26, DOG, INK, 5)
    for px in (452, 472, 492):
        cv.line(px, 748, px, 768, INK, 3)
    for px in (532, 552, 572):
        cv.line(px, 748, px, 768, INK, 3)
    # haunch paws peeking forward
    cv.ellipse(344, 772, 34, 20, DOG, INK, 5)
    cv.ellipse(680, 772, 34, 20, DOG, INK, 5)

    # ---- ears (behind the head, hanging wide of it) -----------------------
    # left ear - wide, floppy, rounded tip
    ear_l = (cv.bezier((404, 206), (330, 238), (306, 330), (330, 442))
             + cv.bezier((330, 442), (366, 432), (412, 352), (446, 250))[1:])
    cv.poly(ear_l, DOG_D)
    cv.poly_outline(ear_l, INK, 5)
    # right ear
    ear_r = (cv.bezier((620, 206), (694, 238), (718, 330), (694, 442))
             + cv.bezier((694, 442), (658, 432), (612, 352), (578, 250))[1:])
    cv.poly(ear_r, DOG_D)
    cv.poly_outline(ear_r, INK, 5)
    # ear inner shading
    cv.polyline(cv.bezier((372, 268), (356, 318), (358, 368), (374, 412)),
                (186, 116, 30), 4)

    # ---- head -------------------------------------------------------------
    cv.ellipse(512, 304, 142, 130, DOG, INK, 6)
    # forehead fur tuft - small, subtle
    cv.polyline([(498, 182), (508, 194), (516, 182), (526, 194)], INK, 4)
    # cheek fur tufts
    cv.polyline([(378, 336), (392, 348), (380, 360)], INK, 4)
    cv.polyline([(646, 336), (632, 348), (644, 360)], INK, 4)

    # eyebrows - one slightly raised, smug and unbothered
    cv.polyline(cv.arc(452, 262, 34, 16, math.pi * 1.15, math.pi * 1.85),
                INK, 5)
    cv.polyline(cv.arc(572, 252, 34, 18, math.pi * 1.15, math.pi * 1.85),
                INK, 5)

    # eyes - dark, looking straight at the viewer
    cv.ellipse(452, 292, 21, 25, EYE)
    cv.ellipse(572, 292, 21, 25, EYE)
    cv.circle(445, 283, 7, FLUFF)
    cv.circle(565, 283, 7, FLUFF)
    # calm half-lid line over each eye
    cv.polyline(cv.arc(452, 292, 23, 26, math.pi * 1.2, math.pi * 1.8),
                INK, 4)
    cv.polyline(cv.arc(572, 292, 23, 26, math.pi * 1.2, math.pi * 1.8),
                INK, 4)

    # muzzle
    cv.ellipse(512, 372, 96, 56, MUZZLE)
    # nose
    cv.ellipse(512, 348, 34, 24, NOSE)
    cv.ellipse(502, 342, 9, 6, (110, 90, 80))
    # nose bridge line down to the mouth
    cv.line(512, 370, 512, 392, INK, 5)
    # faint smug smile
    cv.polyline(cv.arc(476, 392, 38, 20, math.pi * 0.15, math.pi * 0.85),
                INK, 5)
    cv.polyline(cv.arc(548, 392, 38, 20, math.pi * 0.15, math.pi * 0.85),
                INK, 5)
    # whisker dots
    for dx in (-58, -42, 42, 58):
        cv.circle(512 + dx, 372, 3, INK)
    # muzzle shading under the nose
    cv.polyline(cv.arc(512, 396, 60, 26, math.pi * 0.2, math.pi * 0.8),
                (200, 160, 100), 3)

    # ---- fluff stuck on the dog -------------------------------------------
    puff(cv, 428, 182, 34)
    puff(cv, 596, 196, 26)
    puff(cv, 322, 322, 24)
    puff(cv, 702, 322, 26)
    puff(cv, 596, 512, 22)

    # ---- foreground fluff ----------------------------------------------------
    puff(cv, 150, 936, 52)
    puff(cv, 880, 944, 56)
    puff(cv, 700, 962, 40)
    puff(cv, 330, 968, 34)
    puff(cv, 96, 700, 30)
    puff(cv, 940, 700, 30)
    # floating puffs
    puff(cv, 150, 250, 30)
    puff(cv, 880, 150, 36)
    puff(cv, 700, 118, 24)
    puff(cv, 330, 150, 22)
    puff(cv, 950, 420, 26)
    puff(cv, 84, 420, 24)
    puff(cv, 436, 96, 18)
    puff(cv, 640, 84, 16)


# ---------------------------------------------------------------- PNG
def write_png(path, cv):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv.px[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas()
    draw(cv)
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png", cv)
    print(f"wrote /output/entry.png ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
