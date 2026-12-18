#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art (round 2).

One picture, judged pairwise on character charm, the comedic payoff of the
hilariously crooked heart, and visual clarity at thumbnail size.

Three original candidates drafted for this round:
  A. Top-down mug filling the frame, the heart doubling as an owl face.
     Rejected: the barista herself vanishes, and the brief wants the owl
     frozen mid-pour, apron and all.
  B. CHOSEN -- "The Heart Nodded Off Too": the owl's head and the latte
     heart droop at the SAME sleepy angle. Her left eye is wide, her right
     lid is 90% shut; the heart's left lobe stands tall while its right
     lobe sags down to the rim, tip bent sideways, with its own tiny closed
     eye and a Z rising off it. A wall clock reads 5:47, three Z's drift
     from her ruffled tufts, and the milk stream still connects jug to
     heart, so the frozen moment reads in one glance at thumbnail size.
  C. Owl face-down asleep beside a finished perfect heart.
     Rejected: a perfect heart kills the punchline, and a sleeping owl
     is not pouring anything.

Pure standard library: the scene is painted with scanline shapes into a
1024x1024 RGB buffer and encoded as a PNG by hand (zlib + struct), so it
runs in the grader's bare python3.13 image. Output is exactly one file,
entry.png, in $MAKEFUN_OUTPUT_DIR (falling back to /output, then ".").
Deterministic: no clock, no randomness, no network.
"""

import math
import os
import struct
import zlib

W = H = 1024

# Limited warm palette: dawn cafe, one teal accent repeated three times
# (apron, mug, clock rim) so the eye links barista to her work.
CREAM = (250, 238, 214)
WALL = (246, 220, 178)
DAWN = (252, 196, 138)
SUN = (255, 226, 160)
WOOD = (122, 78, 48)
WOOD_D = (92, 56, 34)
INK = (58, 38, 28)
BROWN = (146, 96, 58)
BROWN_D = (110, 68, 40)
BELLY = (243, 222, 186)
TEAL = (38, 128, 128)
TEAL_D = (26, 96, 100)
STEEL = (196, 204, 210)
STEEL_D = (140, 150, 158)
COFFEE = (96, 54, 30)
FOAM = (252, 244, 224)
AMBER = (245, 166, 35)
BLUSH = (244, 160, 140)
WHITE = (255, 252, 246)


class Canvas:
    """A tiny RGB painter: ellipses, polygons, capsules, rounded rects."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        row = bytes(color) * max(0, x1 - x0)
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            self.rect(cx - half, y, cx + half, y + 1, color)

    def ring(self, cx, cy, rx, ry, thick, color):
        self.ellipse(cx, cy, rx, ry, color)
        self.ellipse(cx, cy, rx - thick, ry - thick, WALL)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.rect(a, y, b, y + 1, color)

    def capsule(self, x1, y1, x2, y2, r, color):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, r, color):
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.capsule(prev[0], prev[1], p[0], p[1], r, color)
            prev = p

    def rounded(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color)


def heart_points(cx, cy, scale, sag, yscale=0.46):
    """A heart whose right lobe sags: x>0 points drop by sag * x, and the
    whole shape leans, so the tip bends sideways like a nodding head."""
    pts = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        px = x * scale
        py = -y * scale * yscale   # squashed flat: it lies on the coffee
        if px > 0:
            py += sag * px          # right lobe slides downhill
            px *= 0.82              # and shrinks, exhausted
        px += 0.16 * py             # overall sleepy lean
        pts.append((cx + px, cy + py))
    return pts


def draw_room(c):
    c.rect(0, 0, W, H, WALL)
    # Arched dawn window behind the owl, sun just clearing the sill.
    c.rounded(70, 60, 470, 560, 190, INK)
    c.rounded(88, 78, 452, 542, 176, DAWN)
    c.rect(110, 408, 430, 452, SUN)           # dawn band low in the window
    c.ellipse(270, 452, 92, 44, SUN)
    c.rect(258, 78, 282, 542, INK)
    c.rect(88, 300, 452, 322, INK)
    # Shelf with two jars, upper right, kept quiet so the mug can shout.
    c.rect(700, 210, 980, 232, WOOD_D)
    for x, col in ((740, TEAL), (850, AMBER)):
        c.rounded(x, 130, x + 74, 212, 14, INK)
        c.rounded(x + 8, 138, x + 66, 204, 10, col)
        c.rect(x + 8, 118, x + 66, 136, WOOD_D)
    # Counter the mug stands on.
    c.rect(0, 800, W, H, WOOD)
    c.rect(0, 800, W, 828, WOOD_D)
    for x in range(40, W, 170):
        c.rect(x, 850, x + 90, 858, WOOD_D)


def draw_clock(c):
    """Wall clock at 5:47 -- thirteen minutes before the cafe opens."""
    cx, cy, r = 600, 150, 78
    c.ellipse(cx, cy, r, r, TEAL_D)
    c.ellipse(cx, cy, r - 12, r - 12, WHITE)
    for k in range(12):
        a = k * math.pi / 6
        c.ellipse(cx + (r - 26) * math.sin(a), cy - (r - 26) * math.cos(a),
                  5, 5, INK)
    hour = (5 + 47 / 60) / 12 * 2 * math.pi
    minute = 47 / 60 * 2 * math.pi
    c.capsule(cx, cy, cx + 34 * math.sin(hour), cy - 34 * math.cos(hour),
              8, INK)
    c.capsule(cx, cy, cx + 52 * math.sin(minute),
              cy - 52 * math.cos(minute), 6, INK)
    c.ellipse(cx, cy, 9, 9, AMBER)


def draw_owl(c):
    """Tiny owl, head drooping right -- the same lean as her heart."""
    # Ruffled ear tufts: left one up, right one flopped over.
    c.polygon([(215, 300), (255, 170), (330, 255)], INK)
    c.polygon([(230, 295), (258, 205), (315, 258)], BROWN)
    c.polygon([(470, 270), (585, 235), (520, 330)], INK)
    c.polygon([(472, 278), (560, 252), (512, 320)], BROWN)
    # Body and belly.
    c.ellipse(375, 560, 215, 300, INK)
    c.ellipse(375, 560, 200, 285, BROWN)
    c.ellipse(375, 660, 128, 175, BELLY)
    for row, yy in enumerate((600, 660, 720)):
        for xx in (320, 375, 430):
            c.arc(xx + (18 if row % 2 else -6), yy, 26, 16,
                  0.15 * math.pi, 0.85 * math.pi, 5, BROWN_D)
    # Face disc, shifted right and down: the nod.
    c.ellipse(392, 405, 168, 150, INK)
    c.ellipse(392, 405, 155, 137, BELLY)
    # Left eye wide awake (amber), right eye 90% shut under a heavy lid.
    c.ellipse(330, 395, 52, 58, WHITE)
    c.ellipse(338, 400, 30, 34, AMBER)
    c.ellipse(340, 402, 15, 18, INK)
    c.ellipse(348, 388, 7, 7, WHITE)
    c.arc(330, 378, 56, 52, math.pi * 1.05, math.pi * 1.95, 7, INK)
    c.ellipse(468, 408, 52, 42, WHITE)
    c.ellipse(468, 424, 24, 13, INK)          # pupil peeking under the lid
    c.ellipse(468, 392, 54, 34, BROWN)        # heavy lid, 90% shut
    c.arc(468, 404, 52, 30, 0.05 * math.pi, 0.95 * math.pi, 7, INK)
    c.arc(468, 448, 34, 14, 0.1 * math.pi, 0.9 * math.pi, 5, BROWN_D)
    # Small beak, pointing down-right toward the mug.
    c.polygon([(388, 452), (436, 458), (408, 492)], INK)
    c.polygon([(394, 458), (428, 462), (408, 486)], AMBER)
    c.ellipse(300, 468, 30, 16, BLUSH)
    c.ellipse(508, 478, 26, 14, BLUSH)
    # Teal apron over the belly, with a pocket and one spare spoon.
    c.polygon([(300, 560), (455, 560), (490, 845), (268, 845)], INK)
    c.polygon([(312, 572), (444, 572), (476, 833), (282, 833)], TEAL)
    c.capsule(322, 568, 352, 512, 8, TEAL_D)
    c.capsule(442, 568, 438, 514, 8, TEAL_D)
    c.rounded(340, 720, 425, 800, 12, TEAL_D)
    c.capsule(398, 725, 412, 665, 6, STEEL)
    c.ellipse(414, 656, 13, 17, STEEL)
    # Left wing tucked at her side; feet on the counter edge.
    c.ellipse(205, 650, 52, 130, INK)
    c.ellipse(212, 650, 42, 118, BROWN_D)
    for fx in (320, 432):
        c.ellipse(fx, 862, 42, 16, AMBER)
        c.capsule(fx - 24, 866, fx - 34, 880, 6, INK)
        c.capsule(fx + 24, 866, fx + 34, 880, 6, INK)


def draw_pour(c):
    """Wing, tilted steel jug, milk stream, and the giant mug."""
    # Right wing reaching out, feathers splayed around the jug handle.
    c.polygon([(520, 600), (660, 520), (700, 575), (560, 690)], INK)
    c.polygon([(528, 602), (655, 532), (688, 572), (562, 678)], BROWN_D)
    # Jug tipped hard over: a trapezoid body, spout low on the right.
    c.polygon([(596, 440), (752, 500), (716, 652), (584, 606)], INK)
    c.polygon([(608, 456), (736, 512), (706, 636), (598, 594)], STEEL)
    c.polygon([(608, 456), (736, 512), (728, 544), (614, 490)], FOAM)
    c.polygon([(736, 512), (806, 556), (740, 580)], INK)   # spout
    c.polygon([(738, 522), (792, 556), (738, 570)], STEEL)
    c.arc(600, 530, 44, 62, math.pi * 0.55, math.pi * 1.5, 12, STEEL_D)
    for fx, fy in ((612, 548), (618, 582), (626, 614)):
        c.ellipse(fx, fy, 24, 14, INK)
        c.ellipse(fx, fy, 18, 10, BROWN)
    # Milk stream: one bold white ribbon from spout to heart.
    c.capsule(796, 562, 776, 676, 16, INK)
    c.capsule(796, 562, 776, 676, 11, FOAM)
    c.ellipse(774, 684, 24, 11, FOAM)
    # The mug: huge, foreground right, teal to match the apron.
    c.polygon([(560, 700), (960, 700), (920, 985), (605, 985)], INK)
    c.polygon([(576, 712), (944, 712), (906, 970), (620, 970)], TEAL)
    c.arc(945, 835, 62, 88, -math.pi * 0.45, math.pi * 0.45, 20, INK)
    c.arc(945, 835, 62, 88, -math.pi * 0.45, math.pi * 0.45, 12, TEAL_D)
    c.ellipse(760, 708, 202, 74, INK)
    c.ellipse(760, 708, 190, 64, WHITE)
    c.ellipse(760, 710, 172, 55, COFFEE)
    # THE PUNCHLINE: a crooked heart as wide as the mug allows. Left lobe
    # proud, right lobe sagging to the rim, tip bent, one closed eye.
    c.polygon(heart_points(748, 712, 9.1, 0.32, yscale=0.50), FOAM)
    c.arc(702, 702, 24, 10, 0.08 * math.pi, 0.92 * math.pi, 6, COFFEE)
    c.ellipse(744, 722, 8, 5, COFFEE)         # tiny yawn in the foam
    # Steam curls and a Z drifting off the heart itself.
    c.arc(628, 646, 16, 34, math.pi * 1.15, math.pi * 2.0, 6, WHITE)
    c.arc(892, 640, 15, 32, math.pi * 1.15, math.pi * 2.0, 6, WHITE)
    draw_z(c, 905, 545, 34, TEAL_D)


def draw_z(c, x, y, s, color):
    c.capsule(x, y, x + s, y, s * 0.16, color)
    c.capsule(x + s, y, x, y + s, s * 0.16, color)
    c.capsule(x, y + s, x + s, y + s, s * 0.16, color)


def draw_sleep(c):
    """Three Z's climbing from the flopped tuft, smallest last."""
    draw_z(c, 478, 168, 50, INK)
    draw_z(c, 420, 102, 38, BROWN_D)
    draw_z(c, 372, 52, 28, TEAL_D)


def render():
    c = Canvas(W, H, WALL)
    draw_room(c)
    draw_clock(c)
    draw_owl(c)
    draw_pour(c)
    draw_sleep(c)
    return c


def write_png(path, c):
    raw = b"".join(b"\x00" + bytes(c.px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR")
               or os.environ.get("OUTPUT_DIR") or "/output")
    if not os.path.isdir(out_dir):
        out_dir = "."
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, render())
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
