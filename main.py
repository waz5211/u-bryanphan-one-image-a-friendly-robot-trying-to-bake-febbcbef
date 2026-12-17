#!/usr/bin/env python3
"""A tiny earnest kitchen robot proudly holding a hilariously lopsided loaf.

Pure Pillow, no assets. Rendered at 2048x2048 and downscaled to 1024x1024.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2048  # supersample canvas; final image is 1024x1024


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def bezier(p0, p1, p2, p3, n=48):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def blob(draw, segments, fill, outline=None, width=1):
    """Fill a closed shape made of cubic bezier segments [(p0,p1,p2,p3), ...]."""
    pts = []
    for seg in segments:
        pts.extend(bezier(*seg)[:-1])
    draw.polygon(pts, fill=fill)
    if outline:
        draw.line(pts + [pts[0]], fill=outline, width=width, joint="curve")
    return pts


def ellipse_c(draw, cx, cy, rx, ry, **kw):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)


def thick_line(draw, pts, fill, width):
    draw.line(pts, fill=fill, width=width, joint="curve")
    for x, y in (pts[0], pts[-1]):
        ellipse_c(draw, x, y, width / 2, width / 2, fill=fill)


def sparkle(draw, cx, cy, r, fill):
    pts = []
    for i in range(8):
        ang = math.pi / 2 * (i // 2) + (math.pi / 4 if i % 2 else 0)
        rad = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rad * math.cos(ang - math.pi / 2),
                    cy + rad * math.sin(ang - math.pi / 2)))
    draw.polygon(pts, fill=fill)


def soft_shadow(base, cx, cy, rx, ry, alpha=90, blur=28):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ellipse_c(d, cx, cy, rx, ry, fill=(110, 62, 34, alpha))
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


def vertical_gradient(size, top, bottom):
    img = Image.new("RGB", (1, size))
    px = img.load()
    for y in range(size):
        px[0, y] = lerp(top, bottom, y / (size - 1))
    return img.resize((size, size)).convert("RGBA")


def main():
    rng = random.Random(20261217)
    img = vertical_gradient(S, (255, 238, 214), (250, 205, 164))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- backdrop: arched window glow + halo -------------------------------
    # arch window
    d.rounded_rectangle([430, 210, 1618, 1560], radius=560,
                        fill=(255, 246, 226, 255))
    d.rounded_rectangle([430, 210, 1618, 1560], radius=560,
                        outline=(238, 196, 152, 255), width=16)
    # window mullions, very subtle
    d.line([(1024, 250), (1024, 1520)], fill=(244, 214, 176, 160), width=14)
    d.line([(470, 900), (1578, 900)], fill=(244, 214, 176, 130), width=14)
    # warm sun disc halo behind the loaf/robot
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    ellipse_c(gd, 1024, 880, 640, 640, fill=(255, 214, 150, 110))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(img, "RGBA")

    # hanging pans / utensils at the edges, low contrast
    pan = (214, 158, 120, 120)
    d.line([(185, 300), (185, 470)], fill=pan, width=16)
    ellipse_c(d, 185, 610, 118, 140, fill=pan)
    ellipse_c(d, 185, 610, 82, 104, fill=(232, 190, 150, 120))
    d.line([(1870, 280), (1870, 440)], fill=pan, width=16)
    ellipse_c(d, 1870, 565, 105, 125, fill=pan)
    ellipse_c(d, 1870, 565, 70, 92, fill=(232, 190, 150, 120))
    # little shelf plant, sage accent (left), jar (right)
    d.rounded_rectangle([70, 1085, 330, 1115], radius=14, fill=(206, 150, 108, 170))
    d.polygon([(150, 1085), (250, 1085), (232, 985), (168, 985)],
              fill=(196, 110, 78, 190))
    for ang, ln in ((-0.7, 150), (-0.3, 185), (0.1, 200), (0.5, 165), (0.85, 130)):
        ex, ey = 200 + ln * math.sin(ang), 985 - ln * math.cos(ang)
        thick_line(d, [(200, 990), (ex, ey)], (133, 158, 116, 200), 15)
        ellipse_c(d, ex, ey, 34, 22, fill=(150, 176, 128, 210))
    # hanging ladle (right)
    d.line([(1835, 760), (1835, 950)], fill=pan, width=15)
    ellipse_c(d, 1835, 1010, 62, 72, fill=pan)
    ellipse_c(d, 1835, 1002, 40, 50, fill=(232, 190, 150, 120))

    # ---- wooden counter ------------------------------------------------------
    d.rectangle([0, 1640, S, S], fill=(196, 130, 84, 255))
    d.rectangle([0, 1640, S, 1688], fill=(222, 162, 108, 255))
    for i, y in enumerate((1760, 1890, 2005)):
        d.line([(0, y), (S, y + (18 if i % 2 else -14))],
               fill=(172, 108, 66, 150), width=10)
    for x in (300, 760, 1320, 1750):
        d.line([(x, 1690), (x + 60, S)], fill=(178, 114, 70, 110), width=8)

    # scattered flour + a rolling pin resting on the counter (left)
    for _ in range(90):
        x, y = rng.uniform(60, 1980), rng.uniform(1660, 2010)
        r = rng.uniform(3, 10)
        ellipse_c(d, x, y, r * 1.6, r, fill=(255, 250, 240, rng.randint(60, 150)))
    thick_line(d, [(120, 1810), (470, 1745)], (232, 190, 140, 255), 74)
    thick_line(d, [(88, 1818), (150, 1805)], (176, 112, 70, 255), 34)
    thick_line(d, [(440, 1752), (505, 1740)], (176, 112, 70, 255), 34)
    # small mixing bowl (right)
    blob(d, [((1560, 1760), (1580, 1900), (1680, 1960), (1790, 1960)),
             ((1790, 1960), (1900, 1960), (2000, 1900), (2020, 1760)),
             ((2020, 1760), (1900, 1815), (1680, 1815), (1560, 1760))],
         (150, 176, 160, 255))
    ellipse_c(d, 1790, 1768, 228, 46, fill=(255, 248, 232, 255))

    soft_shadow(img, 1024, 1785, 470, 72, alpha=105, blur=34)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- robot ---------------------------------------------------------------
    # The whole robot leans a touch to its left under the loaf's weight;
    # we fake it by shifting upper-body landmarks left of the feet.
    cream = (255, 250, 240, 255)
    cream_sh = (240, 222, 198, 255)
    outline = (146, 96, 64, 255)
    terracotta = (214, 110, 74, 255)

    # stubby legs + round feet planted wide for balance
    for fx in (830, 1220):
        d.rounded_rectangle([fx - 52, 1560, fx + 52, 1705], radius=48, fill=cream_sh)
        ellipse_c(d, fx, 1728, 128, 62, fill=terracotta)
        ellipse_c(d, fx - 34, 1706, 52, 24, fill=(232, 148, 106, 255))

    # pear-shaped enamel body
    blob(d, [((1024, 1060), (760, 1060), (655, 1260), (660, 1450)),
             ((660, 1450), (665, 1620), (820, 1695), (1024, 1695)),
             ((1024, 1695), (1228, 1695), (1383, 1620), (1388, 1450)),
             ((1388, 1450), (1393, 1260), (1288, 1060), (1024, 1060))],
         cream, outline=outline, width=13)
    # soft belly shading + rim light
    blob(d, [((700, 1330), (720, 1560), (860, 1660), (1024, 1660)),
             ((1024, 1660), (880, 1660), (760, 1580), (700, 1330))],
         (246, 231, 210, 160))
    d.arc([690, 1090, 1360, 1670], start=205, end=320,
          fill=(255, 255, 255, 220), width=20)

    # apron with heart emblem
    blob(d, [((845, 1245), (800, 1420), (815, 1575), (880, 1625)),
             ((880, 1625), (960, 1665), (1090, 1665), (1170, 1625)),
             ((1170, 1625), (1235, 1575), (1250, 1420), (1205, 1245)),
             ((1205, 1245), (1085, 1205), (965, 1205), (845, 1245))],
         (168, 190, 152, 255), outline=(110, 132, 96, 255), width=10)
    d.line([(845, 1250), (770, 1135)], fill=(110, 132, 96, 255), width=22)
    d.line([(1205, 1250), (1280, 1135)], fill=(110, 132, 96, 255), width=22)
    # heart
    hx, hy, hs = 1025, 1435, 92
    blob(d, [((hx, hy + hs), (hx - hs * 1.25, hy - hs * 0.15),
              (hx - hs * 0.62, hy - hs * 1.05), (hx, hy - hs * 0.38)),
             ((hx, hy - hs * 0.38), (hx + hs * 0.62, hy - hs * 1.05),
              (hx + hs * 1.25, hy - hs * 0.15), (hx, hy + hs))],
         (255, 246, 230, 255))
    # apron pocket line
    d.arc([900, 1500, 1150, 1640], start=15, end=165,
          fill=(110, 132, 96, 200), width=9)

    # raised stubby arms (drawn before head/loaf so hands tuck under loaf)
    arm = cream
    thick_line(d, [(715, 1225), (560, 980), (608, 638)], outline, 118)
    thick_line(d, [(715, 1225), (560, 980), (608, 638)], arm, 92)
    thick_line(d, [(1335, 1225), (1490, 970), (1450, 590)], outline, 118)
    thick_line(d, [(1335, 1225), (1490, 970), (1450, 590)], arm, 92)
    # elbow joint dots
    for ex, ey in ((560, 980), (1490, 970)):
        ellipse_c(d, ex, ey, 26, 26, fill=cream_sh, outline=outline, width=8)

    # short neck ring
    d.rounded_rectangle([945, 1035, 1105, 1115], radius=36,
                        fill=(232, 196, 158, 255), outline=outline, width=10)

    # big round head, tilted up toward the loaf
    ellipse_c(d, 1015, 835, 318, 292, fill=cream, outline=outline, width=13)
    # ear caps
    ellipse_c(d, 700, 860, 52, 78, fill=terracotta, outline=outline, width=9)
    ellipse_c(d, 1332, 860, 52, 78, fill=terracotta, outline=outline, width=9)
    ellipse_c(d, 700, 860, 24, 42, fill=(240, 170, 128, 255))
    ellipse_c(d, 1332, 860, 24, 42, fill=(240, 170, 128, 255))
    # face screen: warm dark rounded panel makes the eyes pop
    d.rounded_rectangle([770, 660, 1262, 985], radius=150,
                        fill=(74, 54, 48, 255))
    d.rounded_rectangle([770, 660, 1262, 985], radius=150,
                        outline=(146, 96, 64, 255), width=8)
    # glossy eyes looking UP at the loaf, proud and delighted
    for ex in (905, 1127):
        ellipse_c(d, ex, 800, 62, 86, fill=(255, 252, 246, 255))
        ellipse_c(d, ex + 6, 762, 34, 48, fill=(52, 38, 34, 255))  # pupil high
        ellipse_c(d, ex - 8, 736, 15, 15, fill=(255, 255, 255, 255))
        ellipse_c(d, ex + 20, 786, 8, 8, fill=(255, 255, 255, 230))
    # raised happy brows
    d.arc([838, 668, 972, 760], start=200, end=335, fill=(255, 214, 170, 255), width=17)
    d.arc([1060, 668, 1194, 760], start=205, end=340, fill=(255, 214, 170, 255), width=17)
    # small open smiling mouth
    blob(d, [((962, 905), (985, 972), (1048, 972), (1070, 905)),
             ((1070, 905), (1035, 928), (997, 928), (962, 905))],
         (255, 150, 130, 255))
    ellipse_c(d, 1016, 945, 30, 16, fill=(255, 120, 118, 255))  # tongue
    # rosy cheeks (on the cream, flanking the screen)
    ellipse_c(d, 752, 945, 56, 36, fill=(250, 160, 140, 190))
    ellipse_c(d, 1280, 945, 56, 36, fill=(250, 160, 140, 190))

    # antenna poking out beside the hat, warm glowing bulb
    thick_line(d, [(1280, 705), (1382, 688)], outline, 20)
    bulb_glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bgd = ImageDraw.Draw(bulb_glow)
    ellipse_c(bgd, 1408, 685, 90, 90, fill=(255, 196, 96, 150))
    img.alpha_composite(bulb_glow.filter(ImageFilter.GaussianBlur(42)))
    d = ImageDraw.Draw(img, "RGBA")
    ellipse_c(d, 1408, 685, 42, 42, fill=(255, 205, 105, 255),
              outline=outline, width=8)
    ellipse_c(d, 1394, 671, 13, 13, fill=(255, 244, 205, 255))

    # too-big chef's hat, tilted askew (drawn on its own layer, rotated)
    hat = Image.new("RGBA", (980, 760), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    for cx, cy, rx, ry in ((300, 330, 205, 190), (490, 240, 240, 225),
                           (680, 330, 205, 190), (490, 390, 300, 190)):
        ellipse_c(hd, cx, cy, rx, ry, fill=(255, 253, 248, 255))
    # hat shading crescents
    hd.arc([270, 60, 720, 480], start=300, end=80, fill=(238, 224, 204, 255), width=26)
    hd.rounded_rectangle([215, 470, 765, 610], radius=60,
                         fill=(255, 250, 240, 255), outline=outline, width=12)
    hd.line([(300, 520), (680, 520)], fill=(240, 226, 205, 255), width=12)
    hat = hat.resize((640, 496), Image.LANCZOS)
    hat = hat.rotate(24, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(hat, (285, 272))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- the gloriously lopsided loaf, held overhead like a trophy ----------
    soft_shadow(img, 1030, 585, 400, 46, alpha=38, blur=30)
    d = ImageDraw.Draw(img, "RGBA")
    crust = (206, 138, 72, 255)
    crust_dark = (170, 102, 48, 255)
    crust_light = (238, 184, 110, 255)
    # one side bulging huge (right), the other drooping down (left)
    loaf_pts = blob(d, [
        ((540, 565), (495, 435), (595, 325), (760, 295)),      # droopy left tip
        ((760, 270), (905, 250), (1015, 165), (1185, 150)),    # rising top
        ((1185, 150), (1405, 130), (1575, 245), (1570, 410)),  # huge bulge
        ((1570, 410), (1565, 545), (1410, 615), (1185, 600)),
        ((1185, 600), (955, 585), (775, 615), (660, 612)),
        ((660, 612), (595, 605), (548, 592), (540, 565)),
    ], crust, outline=crust_dark, width=13)
    blob(d, [((735, 590), (745, 680), (800, 715), (855, 700)),
             ((855, 700), (905, 688), (915, 625), (900, 588)),
             ((900, 588), (845, 608), (790, 605), (735, 590))],
         crust, outline=crust_dark, width=11)
    # golden gradient sheen across the top
    sheen = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.polygon(loaf_pts, fill=(255, 205, 130, 255))
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([520, 0, 1620, 470], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(70))
    loaf_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(loaf_mask).polygon(loaf_pts, fill=255)
    sheen.putalpha(ImageChops.multiply(mask, loaf_mask).point(
        lambda v: int(v * 0.55)))
    img.alpha_composite(sheen)
    d = ImageDraw.Draw(img, "RGBA")
    # a small bubble-bump on the bulge
    ellipse_c(d, 1455, 300, 78, 62, fill=crust_light, outline=crust_dark, width=9)
    ellipse_c(d, 1432, 280, 26, 18, fill=(250, 214, 155, 255))
    # scored slashes opening to pale crumb
    for (x0, y0, x1, y1) in ((760, 375, 940, 315), (1010, 300, 1210, 255),
                             (1290, 345, 1450, 395)):
        thick_line(d, [(x0, y0), ((x0 + x1) // 2, (y0 + y1) // 2 - 16), (x1, y1)],
                   crust_dark, 40)
        thick_line(d, [(x0, y0), ((x0 + x1) // 2, (y0 + y1) // 2 - 16), (x1, y1)],
                   (250, 228, 190, 255), 24)
    # flour dusting on top of the loaf
    for _ in range(75):
        x = rng.gauss(1080, 300)
        y = rng.gauss(270, 75)
        if 580 < x < 1550 and 150 < y < 470:
            r = rng.uniform(3, 11)
            ellipse_c(d, x, y, r * 1.5, r, fill=(255, 250, 240, rng.randint(90, 200)))

    # little hands gripping the loaf's underside
    for hx, hy in ((612, 622), (1448, 600)):
        ellipse_c(d, hx, hy, 74, 58, fill=cream, outline=outline, width=11)
        for fx in (-38, 0, 38):
            d.arc([hx + fx - 22, hy - 62, hx + fx + 22, hy - 6],
                  start=180, end=360, fill=outline, width=9)

    # ---- flour everywhere: speckles, puffs, sparkles -------------------------
    for _ in range(150):  # dusting on hat/head/shoulders/body
        x = rng.gauss(1015, 330)
        y = rng.gauss(880, 430)
        if 620 < x < 1420 and 180 < y < 1680:
            r = rng.uniform(2.5, 9)
            ellipse_c(d, x, y, r, r, fill=(255, 255, 252, rng.randint(70, 190)))
    # flour handprint smudge on the cheek-side of the head
    for dx, dy, r in ((0, 0, 30), (-38, -34, 15), (-12, -48, 15),
                      (16, -46, 15), (40, -28, 14)):
        ellipse_c(d, 1318 + dx, 1010 + dy, r, r * 1.25,
                  fill=(255, 255, 252, 165))
    # puff clouds drifting off the loaf
    for cx, cy, r in ((455, 360, 58), (530, 300, 42), (1630, 300, 66),
                      (1700, 375, 44), (720, 165, 38), (1420, 105, 44)):
        ellipse_c(d, cx, cy, r, r * 0.72, fill=(255, 252, 246, 215))
        ellipse_c(d, cx + r * 0.55, cy + 8, r * 0.62, r * 0.5,
                  fill=(255, 252, 246, 200))
    # sparkle stars celebrating the triumph
    for cx, cy, r in ((415, 540, 50), (1680, 560, 56), (600, 120, 38),
                      (1580, 140, 42), (350, 900, 36), (1710, 930, 38)):
        sparkle(d, cx, cy, r, (255, 196, 96, 255))
        ellipse_c(d, cx, cy, 10, 10, fill=(255, 240, 200, 255))
    # gentle vignette to keep focus centre-frame
    vig = Image.new("L", (S, S), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-520, -520, S + 520, S + 520], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(240))
    dark = Image.new("RGBA", (S, S), (120, 66, 36, 255))
    dark.putalpha(vig.point(lambda v: int((255 - v) * 0.20)))
    img.alpha_composite(dark)

    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    try:
        os.makedirs("/output", exist_ok=True)
        out.save("/output/entry.png", optimize=True)
    except OSError:
        out.save("entry.png", optimize=True)


if __name__ == "__main__":
    main()
