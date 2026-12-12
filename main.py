#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Draws a single 1024x1024 PNG: inside a dark fridge, a roast chicken in
glasses chairs a secret meeting of the leftovers, pointing at a flip
chart that shows a fork crossed out in red. A milk bottle stands guard
with a flashlight on the top shelf, and a bitten cake slice pretends to
be asleep on the bottom shelf. A little clock reads 3:00.

Everything is drawn from scratch with PIL shapes (supersampled 2x, then
downscaled). Output: /output/entry.png (falls back to ./entry.png when
/output is not writable, e.g. local runs).
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

SS = 2                      # supersample factor
W = H = 1024
INK = (24, 30, 46)          # outline colour


def C(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Pen:
    """Draw in 1024-space on a supersampled canvas."""

    def __init__(self, img):
        self.d = ImageDraw.Draw(img, "RGBA")

    def _b(self, box):
        return [v * SS for v in box]

    def _p(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def ellipse(self, box, fill=None, outline=None, width=5):
        self.d.ellipse(self._b(box), fill=fill,
                       outline=outline, width=width * SS if outline else 1)

    def circle(self, cx, cy, r, fill=None, outline=None, width=5):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rect(self, box, fill=None, outline=None, width=5):
        self.d.rectangle(self._b(box), fill=fill,
                         outline=outline, width=width * SS if outline else 1)

    def rrect(self, box, rad, fill=None, outline=None, width=5):
        self.d.rounded_rectangle(self._b(box), radius=rad * SS, fill=fill,
                                 outline=outline,
                                 width=width * SS if outline else 1)

    def poly(self, pts, fill=None, outline=None, width=5):
        self.d.polygon(self._p(pts), fill=fill)
        if outline:
            self.d.line(self._p(pts + [pts[0]]), fill=outline,
                        width=width * SS, joint="curve")

    def line(self, pts, fill, width=5):
        self.d.line(self._p(pts), fill=fill, width=width * SS, joint="curve")
        for x, y in (pts[0], pts[-1]):          # round caps
            r = width / 2
            self.d.ellipse(self._b([x - r, y - r, x + r, y + r]), fill=fill)

    def arc(self, box, start, end, fill, width=5):
        self.d.arc(self._b(box), start, end, fill=fill, width=width * SS)

    def pieslice(self, box, start, end, fill=None, outline=None, width=5):
        self.d.pieslice(self._b(box), start, end, fill=fill,
                        outline=outline, width=width * SS if outline else 1)

    def text(self, xy, s, size, fill, bold=True):
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        font = None
        for p in paths if bold else paths[::-1]:
            if os.path.exists(p):
                font = ImageFont.truetype(p, size * SS)
                break
        if font is None:
            font = ImageFont.load_default()
        self.d.text((xy[0] * SS, xy[1] * SS), s, font=font, fill=fill)


def shadow(p, cx, cy, rx, ry=14):
    p.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(6, 14, 26, 110))


def eyes(p, cx, cy, gap, r, look=(0, 0), lids=False):
    """Pair of cartoon eyes; look = pupil offset."""
    for s in (-1, 1):
        ex = cx + s * gap
        p.circle(ex, cy, r, fill=(255, 255, 255), outline=INK, width=4)
        p.circle(ex + look[0], cy + look[1], r * 0.45, fill=INK)
        p.circle(ex + look[0] + r * 0.18, cy + look[1] - r * 0.18,
                 r * 0.16, fill=(255, 255, 255))
        if lids:
            p.arc([ex - r, cy - r - 2, ex + r, cy + r - 2], 200, 340,
                  fill=INK, width=5)


def background(p, img):
    # room darkness outside the fridge
    p.rect([0, 0, W, H], fill=C("#0a1424"))
    # fridge interior, vertical gradient
    top, bot = C("#1d4066"), C("#0d2038")
    grad = Image.new("RGB", (1, H * SS))
    for y in range(H * SS):
        t = y / (H * SS)
        grad.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t)
                                     for i in range(3)))
    mask = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [56 * SS, 36 * SS, 968 * SS, 988 * SS], radius=42 * SS, fill=255)
    img.paste(grad.resize((W * SS, H * SS)), (0, 0), mask)
    # door frame / gasket
    p.rrect([56, 36, 968, 988], 42, outline=C("#cfe0ee"), width=16)
    p.rrect([76, 56, 948, 968], 34, outline=C("#7fa3c4"), width=5)
    # back-wall vent slits
    for i in range(4):
        y = 118 + i * 16
        p.line([(440, y), (584, y)], fill=C("#2c587f"), width=6)
    # shelves
    for y in (306, 706, 922):
        p.rect([92, y, 932, y + 14], fill=C("#b9d2e8"), outline=INK, width=4)
        p.rect([92, y + 14, 932, y + 30], fill=(4, 10, 20, 90))
        for x in range(150, 920, 86):        # shelf wire ticks
            p.line([(x, y + 2), (x, y + 12)], fill=C("#7fa3c4"), width=3)


def clock(p, cx, cy, r=54):
    p.circle(cx, cy, r, fill=C("#f4f8fc"), outline=INK, width=6)
    for k in range(12):
        a = math.radians(k * 30)
        r1 = r - (14 if k % 3 == 0 else 9)
        p.line([(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                (cx + (r - 5) * math.sin(a), cy - (r - 5) * math.cos(a))],
               fill=INK, width=5 if k % 3 == 0 else 3)
    # 3:00 -> minute hand up, hour hand right
    p.line([(cx, cy), (cx, cy - r + 14)], fill=INK, width=7)
    p.line([(cx, cy), (cx + r - 24, cy)], fill=C("#e23b3b"), width=9)
    p.circle(cx, cy, 7, fill=INK)


def lamp(p):
    # warm cone of light over the meeting shelf
    p.poly([(472, 96), (552, 96), (880, 706), (150, 706)],
           fill=(255, 214, 130, 46))
    p.poly([(486, 96), (538, 96), (760, 706), (270, 706)],
           fill=(255, 224, 160, 40))
    p.rrect([466, 66, 558, 92], 10, fill=C("#8fb2d1"), outline=INK, width=4)
    p.circle(512, 104, 26, fill=C("#ffe9b0"), outline=INK, width=4)
    p.circle(512, 104, 44, fill=(255, 233, 176, 60))


def jam_jar(p, cx, base):
    shadow(p, cx, base + 4, 58)
    p.rrect([cx - 52, base - 118, cx + 52, base], 20,
            fill=C("#c22f4e"), outline=INK, width=5)
    p.rrect([cx - 56, base - 140, cx + 56, base - 112], 10,
            fill=C("#fdf3e3"), outline=INK, width=5)
    for x in range(cx - 44, cx + 45, 22):    # gingham lid
        p.line([(x, base - 134), (x, base - 118)], fill=C("#d94f6a"),
               width=8)
    p.line([(cx - 54, base - 126), (cx + 54, base - 126)],
           fill=C("#d94f6a"), width=8)
    p.rrect([cx - 34, base - 84, cx + 34, base - 30], 8, fill=C("#fdf3e3"))
    # sleepy eyes on the label
    for s in (-1, 1):
        p.arc([cx + s * 18 - 11, base - 72, cx + s * 18 + 11, base - 48],
              15, 165, fill=INK, width=5)
    p.arc([cx - 10, base - 52, cx + 10, base - 34], 20, 160, fill=INK, width=4)


def broccoli(p, cx, base):
    shadow(p, cx, base + 4, 62)
    p.poly([(cx - 16, base), (cx + 16, base), (cx + 9, base - 52),
            (cx - 9, base - 52)], fill=C("#9ccb6b"), outline=INK, width=5)
    for dx, dy, r in [(-38, -78, 34), (0, -102, 42), (38, -78, 34),
                      (-18, -62, 30), (20, -62, 30)]:
        p.circle(cx + dx, base + dy, r, fill=C("#3e8e4f"),
                 outline=INK, width=5)
    for dx, dy in [(-30, -96), (14, -118), (34, -70), (-8, -84)]:
        p.circle(cx + dx, base + dy, 7, fill=C("#57ab68"))
    eyes(p, cx, base - 88, 20, 13, look=(4, 3))     # watching the meeting
    p.arc([cx - 12, base - 66, cx + 12, base - 48], 200, 340,
          fill=INK, width=4)                        # worried frown


def milk_guard(p, cx, base):
    """Milk bottle on guard duty with cap and flashlight."""
    shadow(p, cx, base + 4, 62)
    # flashlight beam first (behind bottle, over the shelf)
    p.poly([(cx - 78, base - 96), (cx - 330, base + 6), (cx - 210, base + 8),
            (cx - 70, base - 74)], fill=(255, 240, 180, 70))
    # body
    p.rrect([cx - 54, base - 196, cx + 54, base], 26,
            fill=C("#f7fbff"), outline=INK, width=5)
    p.poly([(cx - 54, base - 176), (cx - 30, base - 238),
            (cx + 30, base - 238), (cx + 54, base - 176)],
           fill=C("#f7fbff"), outline=INK, width=5)
    p.rrect([cx - 32, base - 262, cx + 32, base - 232], 8,
            fill=C("#2e6fd8"), outline=INK, width=5)          # cap
    p.rrect([cx - 54, base - 128, cx + 54, base - 52], 6,
            fill=C("#bcd9f7"))                                # label band
    p.circle(cx, base - 90, 17, fill=C("#2e6fd8"))            # badge dot
    # guard cap brim + stern eyes looking left, toward the meeting
    p.rrect([cx - 46, base - 214, cx + 46, base - 192], 10,
            fill=C("#1d3f7d"), outline=INK, width=4)
    p.ellipse([cx - 62, base - 200, cx + 20, base - 182],
              fill=C("#162f5e"), outline=INK, width=4)
    eyes(p, cx - 4, base - 160, 24, 15, look=(-6, 1))
    p.line([(cx - 44, base - 184), (cx - 14, base - 176)], fill=INK, width=6)
    p.line([(cx + 36, base - 184), (cx + 8, base - 176)], fill=INK, width=6)
    p.line([(cx - 16, base - 132), (cx + 14, base - 132)], fill=INK, width=5)
    # arm holding flashlight out to the left
    p.line([(cx - 48, base - 118), (cx - 86, base - 96)],
           fill=C("#f7fbff"), width=20)
    p.line([(cx - 48, base - 118), (cx - 86, base - 96)], fill=INK, width=4)
    p.rrect([cx - 104, base - 110, cx - 70, base - 80], 7,
            fill=C("#f2c14e"), outline=INK, width=4)
    p.circle(cx - 102, base - 95, 12, fill=C("#fff3b0"), outline=INK, width=4)
    # other arm akimbo, little feet
    p.line([(cx + 50, base - 112), (cx + 84, base - 76), (cx + 52, base - 58)],
           fill=C("#f7fbff"), width=18)
    p.ellipse([cx - 52, base - 8, cx - 6, base + 8], fill=INK)
    p.ellipse([cx + 8, base - 8, cx + 54, base + 8], fill=INK)


def chicken(p, cx, base):
    """Roast chicken chairing the meeting, glasses on, pointer in wing."""
    shadow(p, cx, base + 6, 185)
    # serving plate
    p.ellipse([cx - 196, base - 34, cx + 196, base + 16],
              fill=C("#e8f1f9"), outline=INK, width=5)
    p.ellipse([cx - 150, base - 26, cx + 150, base + 6], fill=C("#c9ddef"))
    # drumsticks up top
    for s in (-1, 1):
        p.line([(cx + s * 84, base - 178), (cx + s * 138, base - 252)],
               fill=C("#a85a24"), width=58)
        p.circle(cx + s * 152, base - 272, 24, fill=C("#fdf6ea"),
                 outline=INK, width=4)
        p.circle(cx + s * 124, base - 262, 19, fill=C("#fdf6ea"),
                 outline=INK, width=4)
    # body
    p.ellipse([cx - 168, base - 252, cx + 168, base - 8],
              fill=C("#d98a3d"), outline=INK, width=6)
    p.ellipse([cx - 122, base - 218, cx + 10, base - 120],
              fill=C("#e29a4c"))                       # roasted highlight
    for dx, dy in [(-96, -120), (-40, -84), (66, -110), (104, -168),
                   (-118, -176)]:
        p.arc([cx + dx - 22, base + dy - 12, cx + dx + 22, base + dy + 14],
              15, 165, fill=C("#b96f2a"), width=5)     # crispy skin marks
    # left wing resting on the plate, right wing raised with pointer
    p.ellipse([cx - 196, base - 150, cx - 104, base - 52],
              fill=C("#c67a30"), outline=INK, width=5)
    p.line([(cx + 122, base - 158), (cx + 182, base - 200)],
           fill=C("#c67a30"), width=42)
    p.circle(cx + 186, base - 202, 21, fill=C("#c67a30"),
             outline=INK, width=4)
    # pointer stick toward the flip chart
    p.line([(cx + 186, base - 202), (cx + 268, base - 238)],
           fill=C("#7a4a21"), width=9)
    p.circle(cx + 268, base - 238, 9, fill=C("#e23b3b"), outline=INK, width=3)
    # face: stern, mid-speech
    eyes(p, cx, base - 196, 52, 27, look=(10, 2))
    p.line([(cx - 88, base - 240), (cx - 34, base - 226)], fill=INK, width=8)
    p.line([(cx + 88, base - 240), (cx + 34, base - 226)], fill=INK, width=8)
    # glasses
    for s in (-1, 1):
        p.circle(cx + s * 52, base - 196, 42, outline=C("#22304a"), width=7)
    p.line([(cx - 10, base - 202), (cx + 10, base - 202)],
           fill=C("#22304a"), width=7)
    p.line([(cx - 94, base - 204), (cx - 140, base - 218)],
           fill=C("#22304a"), width=6)
    p.line([(cx + 94, base - 204), (cx + 140, base - 218)],
           fill=C("#22304a"), width=6)
    # open beak-mouth, talking
    p.ellipse([cx - 26, base - 138, cx + 34, base - 96],
              fill=C("#7c3f16"), outline=INK, width=5)
    p.ellipse([cx - 12, base - 116, cx + 22, base - 98], fill=C("#e2707a"))
    # bow tie: this is a formal meeting
    for s in (-1, 1):
        p.poly([(cx + s * 8, base - 72), (cx + s * 52, base - 92),
                (cx + s * 52, base - 50)], fill=C("#c22f4e"),
               outline=INK, width=4)
    p.circle(cx, base - 71, 11, fill=C("#9c2140"), outline=INK, width=3)


def flip_chart(p, x, base):
    """Easel chart: a big fork inside a red prohibition circle."""
    shadow(p, x + 82, base + 4, 96)
    p.line([(x + 22, base - 196), (x + 2, base)], fill=C("#7a4a21"), width=11)
    p.line([(x + 142, base - 196), (x + 162, base)], fill=C("#7a4a21"),
           width=11)
    p.rrect([x, base - 268, x + 164, base - 52], 8,
            fill=C("#fdfbf4"), outline=INK, width=5)
    p.rrect([x, base - 268, x + 164, base - 240], 8,
            fill=C("#2e6fd8"), outline=INK, width=4)
    # the fork
    fx = x + 82
    for dx in (-27, -9, 9, 27):
        p.line([(fx + dx, base - 214), (fx + dx, base - 164)],
               fill=C("#5b6b80"), width=9)
    p.arc([fx - 34, base - 188, fx + 34, base - 128], 0, 180,
          fill=C("#5b6b80"), width=10)
    p.line([(fx, base - 136), (fx, base - 78)], fill=C("#5b6b80"), width=13)
    # prohibition ring + slash
    p.circle(fx, base - 152, 66, outline=C("#e23b3b"), width=13)
    p.line([(fx - 47, base - 199), (fx + 47, base - 105)],
           fill=C("#e23b3b"), width=13)


def cheese(p, cx, base):
    shadow(p, cx, base + 4, 84)
    p.poly([(cx - 88, base), (cx + 88, base), (cx + 88, base - 118)],
           fill=C("#f7c948"), outline=INK, width=5)
    p.poly([(cx - 88, base), (cx + 88, base - 118), (cx + 52, base - 148),
            (cx - 88, base - 34)], fill=C("#f9d976"), outline=INK, width=5)
    for dx, dy, r in [(38, -44, 17), (-30, -22, 12), (62, -96, 11),
                      (-58, -14, 8)]:
        p.circle(cx + dx, base + dy, r, fill=C("#e0a92e"), outline=INK,
                 width=3)
    eyes(p, cx + 22, base - 74, 24, 14, look=(-6, -1))
    p.circle(cx + 18, base - 40, 9, fill=C("#7c3f16"), outline=INK, width=3)
    # raised arm: has a question
    p.line([(cx - 18, base - 46), (cx - 52, base - 108)],
           fill=C("#f7c948"), width=16)
    p.circle(cx - 55, base - 115, 12, fill=C("#f7c948"), outline=INK,
             width=4)


def carrot(p, cx, base):
    shadow(p, cx, base + 4, 52)
    # leafy top, one leaf raised
    for dx, dy, tilt in [(-26, -196, -30), (0, -216, 0), (30, -198, 34)]:
        p.line([(cx, base - 150), (cx + dx, base + dy)],
               fill=C("#3e8e4f"), width=15)
        p.circle(cx + dx, base + dy, 15, fill=C("#57ab68"),
                 outline=INK, width=4)
    p.poly([(cx - 44, base - 158), (cx + 44, base - 158), (cx + 6, base)],
           fill=C("#f07f2e"), outline=INK, width=5)
    for dy, wdt in [(-118, 30), (-82, 22), (-48, 14)]:
        p.line([(cx - wdt, base + dy), (cx + wdt - 6, base + dy + 6)],
               fill=C("#c75e17"), width=6)
    eyes(p, cx, base - 128, 20, 12, look=(-5, 0))
    p.arc([cx - 13, base - 108, cx + 13, base - 88], 15, 165,
          fill=INK, width=4)
    # little arm waving agreement
    p.line([(cx + 26, base - 96), (cx + 58, base - 140)],
           fill=C("#f07f2e"), width=15)
    p.circle(cx + 60, base - 146, 11, fill=C("#f07f2e"), outline=INK,
             width=4)


def sausage(p, cx, base):
    shadow(p, cx, base + 4, 66)
    p.rrect([cx - 66, base - 58, cx + 66, base], 29,
            fill=C("#b5502f"), outline=INK, width=5)
    p.arc([cx - 50, base - 50, cx + 30, base - 16], 190, 320,
          fill=C("#d97a52"), width=8)
    eyes(p, cx - 16, base - 34, 17, 11, look=(-5, -2))
    p.arc([cx - 30, base - 26, cx - 4, base - 8], 15, 165, fill=INK, width=4)
    # notebook: taking the minutes
    p.rrect([cx + 18, base - 52, cx + 72, base - 4], 6,
            fill=C("#fdfbf4"), outline=INK, width=4)
    for i in range(3):
        y = base - 40 + i * 13
        p.line([(cx + 27, y), (cx + 63, y)], fill=C("#9db4cc"), width=4)
    # tiny party hat left over from dinner
    p.poly([(cx + 30, base - 52), (cx + 62, base - 52), (cx + 52, base - 104)],
           fill=C("#7b5fd6"), outline=INK, width=4)
    p.circle(cx + 52, base - 108, 10, fill=C("#f2c14e"), outline=INK, width=3)


def cake(p, cx, base):
    """Bitten chocolate cake slice pretending to sleep."""
    shadow(p, cx, base + 4, 150)
    # plate
    p.ellipse([cx - 162, base - 26, cx + 162, base + 14],
              fill=C("#e8f1f9"), outline=INK, width=5)
    # slice body: wedge with layers
    p.poly([(cx - 140, base - 14), (cx + 120, base - 14),
            (cx + 120, base - 150), (cx - 140, base - 74)],
           fill=C("#6b3a24"), outline=INK, width=5)
    p.poly([(cx - 140, base - 74), (cx + 120, base - 150),
            (cx + 120, base - 122), (cx - 140, base - 50)],
           fill=C("#fdf0dc"), outline=INK, width=4)          # cream layer
    p.poly([(cx - 140, base - 74), (cx + 120, base - 150),
            (cx + 120, base - 168), (cx - 140, base - 92)],
           fill=C("#4a2617"), outline=INK, width=4)          # frosting top
    # drips
    for dx, ln in [(-110, 30), (-40, 42), (36, 34), (96, 26)]:
        top_y = base - 92 - (dx + 140) * 76 / 260
        p.rrect([cx + dx - 11, top_y, cx + dx + 11, top_y + ln], 10,
                fill=C("#4a2617"))
    # cherry on top
    p.line([(cx + 88, base - 176), (cx + 104, base - 206)],
           fill=C("#3e8e4f"), width=6)
    p.circle(cx + 84, base - 168, 24, fill=C("#d92b4f"), outline=INK,
             width=4)
    p.circle(cx + 76, base - 176, 7, fill=(255, 255, 255, 200))
    # the bite taken out of the front corner: dark scoops with a pale
    # crumb edge only where they cut into the cake
    for dx, dy, r in [(-140, -52, 32), (-122, -82, 24), (-144, -20, 22)]:
        p.circle(cx + dx, base + dy, r, fill=C("#12283f"))
        p.arc([cx + dx - r, base + dy - r, cx + dx + r, base + dy + r],
              -75, 75, fill=C("#f3d9ae"), width=7)
    # one eye shut, one peeking, both on the chocolate body
    p.arc([cx - 52, base - 66, cx - 14, base - 36], 15, 165,
          fill=(255, 255, 255), width=7)
    p.circle(cx + 40, base - 56, 17, fill=(255, 255, 255), outline=INK,
             width=4)
    p.circle(cx + 33, base - 58, 8, fill=INK)
    p.circle(cx + 36, base - 61, 3, fill=(255, 255, 255))
    # innocent little smile
    p.arc([cx - 14, base - 44, cx + 22, base - 18], 15, 150,
          fill=(255, 255, 255), width=5)
    # Zzz, staying on this shelf
    p.text((cx + 138, base - 172), "z", 40, C("#bcd9f7"))
    p.text((cx + 166, base - 208), "Z", 56, C("#bcd9f7"))


def butter(p, cx, base):
    shadow(p, cx, base + 4, 96)
    # pillow
    p.rrect([cx - 108, base - 34, cx + 108, base + 2], 18,
            fill=C("#dcecf9"), outline=INK, width=4)
    # butter block under a lettuce blanket
    p.rrect([cx - 82, base - 108, cx + 82, base - 20], 16,
            fill=C("#f9d976"), outline=INK, width=5)
    p.poly([(cx - 82, base - 58), (cx - 40, base - 76), (cx, base - 58),
            (cx + 42, base - 76), (cx + 82, base - 58), (cx + 82, base - 20),
            (cx - 82, base - 20)], fill=C("#7fbf5a"), outline=INK, width=4)
    for s in (-1, 1):                       # closed happy eyes
        p.arc([cx + s * 34 - 14, base - 100, cx + s * 34 + 14, base - 76],
              15, 165, fill=INK, width=5)
    p.arc([cx - 13, base - 84, cx + 13, base - 64], 15, 165,
          fill=INK, width=4)
    p.circle(cx - 58, base - 80, 10, fill=(240, 130, 140, 160))
    p.circle(cx + 58, base - 80, 10, fill=(240, 130, 140, 160))
    p.text((cx + 96, base - 150), "z", 38, C("#bcd9f7"))
    p.text((cx + 122, base - 184), "Z", 52, C("#bcd9f7"))


def main():
    img = Image.new("RGB", (W * SS, H * SS), C("#0a1424"))
    p = Pen(img)
    background(p, img)
    lamp(p)
    clock(p, 196, 172)

    # top shelf: sleepy jam, worried broccoli, milk on guard
    jam_jar(p, 368, 306)
    broccoli(p, 520, 306)
    milk_guard(p, 806, 306)

    # middle shelf: the meeting
    chicken(p, 310, 706)
    flip_chart(p, 528, 706)
    cheese(p, 812, 706)
    carrot(p, 922, 706)
    sausage(p, 736, 706)

    # bottom shelf: cake faking sleep, butter actually asleep
    cake(p, 300, 922)
    butter(p, 700, 922)

    # cold mist pooling at the bottom
    for cx, cy, rx in [(240, 958, 190), (560, 966, 230), (850, 956, 170)]:
        p.ellipse([cx - rx, cy - 20, cx + rx, cy + 20],
                  fill=(190, 220, 245, 42))

    img = img.resize((W, H), Image.LANCZOS)
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        img.save(out, "PNG", optimize=True)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        img.save(out, "PNG", optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
