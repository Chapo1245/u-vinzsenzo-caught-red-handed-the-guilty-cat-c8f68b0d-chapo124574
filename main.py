#!/usr/bin/env python3
"""Caught red-handed: a very guilty cat, a tipped coffee mug, one caption.
Pure stdlib procedural rasterizer (2x supersampling, scanline fills)."""
import math, os, struct, sys, zlib

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

# palette
WALL   = C("f6dfba"); WALL2 = C("eecfa3"); TABLE = C("a96a3f"); TABLE2 = C("8f552f")
DARK   = C("3a2418"); CREAM = C("fff3dd"); CAT = C("f39a3d"); CAT2 = C("e07f27")
CATLT  = C("ffd9a8"); PINK = C("f28ba0"); WHITE = C("ffffff"); BLACK = C("241611")
COFFEE = C("4b2413"); COFFEE2 = C("6b3a1e"); MUG = C("d63a2f"); MUG2 = C("b02a20")
BLUE   = C("7fd4e8"); BAND = C("33200f")

def put_row(y, x0, x1, col):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0); x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def s(v):
    return v * SS

def rect(x, y, w, h, col):
    for yy in range(int(s(y)), int(s(y + h))):
        put_row(yy, int(s(x)), int(s(x + w)) - 1, col)

def poly(pts, col):
    p = [(s(x), s(y)) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(IH - 1, int(max(ys)))):
        yc = yy + 0.5
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            put_row(yy, int(xs[i]), int(xs[i + 1]), col)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for yy in range(int(s(cy - ry)), int(s(cy + ry)) + 1):
            t = ((yy + 0.5) / SS - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            put_row(yy, int(s(cx - dx)), int(s(cx + dx)), col)
    else:
        a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        poly(pts, col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def line(x1, y1, x2, y2, wdt, col):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, wdt / 2, col)

def arc(cx, cy, rx, ry, a0, a1, wdt, col):
    steps = 60
    prev = None
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        pt = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], wdt, col)
        prev = pt

def blob(cx, cy, rx, ry, wobble, col, seed=0.0):
    pts = []
    for i in range(64):
        t = 2 * math.pi * i / 64
        k = 1 + wobble * math.sin(3 * t + seed) + wobble * 0.6 * math.sin(5 * t + seed * 2)
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    poly(pts, col)

def paw(x, y, scale, rot, col):
    a = math.radians(rot)
    def tr(dx, dy):
        return (x + (dx * math.cos(a) - dy * math.sin(a)) * scale,
                y + (dx * math.sin(a) + dy * math.cos(a)) * scale)
    cx, cy = tr(0, 6)
    ellipse(cx, cy, 15 * scale, 12 * scale, col, rot)
    for dx, dy in ((-17, -8), (-6, -14), (6, -14), (17, -8)):
        tx, ty = tr(dx, dy)
        ellipse(tx, ty, 6.5 * scale, 8.5 * scale, col, rot)

# ---------------- scene ----------------
# wall + morning window glow (left, quiet)
rect(0, 0, W, 660, WALL)
rect(0, 470, W, 190, WALL2)
rect(56, 56, 250, 300, C("ffeec4"))
rect(56, 56, 250, 300, C("ffeec4"))
for x, y, w, h in ((56, 56, 250, 14), (56, 342, 250, 14), (56, 56, 14, 300),
                   (292, 56, 14, 300), (174, 56, 12, 300), (56, 198, 250, 12)):
    rect(x, y, w, h, C("c98f57"))
circle(128, 128, 34, C("ffd76e"))
# crooked picture, top right: something else also "was like that"
poly([(742, 92), (946, 70), (962, 224), (758, 246)], C("8a5a33"))
poly([(762, 112), (928, 94), (940, 208), (774, 226)], C("bfe3ea"))
circle(884, 140, 24, C("ffd76e"))
poly([(774, 226), (838, 156), (884, 200), (912, 168), (940, 208)], C("7fae6d"))

# table
rect(0, 650, W, 252, TABLE)
rect(0, 650, W, 18, C("c07f4c"))
for yy in (716, 790, 858):
    rect(0, yy, W, 5, TABLE2)
ellipse(430, 858, 330, 42, C("8a4f2a"))     # cat shadow
ellipse(792, 842, 200, 26, C("96582f"))     # mug shadow

# coffee spill: big puddle pouring right from the mug, tongue reaching the cat
blob(800, 806, 215, 52, 0.10, COFFEE, 1.3)
blob(790, 798, 185, 42, 0.12, COFFEE2, 2.1)
blob(612, 824, 120, 30, 0.14, COFFEE, 0.4)
blob(600, 820, 92, 22, 0.14, COFFEE2, 3.0)
for x, y, r in ((958, 748, 13), (986, 796, 9), (930, 862, 11), (540, 856, 8), (664, 872, 7)):
    circle(x, y, r, COFFEE)
arc(812, 792, 150, 30, 15, 150, 9, C("9a5c33"))   # glossy streak on puddle
arc(620, 816, 70, 16, 20, 140, 7, C("9a5c33"))

# paw-print trail is drawn in the foreground, after cat and mug (see below)

# ---------------- cat (big, centre-left, sitting far too neatly) ----------------
CX = 392
# body: upright pear
ellipse(CX, 650, 196, 212, DARK)
ellipse(CX, 646, 188, 204, CAT)
ellipse(CX, 690, 118, 150, CATLT)          # belly
# haunches
ellipse(CX - 158, 772, 74, 92, DARK)
ellipse(CX - 158, 768, 66, 84, CAT)
ellipse(CX + 158, 772, 74, 92, DARK)
ellipse(CX + 158, 768, 66, 84, CAT)
# tail curled tidily around the front, over the haunches
arc(CX + 2, 806, 222, 66, 6, 174, 46, DARK)
arc(CX + 2, 806, 222, 66, 6, 174, 34, CAT)
for ang in (24, 52, 84, 116, 148):
    tt = math.radians(ang)
    x, y = CX + 2 + 222 * math.cos(tt), 806 + 66 * math.sin(tt)
    line(x - 5, y - 15, x + 5, y + 15, 11, CAT2)
# front legs: dead straight, pressed together = "good cat" pose
for dx in (-48, 48):
    ellipse(CX + dx, 758, 46, 104, DARK)
    ellipse(CX + dx, 754, 38, 96, CAT)
# paws together; the right one (toward mug) is soaked in coffee
ellipse(CX - 48, 854, 56, 32, DARK)
ellipse(CX - 48, 850, 48, 25, CATLT)
ellipse(CX + 48, 854, 56, 32, DARK)
ellipse(CX + 48, 850, 48, 25, COFFEE2)
ellipse(CX + 30, 842, 22, 13, COFFEE)
for dx in (-64, -48, -32):
    line(CX + dx, 838, CX + dx, 858, 5, DARK)
for dx in (32, 48, 64):
    line(CX + dx, 838, CX + dx, 858, 5, C("2e1508"))
# coffee splashes on chest
circle(CX + 62, 612, 13, COFFEE)
circle(CX + 88, 648, 8, COFFEE)
circle(CX + 40, 652, 6, COFFEE)

# ears flattened sideways (guilt), drawn before head sides overlap
poly([(CX - 150, 300), (CX - 268, 238), (CX - 252, 356), (CX - 168, 392)], DARK)
poly([(CX - 152, 308), (CX - 244, 256), (CX - 232, 344), (CX - 168, 378)], CAT)
poly([(CX - 170, 320), (CX - 222, 286), (CX - 216, 336)], PINK)
poly([(CX + 150, 300), (CX + 268, 238), (CX + 252, 356), (CX + 168, 392)], DARK)
poly([(CX + 152, 308), (CX + 244, 256), (CX + 232, 344), (CX + 168, 378)], CAT)
poly([(CX + 170, 320), (CX + 222, 286), (CX + 216, 336)], PINK)

# head: huge
ellipse(CX, 386, 208, 186, DARK)
ellipse(CX, 380, 200, 178, CAT)
# forehead stripes
for dx, dy in ((-58, -150), (0, -162), (58, -150)):
    line(CX + dx, 380 + dy, CX + dx, 380 + dy + 44, 15, CAT2)
# muzzle
ellipse(CX, 486, 104, 66, CATLT)
# nose + flat nervous mouth
poly([(CX - 24, 452), (CX + 24, 452), (CX, 480)], PINK)
line(CX, 480, CX, 494, 6, DARK)
pts = [(CX - 58 + i * 8, 506 + (7 if i % 2 else -7)) for i in range(15)]
for i in range(len(pts) - 1):
    line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 7, DARK)
# whiskers, one with a coffee drop hanging off it
for sgn in (-1, 1):
    for dy, tilt in ((-18, -26), (2, 0), (22, 26)):
        line(CX + sgn * 78, 472 + dy, CX + sgn * 226, 472 + dy + tilt, 5, C("8a5a33"))
circle(CX + 214, 520, 10, COFFEE)
circle(CX + 214, 506, 5, COFFEE)

# eyes: enormous, pupils darted hard AWAY from the mug (to the left)
for dx in (-84, 84):
    ellipse(CX + dx, 384, 62, 72, DARK)
    ellipse(CX + dx, 380, 55, 65, WHITE)
    circle(CX + dx - 34, 366, 21, BLACK)       # pupil at far left edge
    circle(CX + dx - 41, 358, 7, WHITE)
    arc(CX + dx, 378, 56, 66, 195, 345, 9, DARK)   # upper lid line
# raised worried brows
arc(CX - 84, 322, 58, 34, 200, 330, 11, DARK)
arc(CX + 84, 322, 58, 34, 210, 340, 11, DARK)
# one big sweat drop
poly([(CX + 238, 292), (CX + 268, 352), (CX + 208, 352)], BLUE)
circle(CX + 238, 348, 30, BLUE)
ellipse(CX + 225, 340, 10, 15, WHITE)

# ---------------- mug: tipped on its side, mouth toward viewer-right ----------------
# handle on top
arc(742, 648, 62, 52, 180, 360, 34, DARK)
arc(742, 648, 62, 52, 180, 360, 22, MUG)
# body lying sideways, slightly tilted
ellipse(772, 736, 150, 104, DARK, -14)
ellipse(772, 732, 141, 95, MUG, -14)
ellipse(742, 706, 96, 52, C("e85a4c"), -14)   # highlight
# base ring at left end
ellipse(648, 766, 34, 88, DARK, -14)
ellipse(652, 764, 26, 78, MUG2, -14)
# open mouth at right end: rim + dark coffee inside, clearly a mug mouth
ellipse(896, 700, 52, 96, DARK, -14)
ellipse(896, 700, 44, 87, CREAM, -14)
ellipse(900, 702, 34, 74, COFFEE, -14)
ellipse(908, 664, 13, 30, COFFEE2, -14)
# drip pouring from the lip into the puddle
line(924, 768, 936, 812, 13, COFFEE)
circle(938, 820, 11, COFFEE)
# white paw emblem on the mug (the irony)
paw(756, 740, 1.15, -14, CREAM)

# foreground evidence: wet paw prints walk from the puddle to the cat's paw
paw(668, 862, 1.3, -84, C("2e1508"))
paw(592, 882, 1.25, -100, C("2e1508"))
paw(520, 860, 1.2, -78, C("2e1508"))

# ---------------- caption band ----------------
rect(0, 902, W, 122, BAND)
FONT = {
    'I': ["111", "010", "010", "010", "111"], 'T': ["111", "010", "010", "010", "010"],
    'W': ["10001", "10001", "10101", "11011", "10001"],
    'A': ["0110", "1001", "1111", "1001", "1001"], 'S': ["0111", "1000", "0110", "0001", "1110"],
    'L': ["1000", "1000", "1000", "1000", "1111"], 'K': ["1001", "1010", "1100", "1010", "1001"],
    'E': ["1111", "1000", "1110", "1000", "1111"], 'H': ["1001", "1001", "1111", "1001", "1001"],
    '.': ["0", "0", "0", "0", "1"], ' ': ["00"] * 5,
}
msg = "IT WAS LIKE THAT."
scale, gap = 13, 13
widths = [len(FONT[ch][0]) * scale for ch in msg]
total = sum(widths) + gap * (len(msg) - 1)
x = (W - total) // 2
for ch, wd in zip(msg, widths):
    for r, row in enumerate(FONT[ch]):
        for c, bit in enumerate(row):
            if bit == '1':
                rect(x + c * scale, 930 + r * scale, scale - 2, scale - 2, CREAM)
    x += wd + gap

# ---------------- downscale + PNG ----------------
out = bytearray(W * H * 3)
for y in range(H):
    for x in range(W):
        acc = [0, 0, 0]
        for dy in range(SS):
            base = ((y * SS + dy) * IW + x * SS) * 3
            for dx in range(SS):
                i = base + dx * 3
                acc[0] += buf[i]; acc[1] += buf[i + 1]; acc[2] += buf[i + 2]
        o = (y * W + x) * 3
        out[o] = acc[0] // 4; out[o + 1] = acc[1] // 4; out[o + 2] = acc[2] // 4

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(raw, 9)) +
       chunk(b"IEND", b""))

path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
with open(path, "wb") as f:
    f.write(png)
print(path, len(png))
