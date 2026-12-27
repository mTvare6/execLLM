#!/usr/bin/env python3
"""Render the execLLM keystone from scratch. Requires numpy, scipy, pycairo and Pillow.

Coordinates and carving dimensions are in units of the 1254-square artboard.
Run python3 tools/build_logo.py --style all to rebuild the PNGs without any image inputs.
"""

import argparse
from pathlib import Path

import cairo
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parents[1] / "img"
SIZE = 1254

# Bezier outlines. Each tuple is either a vertex or both controls and the end.
MORTAR = [
    (90, 938),
    (94, 811, 146, 577, 233, 445),
    (253, 396, 305, 334, 348, 297),
    (425, 231, 530, 185, 644, 185.5),
    (762, 186, 869, 232, 934, 298),
    (952, 314, 978, 349, 986, 368),
    (1093, 513, 1152, 792, 1163.5, 944),
    (1165, 966, 1156, 976, 1138, 977),
    (1050, 979, 930, 979, 850, 977),
    (819, 976, 823, 953, 828, 925),
    (860, 743, 832, 599, 742, 520),
    (700, 484, 657, 466, 608, 466),
    (540, 466, 460, 509, 419, 560),
    (348, 653, 345, 792, 374, 932),
    (379, 963, 371, 976, 348, 977),
    (280, 978, 175, 977, 127, 977),
    (98, 977, 89, 964, 90, 938),
]
CAP = [
    (246, 432),
    (323, 291, 487, 189, 642, 189),
    (745, 189, 842, 227, 912, 278),
    (921, 286, 919, 292, 911, 297),
    (825, 350, 739, 398, 652, 450),
    (646, 453, 642, 453, 635, 452),
    (558, 446, 471, 477, 412, 544),
    (407, 550, 400, 547, 392, 541),
    (350, 507, 298, 474, 251, 448),
    (245, 445, 243, 440, 246, 432),
]
MARBLE = [
    (98, 934),
    (110, 798, 147, 640, 193, 537),
    (194, 534, 196, 532, 199, 531),
    (202, 515, 210, 500, 218, 484),
    (221, 473, 224, 456, 239, 463),
    (298, 493, 348, 522, 390, 555),
    (396, 559, 397, 565, 393, 571),
    (386, 586, 381, 595, 373, 606),
    (375, 612, 374, 615, 371, 619),
    (338, 709, 344, 823, 365, 934),
    (369, 963, 359, 968, 339, 969),
    (267, 970, 193, 968, 129, 968),
    (102, 967, 96, 959, 98, 934),
]
RIGHT_PIER = [
    (756, 492),
    (824, 455, 891, 417, 955, 382),
    (972, 374, 983, 378, 991, 392),
    (1094, 542, 1148, 797, 1156, 940),
    (1158, 963, 1151, 968, 1134, 969),
    (1045, 971, 953, 971, 859, 969),
    (832, 968, 831, 957, 836, 934),
    (867, 784, 858, 598, 754, 510),
    (746, 504, 747, 497, 756, 492),
]
LAPIS = [
    (676, 452),
    (753, 406, 847, 350, 920, 307),
    (928, 303, 933, 304, 938, 310),
    (949, 323, 958, 336, 967, 350),
    (972, 358, 968, 362, 962, 365),
    (892, 404, 808, 450, 738, 488),
    (732, 491, 727, 490, 721, 486),
    (707, 477, 690, 469, 677, 464),
    (670, 461, 670, 456, 676, 452),
]


def clamp(a):
    return np.clip(a, 0, 1)


def smooth(a):
    a = clamp(a)
    return a * a * (3 - 2 * a)


def bell(x, width):
    return np.exp(-0.5 * (x / width) ** 2)


def ramp(x, *points):
    return np.interp(x, *zip(*points)).astype("f")


def palette(value, stops):
    return np.stack([ramp(value, *((v, rgb[i]) for v, rgb in stops)) for i in range(3)], axis=-1)


# Warm bounce light in the cuts, pale sunlight on the projecting edges.
CREAM = [
    (0, (50, 36, 23)),
    (45, (90, 60, 34)),
    (100, (154, 108, 64)),
    (155, (194, 155, 114)),
    (205, (236, 205, 169)),
    (232, (250, 232, 209)),
    (255, (255, 254, 246)),
    (300, (255, 255, 255)),
]
RUSSET = [
    (0, (48, 27, 16)),
    (45, (82, 45, 21)),
    (80, (138, 78, 40)),
    (110, (169, 108, 70)),
    (145, (206, 144, 98)),
    (193, (241, 193, 149)),
    (238, (255, 238, 213)),
    (285, (255, 255, 251)),
]
BLUE = [
    (0, (24, 26, 28)),
    (32, (18, 35, 54)),
    (60, (22, 57, 94)),
    (85, (36, 79, 129)),
    (130, (96, 136, 178)),
    (200, (186, 210, 236)),
    (255, (245, 251, 255)),
]


class Stone:
    """Local height field, sampled at a fixed number of pixels per artboard unit."""

    def __init__(self, shape, box, scale, seed):
        x0, y0, x1, y1 = box
        self.s = scale
        self.region = np.s_[y0 * scale : y1 * scale, x0 * scale : x1 * scale]
        w, h = (x1 - x0) * scale, (y1 - y0) * scale
        self.rng = np.random.default_rng(seed)
        self.x = x0 + (np.arange(w, dtype="f")[None, :] + 0.5) / scale
        self.y = y0 + (np.arange(h, dtype="f")[:, None] + 0.5) / scale
        surface = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
        ctx = cairo.Context(surface)
        ctx.scale(scale, scale)
        ctx.translate(-x0, -y0)
        ctx.move_to(*shape[0])
        for p in shape[1:]:
            (ctx.line_to if len(p) == 2 else ctx.curve_to)(*p)
        ctx.close_path()
        ctx.fill()
        surface.flush()
        self.mask = np.frombuffer(surface.get_data(), "u1").reshape(h, -1)[:, :w] / np.float32(255)
        # Smooth signed distance for the rolled perimeter of each cut stone.
        inside = self.mask > 0.5
        z = ndi.distance_transform_edt(inside) - ndi.distance_transform_edt(~inside)
        self.d = ndi.gaussian_filter((z - 0.5 * np.sign(z)).astype("f"), scale * 0.85) / scale

    def noise(self, size, u=None, v=None):
        """Cubic interpolated, repeatable noise in local mineral coordinates."""
        if u is None:
            u, v = self.x, self.y
        u, v = np.broadcast_arrays(u / size, v / size)
        ix, iy = int(u.min()) - 3, int(v.min()) - 3
        grid = self.rng.standard_normal((int(v.max()) - iy + 5, int(u.max()) - ix + 5), dtype="f")
        return ndi.map_coordinates(grid, [v - iy, u - ix], order=3, prefilter=False) * 2.1

    def fractal(self, sizes, u=None, v=None):
        return sum(weight * self.noise(size, u, v) for size, weight in sizes)

    def light(self, height):
        # Raking light from upper left. Steep facets turn away from the key light.
        dy, dx = np.gradient(height, 1 / self.s)
        return (0.62 * dx + 0.78 * dy) / np.sqrt(1 + 0.32 * (dx * dx + dy * dy))

    def relief(self, strength, stretch=1, slope=0):
        """Pitted grain with a dark interior and a sunlit broken lower rim."""
        u, v = self.x / stretch, self.y + slope * self.x
        large = self.noise(11, u, v)
        small = self.noise(3.6, u, v)
        fine = self.noise(1.25, u, v)
        grit = self.noise(0.57)
        stone = 0.62 * large + 0.70 * small + 0.48 * fine + 0.23 * grit
        void = smooth((stone - 1.43) * 1.45)
        dust = smooth((fine + 0.44 * grit - 1.45) * 1.75)
        h = 0.36 * large + 0.16 * small + 0.095 * fine + 0.047 * grit - 1.6 * void - 0.6 * dust
        return strength * (34 * self.light(h) - 23 * void - 17 * dust + 4 * stone + 4 * grit)

    def chips(self, u, v):
        # Break planes into small facets. A bright lip runs beside the dark
        # hairline where two different depths of stone meet.
        cuts = self.fractal([(10, 0.85), (4, 0.47), (1.5, 0.29), (0.64, 0.13)], u, v)
        level = np.abs(cuts) - 0.97
        return (
            32 * bell(level, 0.105)
            - 19 * bell(level - 0.22, 0.18)
            - 6 * smooth(level * 2)
            + 14 * self.light(smooth(level * 3))
        )

    def fracture(self, edge):
        # Erosion exposes successive angular terraces just inside the edge.
        chip = self.fractal([(12, 3.1), (5, 1.45), (2, 0.73), (0.8, 0.39)])
        z = edge + chip
        planes = np.abs((z + 2) % 8 - 4)
        return (
            45 * bell(planes, 0.74) - 19 * bell(planes - 1.4, 0.9) + 13 * self.light(chip)
        ) * bell(edge, 8)

    def composite(self, canvas, rgb):
        bg = canvas[self.region]
        bg *= (1 - 0.3 * bell(self.d + 1, 3.2))[..., None]
        bg += (rgb - bg) * self.mask[..., None]


def crown(p):
    x, y, d = p.x, p.y, p.d
    # Unwrap the frieze along its arc. The meander stays continuous across
    # the curve, including the partial repeats at both broken ends.
    u = 560 + np.arctan2(x - 640, 625 - y) * (1440 / np.pi)
    v = 450 - np.hypot(x - 640, 625 - y)
    warp = p.fractal([(19, 0.32), (5, 0.18), (1.7, 0.09)])
    t = (v - ramp(u, (30, 4), (140, 9), (320, 12), (530, 10.5), (860, 8))) / ramp(
        u, (35, 0.78), (185, 0.9), (390, 0.98), (570, 1), (850, 0.96)
    )
    t += warp
    # A repeating rectangular spiral cut in a recessed channel.
    a = (u - 498 + warp + 0.000045 * (u - 498) ** 2) % 73

    def bar(l, top, r, bottom):
        return np.minimum(np.minimum(a - l, r - a), np.minimum(t - top, bottom - t))

    key = np.maximum.reduce(
        [
            bar(0, 26, 62, 35),
            bar(52, 26, 62, 50),
            bar(20, 42, 62, 50),
            bar(20, 42, 30, 66),
            bar(20, 57, 87, 66),
            bar(-10, 57, 10, 66),
            bar(0, 26, 10, 66),
        ]
    )
    # The bright bevels model the projecting fret and both mouldings.
    band = ramp(
        t,
        (-2, 134),
        (2, 147),
        (4, 244),
        (6, 236),
        (7, 215),
        (13, 205),
        (14, 167),
        (16, 110),
        (19, 96),
        (23, 128),
        (35, 155),
        (53, 126),
        (65, 147),
        (70, 147),
        (73, 240),
        (77, 213),
        (82, 208),
        (84, 162),
        (89, 128),
        (90, 96),
        (100, 138),
        (115, 179),
        (146, 199),
        (207, 207),
    )
    raised = smooth((key + 1) / 2)
    carving = 2.8 * smooth((key + 1.2) / 2.65) + 0.25 * smooth(key / 4)
    floor = 140 - 12 * np.cos((t - 20) * 0.07) - 33 * bell(key + 1.7, 1.55)
    motif = floor * (1 - raised) + (201 + 12 * bell(key - 1.6, 1)) * raised + 47 * p.light(carving)
    channel = smooth((t - 18) / 8) * smooth((72 - t) / 5)
    band += (motif - band) * channel
    # Polished edge of the outer moulding.
    band += 12 * bell(t - 9, 4) + 19 * bell(t - 74, 1.0)
    # Underside of the broken block. Chips break up the leading edge.
    cracks = p.fractal([(21, 2.55), (9, 1.3), (3, 0.87), (1, 0.37)], x, y + 0.47 * x)
    bevel = ramp(
        u,
        (0, 183),
        (63, 194),
        (149, 204),
        (247, 216),
        (390, 224),
        (510, 224),
        (609, 222),
        (653, 214),
        (705, 222),
        (757, 229),
        (850, 230),
    )
    cut = v - bevel + cracks
    underside = ramp(cut, (-2, 202), (0, 221), (1, 161), (3, 130), (11, 109), (35, 146), (50, 133))
    under = smooth((cut + 2) / 4)
    band = band * (1 - under) + underside * under
    band += 21 * bell(cut + 2, 1.5) + p.light(-np.clip(cut, 0, 8)) * 13 * bell(cut, 6)
    band += p.relief(0.85, 1.35, 0.61) * (0.73 + 0.38 * smooth((t - 75) / 8))
    band += p.fractal([(32, 3), (6, 2.6)]) - 35 * smooth((np.abs(u - 455) - 323) / 102)
    # The dark, rounded sides sit proud of the backing.
    edge = d + cracks * 0.48 * smooth(d / 6)
    upper = smooth((25 - t) / 8) * smooth((u - 35) / 42) * smooth((873 - u) / 42)
    band = band * (1 - upper) + upper * ramp(
        t,
        (-1, 155),
        (1, 194),
        (4, 247),
        (6, 242),
        (7, 216),
        (11, 208),
        (13, 216),
        (15, 147),
        (18, 98),
        (25, 128),
    )
    band += upper * (p.relief(0.72) + p.chips(x, y) * 0.53)
    side = smooth((t - 135) / 58)
    band *= 0.57 + 0.43 * smooth(edge / (10 + 2 * side)) * (1 - upper) + 0.43 * upper
    band += 19 * bell(edge - 8, 1.6) * (1 - upper)
    band += p.chips(x, y + 0.55 * x) * (0.38 + 0.38 * smooth((t - 78) / 15) + 0.4 * bell(cut, 8))
    band += 19 * bell(t - 4, 1.1) - 15 * bell(t - 20, 2)
    band += 9 * bell(x - 520, 138) * bell(y - 392, 35) - 7 * bell(t - 103, 16)
    # Patches of weathering along the limestone grain.
    seam = p.fractal([(13, 0.69), (6, 0.53), (2, 0.36), (1, 0.12)], x * 0.52, y + x * 0.61)
    breakage = smooth((seam - 1.47) * 2.5)
    band += (37 * p.light(-breakage * 4) - 28 * breakage) * smooth((t - 78) / 15)
    band += p.fracture(cut) * 0.62 + p.fracture(edge - 7) * 0.65 * (1 - upper)
    band -= 8 * bell(t - 86, 3.2) + 8 * bell(cut - 5, 6)
    band += 23 * bell(edge - 6, 0.79) * smooth((t - 105) / 23) + 7 * bell(t - 66, 4)
    band -= 10 * bell(t - 30, 22) * bell(u - 50, 32)
    band += 16 * bell(t - 68, 1.2) + 21 * bell(d - 6, 1.1) * smooth((u - 743) / 55)
    band += 16 * bell(d - 6, 1.1) * smooth((128 - u) / 47) + 8 * bell(t - 187, 22)
    band -= 11 * bell(t - 89, 2)
    band += 29 * bell(u - 55, 13) * bell(t - 48, 32)
    band += 11 * bell(t - 77, 4) - 9 * bell(t - 131, 23)
    band += 11 * bell(cut + 8, 7) - 11 * bell(cut - 2, 2)
    rgb = palette(band, CREAM)
    rgb += np.array([3, 0, -4], "f") * smooth((t - 86) / 23)[..., None]
    return rgb


def marble(p, shortened=False):
    x, y, d = p.x, p.y, p.d
    if shortened:
        # Move the capital down with the joint and keep the foot stationary.
        shift = smooth((859 - y) / 238)
        x = x + 13 * shift
        y = y - 24 * shift
    # The column fragment leans inwards. The two stopped flutes taper
    # independently as they follow the curvature of the shaft.
    h = clamp((y - 604) / 282)
    c1 = 203 + 24 * (1 - h) ** 1.46
    c2 = 288 + 13 * (1 - h) ** 2.35
    wear = p.fractal([(13, 0.37), (4, 0.14), (1.2, 0.058)])

    def flute(center, top, width):
        dx = x - center
        dy = y - np.clip(y, top, 885)
        r = np.hypot(dx, dy) + wear
        return (r - width, dx, dy)

    r1, dx1, dy1 = flute(c1, 607, 20 + 2 * h)
    r2, dx2, dy2 = flute(c2, 629, 21.7 + 0.7 * h)
    r = np.minimum(r1, r2)
    dx = np.where(r1 < r2, dx1, dx2)
    dy = np.where(r1 < r2, dy1, dy2)
    rim = smooth((2 - r) / 4)
    val = 230 - 34 * bell(x - 330, 28) - 16 * bell(x - 133, 27) - 9 * h
    hollow = (
        188
        + 1.12 * dx
        + 1.6 * dy
        - 56 * np.exp(-np.maximum(y - np.where(r1 < r2, 608, 630), 0) / 40)
    )
    hollow -= 9 * bell(r, 3) + 13 * bell(x - 275, 20)
    val = val * (1 - rim) + hollow * rim + (16 + dx * 0.45 + dy * 0.8) * bell(r - 2, 1)
    val += 10 * bell(x - 233, 80) * bell(y - 735, 136)
    # Egg-and-dart capital. Local v tracks the slight fan of the moulding.
    u = 0.9 * (x - 222) + 0.43 * (y - 455)
    v = -0.43 * (x - 222) + 0.9 * (y - 455)
    v -= 5.2 + u * 0.089 - 0.00027 * (u - 93) ** 2 + wear * 0.48
    f = v / (1 - 0.00115 * u)
    val -= 59 * np.exp(-np.maximum(f - 87, 0) / 11)
    capital = ramp(
        f,
        (-6, 177),
        (1, 216),
        (4, 244),
        (7, 228),
        (17, 222),
        (19, 175),
        (21, 87),
        (25, 113),
        (38, 135),
        (60, 115),
        (66, 146),
        (68, 216),
        (70, 233),
        (74, 215),
        (78, 173),
        (81, 132),
        (85, 146),
    )
    for center, width in [(31, 13.7), (99, 16), (143, 13.6), (181, 12.1)]:
        # Round boss, surrounding fillet and the deep shadow between them.
        a, b = (u - center) / width, (f - 42) / 20.5
        rho = np.hypot(a * (1 + 0.09 * b), b) + wear * 0.017
        egg = 209 - 55 * rho**2 - 23 * a - 34 * b + 28 * bell(a + 0.28, 0.24) * bell(b + 0.35, 0.28)
        boss = smooth((1.04 - rho) / 0.15)
        lip = np.hypot(a * 0.8, np.maximum(b, 0)) - 0.045 * wear
        trim = smooth((1.45 - lip) / 0.12) * smooth((lip - 0.84) / 0.16)
        carve = (
            capital
            - 64 * bell(rho - 1, 0.16)
            + trim * (70 + 42 * p.light(4 * bell(lip - 1.14, 0.22)))
        )
        shadow = smooth((f - 19) / 7) * smooth((68 - f) / 4)
        capital += ((egg - carve) * boss + carve - capital) * shadow
    dart = np.abs(u - 64) + np.maximum(f - 52, 0) * 0.62
    capital += smooth((9 - dart) / 3) * smooth((f - 20) / 9) * (92 - 1.3 * abs(f - 39))
    val += (capital - val) * smooth((85 - f) / 6)
    val -= 27 * smooth((u - 95) / 79) * smooth((110 - f) / 40)
    val += 19 * bell(f - 4, 1.2) + 25 * bell(f - 72, 1.1) - 13 * bell(f - 21, 2)
    val += 21 * bell(f - 16, 4) - 13 * bell(f - 58, 8)
    val += p.relief(0.57) + p.fractal([(26, 3), (5, 1.8)])
    # Calcite seams cross the mouldings and continue into the flutes.
    vein = p.fractal([(21, 3.1), (7, 1.3), (2, 0.62), (0.9, 0.21)], x, y + x)
    for line, amount in [
        (y + x - 1006 - 0.001 * (x - 220) ** 2 + 10 * rim, 1.0),
        (y + 1.40 * x - 941 + 0.001 * (x - 170) ** 2 - 80 * smooth((655 - y) / 66), 0.86),
        (y + 0.73 * x - 1051, 0.39),
    ]:
        z = line + vein * 1.5 + p.noise(2.5) * 0.68
        opacity = (
            amount
            * clamp(0.95 + p.noise(13) * 0.24)
            * smooth((f - 68) / 53)
            * smooth((315 - x) / 90 + (y - 650) / 43)
        )
        val += opacity * (-28 * bell(z, 8) - 63 * bell(z, 1.45) + 26 * bell(z - 2, 1))
    val -= 66 * bell(x + 0.56 * (y - 565) - 249 + 0.54 * vein, 1.1) * bell(y - 571, 19)
    val += 14 * bell(x - 126, 30) + 5 * bell(x - 322, 25)
    val -= 10 * smooth((y - 915) / 24)
    # A chipped foot, more polished along the long outside edge.
    foot = smooth((y - 906) / 35)
    chip = p.fractal([(14, 4), (4, 1.4), (1.3, 0.52)])
    depth = d + smooth(d / 7) * chip * (0.28 + 0.78 * foot)
    val -= (1 - smooth(depth / (31 + 7 * foot))) * (62 + 52 * foot)
    val -= 28 * bell(d, 4) + 37 * bell(x - 371, 29)
    val += foot * (p.light(np.minimum(depth, 24)) * 27 + 16 * bell(depth - 24, 1.5))
    val += p.chips(x, y + x * 0.35) * (0.17 + 0.46 * foot + 0.69 * bell(depth - 18, 7))
    val += p.fracture(depth - 21) * (0.34 * foot + 0.5 * bell(d - 13, 8))
    val -= 13 * bell(d, 3)
    val += 19 * bell(d - 4, 0.8) * smooth((88 - f) / 8)
    val += 25 * bell(depth - 23, 0.92) * foot + 22 * bell(depth - 6, 3) * foot
    val += 11 * bell(d - 9, 8) * foot - 9 * bell(d - 31, 12) * foot
    val -= 11 * bell(x - 338, 32) * bell(y - 749, 163)
    val += 22 * bell(d - 5, 1) * smooth((94 - f) / 9)
    val += 32 * bell(f - 6, 0.88) + 28 * bell(f - 69, 1.1)
    val += (10 + 24 * bell(u - 163, 25)) * bell(f - 51, 24)
    val -= 12 * bell(r, 2.3) * smooth((724 - y) / 75)
    val += 19 * bell(r - 2, 0.77) - 8 * bell(r + 2, 3)
    val += 25 * bell(depth - 22, 1.1) * foot - 19 * bell(depth - 18, 3) * foot
    val += 22 * bell(d - 6, 0.78) * bell(f - 38, 42)
    rgb = palette(val, CREAM)
    # The iron stain left by the long vein.
    stain = bell(y + x - 1006 - 0.001 * (x - 220) ** 2 + 10 * rim + 1.5 * vein, 6.5)
    return rgb + stain[..., None] * np.array([11, 0, -9], "f")


def travertine(p):
    x, y, d = p.x, p.y, p.d
    # Beds of lighter calcite and the irregular fissures between them.
    q = y + 0.35 * (x - 980)
    ripple = p.fractal([(39, 3.6), (14, 2.4), (5, 1.14), (1.5, 0.51)], x * 0.65, q)
    strata = q + ripple
    val = 105 + 5 * np.sin(strata * 0.055) + 2 * np.sin(strata * 0.4)
    val += p.fractal([(42, 7), (15, 6), (6, 3)], x * 0.52, q)
    val += 8 * bell(x - 977, 86) - 15 * bell(x - 879, 52)
    for bed, width in [(420, 6), (565, 6), (638, 1.3), (765, 6), (793, 5), (933, 7)]:
        k = strata - bed
        val += (
            13 * bell(k, width * 1.7)
            + 26 * bell(k, width)
            + 44 * bell(k + width * 0.6, 1)
            - 13 * bell(k - width, 1.6)
            + 19 * bell(k - width * 1.45, 0.73)
        )
        val += 21 * bell(k - width * 0.83, 0.77) + 12 * bell(k - 2 * width, 0.68)
        val += 14 * bell(k, width) * bell(q - 568, 17)
    val += p.relief(0.89, 1.23, 0.43) + p.chips(x * 0.72, q) * 1.38
    # Individual vugs in the face. Vary the aspect, tilt and scalloping.
    holes = [
        (836, 527, 11, 11),
        (897, 479, 10, 8),
        (968, 489, 13, 13),
        (1059, 584, 16, 18),
        (1065, 638, 17, 12),
        (1027, 679, 15, 12),
        (985, 643, 20, 8),
        (931, 715, 21, 17),
        (959, 690, 10, 6),
        (921, 590, 18, 7),
        (879, 611, 9, 6),
        (975, 797, 13, 6),
        (1087, 788, 21, 14),
        (929, 879, 24, 6),
        (1006, 846, 23, 7),
        (1056, 926, 14, 5),
    ]
    for _ in range(185):
        radius = 1.1 + p.rng.exponential(1.07)
        holes.append(
            (
                p.rng.uniform(787, 1146),
                p.rng.uniform(400, 954),
                radius * 1.46,
                radius * p.rng.uniform(0.52, 1.25),
            )
        )
    warp = p.fractal([(6, 1.42), (2, 0.65), (0.85, 0.29)], x, q)
    pits = np.zeros_like(d)
    for cx, cy, rx, ry in holes:
        pad = int((rx + ry + 5) * p.s)
        iy, ix = int((cy - y[0, 0]) * p.s), int((cx - x[0, 0]) * p.s)
        sy, sx = slice(max(iy - pad, 0), iy + pad), slice(max(ix - pad, 0), ix + pad)
        a = x[:, sx] - cx
        b = y[sy] - cy + a * 0.33
        z = (1 - np.hypot(a / rx, b / ry)) * ry + min(0.64, ry * 0.29) * warp[sy, sx]
        pits[sy, sx] = np.maximum(pits[sy, sx], z + 2)
    val += -smooth((pits - 1.5) / 2) * (18 + 10 * bell(pits - 5, 2)) + 45 * p.light(
        -np.clip(pits - 1, 0, 3)
    )
    # Occlusion under the top of each cavity.
    val -= 32 * clamp(p.light(-pits)) * smooth((pits - 2) / 4)
    val -= 12 * smooth((pits - 3) / 2)
    val += 49 * bell(pits - 1.55, 0.5) + 9 * bell(pits - 2, 0.78)
    # Light breaks across the top plane and falls off on the returns.
    foot = smooth((y - 908) / 35)
    top = smooth((515 - q) / 56)
    edge = d + smooth(d / 8) * (ripple * 0.65 + warp)
    val += top * (34 * bell(edge - 12, 9) + 34 * bell(edge - 11, 1.8))
    val -= (1 - smooth(edge / (18 + 12 * foot))) * (51 + 18 * foot)
    val += 19 * p.light(np.minimum(edge, 18)) + 16 * bell(edge - 14, 1.4)
    val += p.chips(x, q) * (0.28 + 0.83 * bell(edge - 14, 6)) + 26 * bell(edge - 14, 0.73)
    val += p.fracture(edge - 15) * 1.04 + 13 * bell(d - 8, 5)
    val += 18 * bell(edge - 21, 0.85) * foot
    val += 8 * bell(edge - 7, 5) * foot + 10 * bell(strata - 771, 26)
    val -= 12 * bell(d, 3) + 7 * bell(q - 663, 53)
    # Tiny veins of brighter calcite sit across the bedding planes.
    surface = p.fractal([(6, 0.9), (1.8, 0.51), (0.64, 0.45)], x, q)
    val += surface * 6.9 + 33 * smooth((surface - 1.85) * 2)
    # A chipped, outward-facing plane catches light along the border.
    cut = edge - 20 - 6 * foot
    val += 13 * bell(cut, 1.25) - 14 * bell(cut + 4, 3)
    val += 28 * bell(edge - 8, 0.87) + 22 * bell(edge - 13, 0.62) * top
    val -= 18 * foot + 5 * bell(y - 705, 55)
    val += 9 * bell(y - 502, 78) + 16 * bell(q - 567, 17)
    val += 12 * bell(edge - 7, 4) * foot
    # The heel and outer margins have been dressed with a broad chisel.
    margin = smooth((14 - cut) / 14)
    val += margin * (ndi.gaussian_filter(val, 1.35 * p.s) - val) * 0.48
    val -= 22 * bell(cut + 6, 5) + 9 * bell(q - 443, 34)
    val += 36 * bell(cut, 0.87) + 24 * bell(edge - 5, 1.2) * top
    val += 16 * bell(edge - 8, 6) * foot + 17 * bell(strata - 934, 9)
    val += 26 * bell(strata - 788, 2) - 14 * bell(strata - 797, 3)
    val += 11 * bell(strata - 568, 4) - 8 * bell(strata - 577, 3)
    rgb = palette(val, RUSSET)
    tint = p.fractal([(22, 1), (5, 0.61), (1, 0.45)])
    return rgb + np.array([-2, 1, 5], "f") * tint[..., None]


def porphyry(p):
    """Imperial red porphyry with pale feldspar crystals."""
    x, y, d = p.x, p.y, p.d
    u = 0.86 * x - 0.5 * y
    cloud = p.fractal([(53, 5), (21, 3.1), (8, 2.4), (3, 3.1), (1, 3.7), (0.51, 2.2)])
    gloss = 13 * bell(u - 584, 57) + 12 * bell(u - 470, 27) + 5 * bell(u - 403, 16)
    value = 87 + cloud + gloss - 18 * smooth((y - 517) / 422) - 8 * bell(x - 874, 35)
    colors = [
        (25, (46, 19, 25)),
        (60, (77, 27, 36)),
        (85, (117, 38, 52)),
        (110, (155, 56, 64)),
        (146, (182, 86, 89)),
        (195, (211, 152, 136)),
        (250, (251, 233, 205)),
    ]
    # Tiny feldspars in the groundmass, then distinct broken laths.
    matrix = p.noise(1.2) + 0.47 * p.noise(2.5)
    value += 43 * smooth((matrix - 1.15) / 1.25) - 23 * smooth((-matrix - 1) / 1.3)
    pieces = np.zeros_like(d)
    for i in range(round(6100 * d.size / (424 * 610 * p.s**2))):
        radius = p.rng.uniform(1.2, 3.5)
        width = radius * p.rng.uniform(0.32, 0.92)
        angle = p.rng.uniform(-np.pi, np.pi)
        cs, sn = np.cos(angle), np.sin(angle)
        j, k = p.rng.integers(d.shape)
        if d[j, k] < 0:
            continue
        pad = int(radius * 2 * p.s + 2)
        sy, sx = slice(max(j - pad, 0), j + pad), slice(max(k - pad, 0), k + pad)
        a, b = x[:, sx] - x[0, k], y[sy] - y[j, 0]
        i1, i2 = (cs * a + sn * b) / radius, (cs * b - sn * a) / width
        facet = np.maximum(np.maximum(abs(i1), abs(i2 + 0.25 * i1)), 0.67 * abs(i1 + i2))
        mask = smooth((1 - facet + 0.14 * matrix[sy, sx]) * 3.7)
        strength = p.rng.uniform(18, 107) if i % 4 else -p.rng.uniform(12, 43)
        pieces[sy, sx] += mask * (strength + 17 * i2)
    value += np.clip(pieces, -48, 115) * 0.94
    # A fine bevel and a single, broad reflection from the polished top plane.
    edge = d + p.fractal([(13, 0.45), (4, 0.19), (1, 0.09)])
    facing = p.light(d)
    value += (24 * facing - 28) * (1 - smooth(edge / 14))
    rgb = palette(value, colors)
    shine = 148 * bell(edge - 9, 0.86) + 38 * bell(edge - 3, 0.68) + 28 * bell(edge - 10, 4)
    shine *= clamp(0.51 + 0.68 * facing) + 0.09
    shine += 15 * bell(edge - 1, 0.63) + 15 * bell(u - 570, 28) + 12 * bell(u - 460, 55)
    return rgb + shine[..., None] * np.array([1, 0.91, 0.75], "f")


def mosaic(p, fragment=False):
    """Gold glass tesserae set in curved courses around a lapis and ivory border."""
    x, y, d = p.x, p.y, p.d
    # Follow the spring of the arch, with smaller stones at the upper joint.
    v = y + (0.42 * smooth((836 - y) / 414) - 0.04) * (x - 930)
    u = x - 974 + 0.00061 * (y - 876) ** 2 - 0.014 * (y - 879)
    if fragment:
        # Retain the panel's original parallel courses, clipped by the cuts.
        u, v = x - 823, y - 966
    pitch = 16
    warp = p.fractal([(38, 1.62), (12, 0.51), (3, 0.29)])
    a = (u + warp) / pitch
    b = (v + p.noise(34) * 1.1) / pitch
    j = np.floor(b).astype(int)
    a += 0.34 * np.cos(2.3 * j)
    i = np.floor(a).astype(int)

    # One tint and orientation per tessera.
    def tile_random(i, j):
        return p.rng.uniform(-1, 1, (128, 128)).astype("f")[i % 128, j % 128]

    def tile(u, v, i, j):
        du, dv = u % 1 - 0.5, v % 1 - 0.5
        rot = tile_random(i, j) * 0.083
        edge = (0.5 - np.maximum(abs(du + rot * dv), abs(dv - rot * du))) * pitch
        edge += 0.22 * p.noise(2.5)
        depth = smooth((edge - 0.3) / 1.43)
        flat = tile_random(i, j)
        light = 43 * flat + 13 * tile_random(i, j) + 20 * du + dv * 12 + 34 * p.light(depth * 2.2)
        return edge, light

    edge, light = tile(a, b, i, j)
    # Narrow border of blue glass and pale stone follows the silhouette.
    dy, dx = np.gradient(d)
    along = np.where(np.abs(dx) > np.abs(dy), v, u)
    perimeter = (along + p.noise(11) * 0.54) / 14
    outer = d / 12
    if fragment:
        # The surviving corner is the only part with a finished border.
        margin = np.minimum(1100 - x, 966 - y)
        perimeter = np.where(1100 - x < 966 - y, y, x) / 13
        outer = margin / 12
    trim, shine = tile(
        perimeter, outer, np.floor(perimeter).astype(int), np.floor(outer).astype(int)
    )
    border = outer < 3
    edge = np.where(border, trim, edge)
    light = np.where(border, shine, light)
    light += p.fractal([(18, 4), (3, 5), (1, 7), (0.5, 4)]) + 13 * np.sin(a * 0.42 + b * 0.35)
    gold = [
        (45, (121, 64, 25)),
        (95, (175, 96, 26)),
        (140, (219, 142, 37)),
        (188, (244, 188, 71)),
        (214, (252, 219, 133)),
        (246, (255, 247, 207)),
        (280, (255, 255, 244)),
    ]
    light += 18 * p.light(d) * bell(d - 22, 21) - 23 * smooth((y - 757) / 214)
    rgb = palette(174 + light, gold)
    blue = (outer >= 1) & (outer < 2)
    ivory = (outer >= 2) & (outer < 3)
    rgb[blue] = palette(68 + 0.69 * light[blue], BLUE)
    rgb[ivory] = palette(202 + 0.59 * light[ivory], CREAM)
    mortar = palette(88 + 0.2 * light, CREAM)
    rgb = mortar + (rgb - mortar) * smooth((edge - 0.36) / 0.83)[..., None]
    if fragment:
        # Broken glass reveals the bedding mortar along the diagonal.
        fracture = d + p.fractal([(10, 2.4), (3, 0.84), (0.92, 0.35)])
        bed = palette(151 + 23 * p.light(fracture) + p.relief(0.92), CREAM)
        missing = smooth((19 - fracture) / 8) * smooth((tile_random(i, j) - 0.48) * 3)
        exposed = np.maximum(missing, smooth((8 - fracture) / 3)) * smooth((margin - d - 1) / 9)
        rgb += (bed - rgb) * exposed[..., None]
    return rgb * (0.47 + 0.53 * smooth(d / 9))[..., None]


def lapis(p, inset=False):
    x, y, d = p.x, p.y, p.d
    # Polished bevel with a narrow specular reflection on its upper lip.
    if inset:
        top = (y - 485 + 0.551 * (x - 717)) * 0.88
        x, y = x - 33, y - 31
    else:
        top = (y - 452 + 0.59 * (x - 676)) * 0.86
    n = p.fractal([(18, 5), (6, 4), (2, 3), (0.75, 1.6)], x, y + x * 0.75)
    val = 54 + n + 12 * bell(x - 818, 47) + p.relief(0.47, 1.2, 0.6)
    val += 9 * bell(d - 6, 1.8) + 12 * bell(d - 1, 0.6) - 27 * (1 - smooth(d / 7))
    val += (
        232
        * bell(d - 6, 0.51)
        * smooth((15 - top) / 9)
        * smooth((x - 666) / 51)
        * smooth((957 - x) / 41)
    )
    val += 35 * bell(d - 1, 0.8) * smooth((15 - top) / 9)
    vein = x + 0.82 * y - 1128 + p.fractal([(12, 1.1), (4, 0.49), (1, 0.3)])
    inclusion = (
        bell(vein, 0.84)
        + 1.5 * bell(vein + 3.5, 3.7) * bell(x - 761, 9)
        + 1.21 * bell(vein - 2, 2.6) * bell(y - 375, 7)
    )
    val += 18 * bell(d - 6, 0.54) + 7 * bell(d - 2, 1)
    val += p.chips(x, y + 0.67 * x) * 0.48
    val -= 4 * smooth((d - 6) / 13)
    val += 17 * bell(d - 1.4, 0.63)
    rgb = palette(val, BLUE)
    rgb += np.array([6, 2, -1], "f")
    bevel = smooth((6 - d) / 1.5) * smooth((top - 9) / 7)
    rgb += bevel[..., None] * np.array([5, 0, -11], "f")
    mineral = np.array([207, 191, 159], "f")
    flecks = smooth((p.noise(1.38) + 0.6 * p.noise(4) - 2.18) * 1.8)
    amount = (
        clamp(inclusion * 1.15 + flecks * 0.76)
        * smooth(d / 5)
        * clamp(0.64 + n * 0.026 + p.noise(1) * 0.17)
    )
    return rgb + (mineral - rgb) * amount[..., None]


# The five-piece arch uses the same backing. Its four joints are moved
# along the arch, sharing the width of the new voussoir across the old pieces.
SHORT_COLUMN = [
    (98, 934),
    (110, 798, 143, 659, 180, 561),
    (181, 558, 183, 556, 186, 555),
    (189, 539, 197, 524, 205, 508),
    (208, 497, 211, 480, 226, 487),
    (285, 517, 335, 546, 377, 579),
    (383, 583, 384, 589, 380, 595),
    (373, 610, 368, 619, 360, 630),
    (362, 636, 361, 639, 358, 643),
    (337, 725, 346, 827, 365, 934),
    *MARBLE[-3:],
]
SHORT_CROWN = [
    (232, 457),
    (314, 290, 480, 189, 642, 189),
    (719, 189, 795, 210, 850, 242),
    (860, 248, 859, 254, 851, 260),
    (768, 324, 676, 391, 597, 449),
    (592, 453, 585, 453, 576, 454),
    (512, 462, 438, 509, 395, 567),
    (391, 572, 386, 571, 379, 565),
    (337, 531, 285, 498, 238, 472),
    (231, 468, 229, 464, 232, 457),
]
IMPERIAL = [
    (618, 449),
    (702, 387, 790, 321, 864, 266),
    (871, 261, 878, 261, 884, 266),
    (907, 281, 934, 308, 951, 330),
    (956, 336, 954, 340, 948, 343),
    (862, 391, 785, 432, 707, 475),
    (701, 478, 697, 478, 690, 475),
    (667, 464, 643, 458, 620, 456),
    (613, 455, 613, 452, 618, 449),
]
SLIM_LAPIS = [
    (722, 482),
    (802, 438, 883, 393, 955, 354),
    (961, 351, 966, 353, 970, 359),
    (978, 369, 986, 383, 992, 394),
    (995, 399, 992, 403, 985, 407),
    (910, 446, 846, 482, 774, 519),
    (768, 522, 764, 520, 759, 515),
    (746, 503, 735, 495, 722, 489),
    (717, 487, 717, 485, 722, 482),
]
GOLD_PIER = [
    (787, 527),
    (851, 493, 927, 452, 991, 418),
    (1000, 413, 1005, 415, 1011, 425),
    (1103, 589, 1148, 797, 1156, 940),
    *RIGHT_PIER[4:7],
    (861, 792, 861, 639, 783, 543),
    (778, 536, 779, 531, 787, 527),
]


def inlay(canvas, scale, parts):
    for shape, box, seed, material in parts:
        piece = Stone(shape, box, scale, seed)
        piece.composite(canvas[:, :, :3], material(piece))
        del piece


COMBINED = [
    (SHORT_COLUMN, (86, 476, 398, 982), 17, lambda p: marble(p, shortened=True)),
    (SHORT_CROWN, (219, 180, 871, 580), 23, crown),
    (IMPERIAL, (602, 248, 968, 490), 71, porphyry),
    (SLIM_LAPIS, (706, 340, 1007, 534), 97, lambda p: lapis(p, inset=True)),
    (GOLD_PIER, (769, 402, 1164, 976), 71, mosaic),
]


def column(p):
    """An upright shaft fragment. The egg-and-dart and flutes share a vertical axis."""
    x, y, d = p.x, p.y, p.d
    wear = p.fractal([(14, 0.48), (4, 0.22), (1.2, 0.08)])
    h = y + wear
    val = 224 + 8 * bell(x - 235, 54) - 46 * bell(x - 407, 36) - 29 * bell(x - 144, 26)
    val = val + p.fractal([(29, 3), (9, 1.4)])
    # Concave channels stop below the collar but run through the broken base.
    for center, width in [(202, 20), (276, 25), (352, 21)]:
        dx = x - center
        dy = np.minimum(h - 695, 0)
        r = np.hypot(dx, dy) - width + 0.55 * wear
        shade = 35 + 46 * bell(h - 673, 26) - 1.13 * dx - 0.96 * dy + 10 * bell(r, 4)
        val -= shade * smooth((1 - r) / 2.3)
        val += (20 + 0.45 * dx + 0.32 * dy) * bell(r - 2, 1.1)
    # Projecting abacus, moulding and neck.
    cap = ramp(
        h,
        (544, 136),
        (549, 244),
        (553, 231),
        (566, 220),
        (569, 183),
        (573, 88),
        (583, 129),
        (611, 136),
        (621, 115),
        (626, 180),
        (629, 240),
        (635, 216),
        (639, 151),
        (644, 109),
        (648, 224),
        (653, 178),
        (658, 118),
        (662, 160),
        (678, 213),
    )
    cap -= 34 * bell(x - 440, 44) + 10 * bell(x - 133, 36)
    for center in range(161, 435, 49):
        a, b = (x - center) / 15.8, (h - 595) / 21.5
        rho = np.hypot(a * (1 - 0.11 * b), b) + 0.026 * wear
        boss = smooth((1.04 - rho) / 0.13)
        lip = np.hypot(a * 0.78, np.maximum(b, 0)) - 0.043 * wear
        trim = smooth((1.34 - lip) / 0.15) * smooth((lip - 0.91) / 0.12)
        shell = (
            cap - 61 * bell(rho - 1, 0.14) + trim * (62 + 46 * p.light(4 * bell(lip - 1.11, 0.18)))
        )
        egg = 218 - 59 * rho**2 - 23 * a - 29 * b + 31 * bell(a + 0.29, 0.26) * bell(b + 0.35, 0.26)
        cap += ((egg - shell) * boss + shell - cap) * smooth((h - 573) / 6) * smooth((626 - h) / 6)
    cap += 24 * bell(h - 550, 0.86) + 19 * bell(h - 627, 0.95)
    val += (cap - val) * smooth((680 - h) / 23)
    # A pair of hairline mineral seams run across both ridges and hollows.
    vein = p.fractal([(24, 4), (7, 1.8), (2, 0.72), (0.9, 0.26)], x, y + 0.82 * x)
    for k, amount in [
        (y + 0.84 * x - 1043, 1),
        (y + 1.32 * x - 980, 0.6),
        (y + 0.49 * x - 1001, 0.34),
    ]:
        z = k + vein + 5 * bell(x - 263, 17)
        val += (
            amount
            * clamp(0.84 + 0.36 * p.noise(12))
            * (-26 * bell(z, 7) - 53 * bell(z, 1.23) + 26 * bell(z - 2, 1))
        )
    val -= 21 * bell(h - 661, 6) + 16 * bell(h - 574, 3)
    val += 14 * bell(h - 646, 1.3) + 15 * bell(h - 566, 1.1)
    val += p.relief(0.53)
    foot = smooth((h - 921) / 28)
    depth = d + smooth(d / 6) * (wear + foot * p.fractal([(13, 3.1), (4, 1.3), (1.4, 0.64)]))
    val += (155 - val) * foot * smooth((22 - depth) / 14) * 0.49
    val -= (1 - smooth(depth / (11 + 17 * foot))) * (64 + 26 * foot)
    val += p.fracture(depth - 17) * (0.33 + 0.61 * foot) + p.chips(x, y + x * 0.35) * (
        0.19 + 0.66 * foot
    )
    val += 22 * bell(depth - 19, 0.82) * foot
    return palette(val, CREAM)


# The collar projects beyond the shaft, and the frieze has been sawn across
# the ornament to sit on it. The other three stones have independent joints.
SHAFT = [
    (125, 554),
    (125, 548, 129, 545, 136, 545),
    (419, 545),
    (429, 549),
    (436, 549),
    (441, 556),
    (441, 569),
    (437, 574),
    (429, 577),
    (426, 616),
    (422, 623),
    (409, 628),
    (410, 637),
    (400, 643),
    (400, 654),
    (392, 661),
    (394, 936),
    (390, 945),
    (391, 957),
    (379, 967),
    (165, 967),
    (154, 962),
    (152, 953),
    (156, 661),
    (148, 656),
    (148, 645),
    (139, 639),
    (139, 627),
    (132, 621),
    (131, 576),
    (125, 570),
]
ARCH_FRAGMENT = [
    (207, 523),
    (224, 464),
    (234, 452),
    (235, 443),
    (322, 288, 478, 189, 642, 189),
    (708, 189, 759, 201, 810, 224),
    (820, 228, 821, 233, 814, 239),
    (555, 455),
    (549, 459),
    (538, 459),
    (500, 468, 461, 493, 421, 529),
    (412, 533),
    (216, 533),
    (209, 530),
]
RED_BLOCK = [
    (570, 454),
    (829, 239),
    (837, 237),
    (846, 241),
    (892, 264, 930, 303, 951, 330),
    (956, 336, 954, 340, 948, 343),
    (707, 475),
    (701, 478, 697, 478, 690, 475),
    (652, 456, 619, 451, 574, 460),
    (569, 460, 566, 457, 570, 454),
]
PANEL = [
    (790, 528),
    (873, 483),
    (885, 484),
    (891, 476),
    (995, 418),
    (1005, 417),
    (1012, 426),
    (1017, 453),
    (1037, 478),
    (1039, 496),
    (1052, 502),
    (1057, 516),
    (1055, 526),
    (1071, 548),
    (1073, 563),
    (1095, 580),
    (1100, 592),
    (1100, 950),
    (1094, 966),
    (830, 966),
    (817, 956),
    (817, 598),
    (808, 586),
    (807, 565),
    (782, 544),
    (783, 534),
]
SALVAGED = [
    (SHAFT, (112, 533, 455, 980), 17, column),
    (ARCH_FRAGMENT, (194, 178, 833, 546), 23, crown),
    (RED_BLOCK, (554, 225, 968, 490), 71, porphyry),
    (SLIM_LAPIS, (706, 340, 1007, 534), 97, lambda p: lapis(p, inset=True)),
    (PANEL, (769, 402, 1114, 980), 71, lambda p: mosaic(p, fragment=True)),
]


def salvage(scale):
    # Form the dark pointing directly around the assembled pieces so that
    # the edges follow each fragment, including chips and small overhangs.
    s = SIZE * scale
    mask = np.zeros((s, s), dtype="f")
    rgb = np.zeros((s, s, 3), dtype="f")
    for shape, box, seed, material in SALVAGED:
        piece = Stone(shape, box, scale, seed)
        mask[piece.region] = np.maximum(mask[piece.region], piece.mask)
        rgb[piece.region] += material(piece) * piece.mask[..., None]
        del piece
    gap = ndi.distance_transform_edt(mask < 0.5).astype("f") / scale
    backing = palette(
        4 + 11 * bell(gap - 5, 2) + np.random.default_rng(13).normal(0, 3, gap.shape).astype("f"),
        CREAM,
    )
    rgb += backing * (1 - mask[..., None])
    # Fill enclosed mortar pockets without bridging the open archway.
    outline = ndi.binary_fill_holes(gap < 8.7)
    alpha = 255 * ndi.gaussian_filter(outline.astype("f"), 0.52)
    rgb[alpha == 0] = 0
    return Image.fromarray(np.clip(np.dstack((rgb, alpha)) + 0.5, 0, 255).astype("uint8"))


STYLES = {
    "code": travertine,
    "imperial": porphyry,
    "mosaic": mosaic,
}


def render(scale, styles):
    if "salvaged" in styles:
        yield "salvaged", salvage(scale)
        styles = [style for style in styles if style != "salvaged"]
        if not styles:
            return
    base = Stone(MORTAR, (80, 176, 1176, 990), scale, 13)
    backing = (
        3
        + 4 * base.noise(0.84)
        + 9 * bell(base.d - 4, 4)
        + 15 * bell(base.x - 197, 120)
        + 42 * bell(base.y - 219, 63)
    )
    backing += 47 * bell(base.d - 2, 0.82) * smooth((416 - base.y) / 137)
    backing += 9 * bell(base.x - 271, 115) + 9 * bell(base.d - 3, 1.4)
    backing += 37 * bell(base.d - 2, 0.92) * smooth((410 - base.y) / 111)
    backing += 11 * bell(base.d - 4, 4) * smooth((559 - base.y) / 173)
    canvas = np.zeros((SIZE * scale, SIZE * scale, 4), dtype="f")
    canvas[base.region] = np.dstack((palette(backing, CREAM), base.mask * 255))
    del base
    if "combined" in styles:
        full = canvas.copy()
        inlay(full, scale, COMBINED)
        yield "combined", Image.fromarray(np.clip(full + 0.5, 0, 255).astype("uint8"))
        del full
    if not any(style in STYLES for style in styles):
        return
    inlay(
        canvas,
        scale,
        [
            (CAP, (234, 180, 930, 556), 23, crown),
            (MARBLE, (86, 452, 406, 982), 17, marble),
            (LAPIS, (660, 294, 980, 500), 97, lapis),
        ],
    )
    for style in styles:
        if style == "combined":
            continue
        piece = Stone(RIGHT_PIER, (740, 366, 1164, 976), scale, 71)
        full = canvas.copy()
        piece.composite(full[:, :, :3], STYLES[style](piece))
        yield style, Image.fromarray(np.clip(full + 0.5, 0, 255).astype("uint8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=int, choices=[1, 2, 3, 4], default=2)
    parser.add_argument(
        "--style", choices=[*STYLES, "combined", "salvaged", "all"], default="salvaged"
    )
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    styles = [*STYLES, "combined", "salvaged"] if args.style == "all" else [args.style]
    previews = []
    for name, mark in render(args.scale, styles):
        if name in {"code", "combined", "salvaged"}:
            mark.save(OUT / f"execllm-keystone-{name}-transparent.png")
        if name == "salvaged":
            # The contact illustration displays at up to 220 CSS pixels.
            mark.resize((660, 660), Image.Resampling.LANCZOS).save(
                OUT / "execllm-keystone.webp", quality=90, method=6
            )
        paper = Image.new("RGB", mark.size, (245, 240, 232))
        paper.paste(mark, mask=mark.getchannel("A"))
        avatar = paper.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        avatar.save(OUT / f"execllm-keystone-{name}.png")
        if name != "code":
            previews.append(
                avatar.crop((27, 69, 1227, 1089)).resize((660, 561), Image.Resampling.LANCZOS)
            )
    if len(previews) > 1:
        sheet = Image.new("RGB", (660 * len(previews), 561))
        for index, preview in enumerate(previews):
            sheet.paste(preview, (index * 660, 0))
        sheet.save(OUT / "execllm-keystone-materials.png")
