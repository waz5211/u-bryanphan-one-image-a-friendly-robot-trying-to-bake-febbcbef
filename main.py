#!/usr/bin/env python3
"""A tiny earnest kitchen robot proudly holding a lopsided sourdough loaf.

Pure standard library only: a small supersampling rasterizer plus a PNG
encoder built on zlib/struct. No third-party imports, so it runs in a bare
Python image.
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
OUT = 1024             # final image size
W = OUT * SS           # render size (2048)

canvas = bytearray(W * W * 3)


def _clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend_px(x, y, color, alpha):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        if alpha >= 255:
            canvas[i] = color[0]
            canvas[i + 1] = color[1]
            canvas[i + 2] = color[2]
        elif alpha > 0:
            a = alpha / 255.0
            b = 1.0 - a
            canvas[i] = int(canvas[i] * b + color[0] * a)
            canvas[i + 1] = int(canvas[i + 1] * b + color[1] * a)
            canvas[i + 2] = int(canvas[i + 2] * b + color[2] * a)


def fill_span(y, x0, x1, color, alpha=255):
    """Fill horizontal span [x0, x1) on row y (render coordinates)."""
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    if alpha >= 255:
        i = (y * W + x0) * 3
        canvas[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
    elif alpha > 0:
        for x in range(x0, x1):
            blend_px(x, y, color, alpha)


def rect(x, y, w, h, color, alpha=255):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS), int((y + h) * SS)
    for yy in range(y0, y1):
        fill_span(yy, x0, x1, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    for yy in range(y0, y1):
        t = (yy + 0.5 - cy) / ry
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            fill_span(yy, int(cx - dx), int(cx + dx) + 1, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color, alpha=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    n = len(pts)
    for yy in range(y0, y1):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                xs.append(x1 + (yc - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_span(yy, int(xs[i]), int(xs[i + 1]) + 1, color, alpha)


def rounded_rect(x, y, w, h, r, color, alpha=255):
    r = min(r, w / 2, h / 2)
    rect(x + r, y, w - 2 * r, h, color, alpha)
    rect(x, y + r, r, h - 2 * r, color, alpha)
    rect(x + w - r, y + r, r, h - 2 * r, color, alpha)
    circle(x + r, y + r, r, color, alpha)
    circle(x + w - r, y + r, r, color, alpha)
    circle(x + r, y + h - r, r, color, alpha)
    circle(x + w - r, y + h - r, r, color, alpha)


def thick_line(p1, p2, width, color, alpha=255):
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
    circle(x1, y1, width / 2, color, alpha)
    circle(x2, y2, width / 2, color, alpha)


def polyline(points, width, color, alpha=255):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=255, steps=40):
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, color, alpha)


def blob(cx, cy, rx, ry, wobbles, tilt, color, alpha=255, scale=1.0):
    """A wobbly tilted ellipse-ish blob (the lopsided loaf body)."""
    pts = []
    ct, st = math.cos(tilt), math.sin(tilt)
    for i in range(72):
        a = 2 * math.pi * i / 72
        m = 1.0
        for freq, amp, phase in wobbles:
            m += amp * math.cos(freq * a + phase)
        lx, ly = rx * scale * m * math.cos(a), ry * scale * m * math.sin(a)
        pts.append((cx + lx * ct - ly * st, cy + lx * st + ly * ct))
    polygon(pts, color, alpha)
    return pts


def star(cx, cy, r, color, alpha=255):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    polygon(pts, color, alpha)


def heart(cx, cy, s, color, alpha=255):
    circle(cx - s * 0.42, cy - s * 0.25, s * 0.48, color, alpha)
    circle(cx + s * 0.42, cy - s * 0.25, s * 0.48, color, alpha)
    polygon([(cx - s * 0.86, cy - s * 0.05), (cx + s * 0.86, cy - s * 0.05),
             (cx, cy + s * 1.0)], color, alpha)


# ---------------------------------------------------------------- palette
CREAM = (255, 243, 214)
WALL_TOP = (255, 238, 199)
WALL_BOT = (255, 214, 156)
FLOOR = (196, 122, 74)
FLOOR_DK = (166, 96, 56)
INK = (43, 52, 64)
TEAL = (64, 178, 168)
TEAL_DK = (34, 122, 118)
TEAL_LT = (140, 224, 210)
SHELL = (250, 248, 240)
FACE = (38, 58, 74)
EYE = (190, 245, 255)
PINK = (255, 150, 150)
RED = (232, 84, 84)
CRUST = (214, 138, 58)
CRUST_DK = (146, 82, 34)
CRUST_LT = (240, 183, 102)
CRUMB = (255, 232, 186)
WHITE = (255, 255, 255)
GOLD = (255, 196, 64)


def background():
    # vertical wall gradient, one row at a time
    for yy in range(W):
        t = yy / W
        if t < 0.78:
            k = t / 0.78
            col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * k)
                        for i in range(3))
        else:
            col = FLOOR
        fill_span(yy, 0, W, col)
    # floor boards
    for i, fy in enumerate(range(812, 1024, 52)):
        rect(0, fy, 1024, 5, FLOOR_DK, 120)
    for fx in range(60, 1024, 190):
        rect(fx, 812, 5, 212, FLOOR_DK, 70)
    # big soft arch window behind the hero
    rounded_rect(212, 70, 600, 700, 290, (255, 250, 230), 200)
    rounded_rect(242, 100, 540, 640, 260, (255, 246, 214), 200)
    # warm glow behind the loaf
    ellipse(512, 300, 330, 250, (255, 224, 150), 90)
    ellipse(512, 300, 240, 180, (255, 234, 180), 90)
    # checkered cloth strip along the counter line
    for i in range(16):
        if i % 2 == 0:
            rect(i * 64, 788, 64, 26, RED, 170)
        else:
            rect(i * 64, 788, 64, 26, WHITE, 170)
    rect(0, 786, 1024, 4, INK, 60)
    rect(0, 814, 1024, 4, INK, 60)


def lens(cx, cy, length, width, angle, color, alpha=255):
    """A tapered leaf/lens shape (a sourdough scoring slash)."""
    ca, sa = math.cos(angle), math.sin(angle)
    pts = []
    for i in range(17):
        t = -1.0 + 2.0 * i / 16
        w = width * math.sqrt(max(0.0, 1.0 - t * t))
        pts.append((cx + ca * t * length / 2 - sa * w,
                    cy + sa * t * length / 2 + ca * w))
    for i in range(16, -1, -1):
        t = -1.0 + 2.0 * i / 16
        w = width * math.sqrt(max(0.0, 1.0 - t * t))
        pts.append((cx + ca * t * length / 2 + sa * w,
                    cy + sa * t * length / 2 - ca * w))
    polygon(pts, color, alpha)


def loaf():
    cx, cy = 512, 256
    wob = [(1, 0.14, 0.6), (2, 0.05, 2.1), (3, 0.035, 4.0)]
    tilt = -0.13
    # outline, then crust, then a lighter top
    blob(cx, cy + 6, 296, 160, wob, tilt, CRUST_DK, scale=1.045)
    blob(cx, cy, 296, 160, wob, tilt, CRUST)
    blob(cx - 18, cy - 34, 252, 120, wob, tilt, CRUST_LT, alpha=190)
    # one comically swollen end: same crust, outline only on the outside
    circle(744, 222, 90, CRUST)
    ellipse(724, 192, 58, 40, CRUST_LT, 70)
    arc(744, 222, 90, 90, -1.25, 1.35, 9, CRUST_DK)
    # a small knobbly ear on top-left, merged into the crust
    circle(336, 138, 46, CRUST)
    ellipse(326, 122, 26, 18, CRUST_LT, 80)
    arc(336, 138, 46, 46, math.pi * 0.95, math.pi * 2.05, 8, CRUST_DK)
    # toasted underside shading
    arc(cx, cy + 18, 262, 132, math.pi * 0.18, math.pi * 0.82, 26,
        CRUST_DK, alpha=70)
    # scoring slashes: tapered cuts with pale crumb showing through
    for sx, sy, ln, ang in [(398, 214, 128, -0.48), (524, 190, 150, -0.44),
                            (642, 206, 116, -0.40)]:
        lens(sx, sy + 6, ln, 20, ang, CRUST_DK)
        lens(sx, sy, ln, 18, ang, CRUMB)
        lens(sx, sy - 2, ln * 0.72, 7, ang, WHITE, alpha=150)
    # toasted speckles
    for sx, sy, r in [(300, 300, 9), (420, 330, 7), (560, 320, 10),
                      (680, 300, 8), (480, 140, 7), (610, 150, 6),
                      (350, 250, 6), (720, 330, 7)]:
        circle(sx, sy, r, CRUST_DK, 130)
    # flour dusting on the crust
    for sx, sy, r in [(430, 160, 26), (580, 250, 20), (330, 330, 18),
                      (660, 160, 16)]:
        ellipse(sx, sy, r, r * 0.55, WHITE, 110)


def arms_and_hands():
    # raised arms: dark outline pass, then teal
    for side in (-1, 1):
        shoulder = (512 + side * 128, 668)
        elbow = (512 + side * 238, 548)
        hand = (512 + side * 178, 402)
        polyline([shoulder, elbow, hand], 64, INK)
        polyline([shoulder, elbow, hand], 48, TEAL)
        # elbow joint rivet
        circle(elbow[0], elbow[1], 15, TEAL_DK)
        circle(elbow[0], elbow[1], 7, TEAL_LT)
        # mitten hand gripping the loaf underside
        circle(hand[0], hand[1], 42, INK)
        circle(hand[0], hand[1], 36, SHELL)
        for f in (-1, 0, 1):
            circle(hand[0] + f * 24, hand[1] - 30, 15, INK)
            circle(hand[0] + f * 24, hand[1] - 30, 11, SHELL)
        # flour on the hands
        circle(hand[0] - 8, hand[1] + 6, 14, WHITE, 200)
        circle(hand[0] + 14, hand[1] - 4, 10, WHITE, 180)


def hands_overlay():
    """Redraw the mittens in front of the loaf so the grip reads clearly."""
    for side in (-1, 1):
        hand = (512 + side * 178, 402)
        circle(hand[0], hand[1], 42, INK)
        circle(hand[0], hand[1], 36, SHELL)
        for f in (-1, 0, 1):
            circle(hand[0] + f * 24, hand[1] - 32, 16, INK)
            circle(hand[0] + f * 24, hand[1] - 32, 12, SHELL)
        circle(hand[0] - 8, hand[1] + 8, 14, WHITE, 200)
        circle(hand[0] + 15, hand[1] - 2, 10, WHITE, 180)


def robot():
    # ground shadow
    ellipse(512, 948, 250, 42, (90, 45, 25), 110)
    # feet
    for side in (-1, 1):
        rounded_rect(512 + side * 108 - 62, 896, 124, 52, 24, INK)
        rounded_rect(512 + side * 108 - 56, 890, 112, 46, 22, RED)
        rect(512 + side * 108 - 56, 922, 112, 8, WHITE, 160)
    # legs
    for side in (-1, 1):
        rect(512 + side * 108 - 22, 838, 44, 62, INK)
        rect(512 + side * 108 - 16, 838, 32, 62, TEAL_DK)
    # body: rounded trapezoid-ish shell
    rounded_rect(362, 636, 300, 238, 90, INK)
    rounded_rect(370, 644, 284, 222, 84, TEAL)
    ellipse(512, 700, 128, 66, TEAL_LT, 120)
    # apron
    polygon([(438, 676), (586, 676), (618, 856), (406, 856)], INK)
    polygon([(446, 684), (578, 684), (608, 848), (416, 848)], WHITE)
    rect(446, 684, 132, 16, RED)
    # apron pocket with a tiny heart
    rounded_rect(472, 772, 80, 62, 14, (240, 240, 235))
    rounded_rect(472, 772, 80, 62, 14, INK, 0)
    arc(512, 786, 40, 10, 0, math.pi, 5, (200, 200, 195))
    heart(512, 800, 22, RED)
    # neck
    rect(484, 612, 56, 40, INK)
    rect(490, 612, 44, 40, TEAL_DK)
    # ears / side dials
    for side in (-1, 1):
        circle(512 + side * 168, 540, 40, INK)
        circle(512 + side * 168, 540, 33, GOLD)
        circle(512 + side * 168, 540, 14, RED)
    # head shell
    rounded_rect(344, 412, 336, 232, 96, INK)
    rounded_rect(352, 420, 320, 216, 90, SHELL)
    # face screen
    rounded_rect(386, 452, 252, 152, 66, FACE)
    ellipse(512, 486, 104, 40, (90, 130, 155), 110)
    # eyes looking UP at the loaf, starry with pride
    for side in (-1, 1):
        ex = 512 + side * 62
        ellipse(ex, 516, 30, 38, EYE)
        ellipse(ex, 502, 17, 22, INK)
        circle(ex - 6, 492, 7, WHITE)
        circle(ex + 8, 514, 4, WHITE)
        # raised happy brows
        arc(ex, 478, 34, 20, math.pi * 1.15, math.pi * 1.85, 9, EYE)
    # open proud smile: a filled half-disc with a little tongue
    mouth = [(512 + 40 * math.cos(a), 550 + 34 * math.sin(a))
             for a in [math.pi * i / 20 for i in range(21)]]
    polygon(mouth, EYE)
    tongue = [(512 + 20 * math.cos(a), 572 + 12 * math.sin(a))
              for a in [math.pi * i / 16 for i in range(17)]]
    polygon(tongue, PINK)
    # rosy cheeks
    ellipse(404, 566, 26, 16, PINK, 200)
    ellipse(620, 566, 26, 16, PINK, 200)
    # chef hat, tilted jauntily on the left of the head
    for hx, hy, hr in [(386, 434, 44), (436, 414, 52), (484, 430, 40)]:
        circle(hx, hy, hr + 6, INK)
    for hx, hy, hr in [(386, 434, 44), (436, 414, 52), (484, 430, 40)]:
        circle(hx, hy, hr, WHITE)
    polygon([(368, 458), (512, 442), (515, 480), (372, 496)], INK)
    polygon([(374, 462), (506, 448), (508, 474), (378, 488)], WHITE)
    for bx in (404, 440, 476):
        thick_line((bx, 456 - (bx - 404) * 0.1), (bx + 2, 484 - (bx - 404) * 0.1),
                   5, (215, 220, 225))
    # flour dusted all over: head, body, apron
    for fx, fy, r in [(380, 470, 20), (640, 500, 16), (420, 620, 14),
                      (600, 628, 18), (392, 700, 22), (636, 730, 18),
                      (452, 740, 15), (566, 712, 12), (512, 860, 16)]:
        ellipse(fx, fy, r, r * 0.6, WHITE, 170)
    # a flour handprint on the apron
    circle(452, 812, 13, WHITE, 220)
    for f in range(4):
        circle(436 + f * 11, 792, 5, WHITE, 220)


def sparkles_and_flour():
    for sx, sy, r in [(150, 180, 34), (874, 160, 40), (120, 420, 26),
                      (904, 430, 28), (210, 640, 22), (824, 650, 24),
                      (512, 74, 30)]:
        star(sx, sy, r, GOLD)
        star(sx, sy, r * 0.55, (255, 230, 150))
    # drifting flour puffs
    for fx, fy, r in [(238, 520, 30), (792, 540, 34), (300, 760, 24),
                      (726, 770, 26), (176, 300, 22), (852, 320, 24)]:
        circle(fx, fy, r, WHITE, 75)
        circle(fx + r * 0.8, fy + 8, r * 0.65, WHITE, 60)
        circle(fx - r * 0.8, fy + 10, r * 0.55, WHITE, 50)
    # scattered flour dots
    for fx, fy in [(260, 240), (770, 250), (200, 580), (830, 600),
                   (340, 880), (690, 890), (150, 760), (880, 780)]:
        circle(fx, fy, 7, WHITE, 190)


def downscale():
    """Box-downscale the SSx render to OUT x OUT RGB rows."""
    rows = []
    for y in range(OUT):
        row = bytearray(OUT * 3)
        base0 = (y * SS) * W * 3
        base1 = (y * SS + 1) * W * 3
        for x in range(OUT):
            i0 = base0 + x * SS * 3
            i1 = base1 + x * SS * 3
            o = x * 3
            for c in range(3):
                row[o + c] = (canvas[i0 + c] + canvas[i0 + 3 + c] +
                              canvas[i1 + c] + canvas[i1 + 3 + c]) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    arms_and_hands()      # arms behind the loaf, hands grip its underside
    loaf()
    robot()
    hands_overlay()
    sparkles_and_flour()
    rows = downscale()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rows)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        size = write_png(path, rows)
    print(f"wrote {path} ({size} bytes, {OUT}x{OUT})")


if __name__ == "__main__":
    main()
