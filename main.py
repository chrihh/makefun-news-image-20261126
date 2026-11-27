#!/usr/bin/env python3
"""26 November 2026: The World in One Page.

A pure-stdlib night-edition broadsheet.  The program paints a single
1024x1024 page of the day's world news into a pixel buffer with a small
hand-drawn 5x7 font, flat-shaded scenes for the lead stories, a numbers
strip and a ticker, then encodes the buffer as a PNG with zlib/struct
only.  No clock, no randomness, no network: every run writes the same
bytes to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
"""

import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
INK = (13, 18, 28)        # page background, deep night blue
PANEL = (22, 30, 44)      # card background
PANEL2 = (28, 38, 56)
PAPER = (238, 230, 214)   # cream text
FAINT = (168, 178, 196)   # muted text
RULE = (74, 88, 110)      # hairlines
RED = (216, 64, 48)       # alarm red
AMBER = (232, 164, 52)    # fire amber
GOLD = (214, 178, 84)
TEAL = (64, 178, 172)
SKY = (96, 144, 208)
SEA = (26, 62, 96)
SMOKE = (120, 128, 140)
WHITE = (246, 246, 240)

BUF = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = c[0]
        BUF[i + 1] = c[1]
        BUF[i + 2] = c[2]


def rect(x, y, w, h, c):
    for yy in range(max(0, y), min(H, y + h)):
        base = (yy * W + max(0, x)) * 3
        for xx in range(max(0, x), min(W, x + w)):
            i = (yy * W + xx) * 3
            BUF[i] = c[0]
            BUF[i + 1] = c[1]
            BUF[i + 2] = c[2]
        _ = base


def frame(x, y, w, h, c, t=2):
    rect(x, y, w, t, c)
    rect(x, y + h - t, w, t, c)
    rect(x, y, t, h, c)
    rect(x + w - t, y, t, h, c)


def line(x0, y0, x1, y1, c, t=1):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for a in range(t):
            for b in range(t):
                put(x0 + a, y0 + b, c)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                put(xx, yy, c)


def tri(x0, y0, x1, y1, x2, y2, c):
    lo_x, hi_x = min(x0, x1, x2), max(x0, x1, x2)
    lo_y, hi_y = min(y0, y1, y2), max(y0, y1, y2)

    def edge(ax, ay, bx, by, px, py):
        return (px - ax) * (by - ay) - (py - ay) * (bx - ax)

    for yy in range(lo_y, hi_y + 1):
        for xx in range(lo_x, hi_x + 1):
            d0 = edge(x0, y0, x1, y1, xx, yy)
            d1 = edge(x1, y1, x2, y2, xx, yy)
            d2 = edge(x2, y2, x0, y0, xx, yy)
            if (d0 >= 0 and d1 >= 0 and d2 >= 0) or (d0 <= 0 and d1 <= 0 and d2 <= 0):
                put(xx, yy, c)


# ------------------------------------------------------------------- font
# 5x7 glyphs, each row a 5-bit mask, top row first.
GLYPH = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),      "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),   "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10), "X": (17, 10, 4, 4, 4, 10, 17),
    "Y": (17, 10, 4, 4, 4, 4, 4),      "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31),     "3": (14, 17, 1, 6, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),     "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),   "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),        ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),       "'": (4, 4, 8, 0, 0, 0, 0),
    "-": (0, 0, 0, 31, 0, 0, 0),       ":": (0, 12, 12, 0, 12, 12, 0),
    "!": (4, 4, 4, 4, 4, 0, 4),        "?": (14, 17, 1, 2, 4, 0, 4),
    "%": (24, 25, 2, 4, 8, 19, 3),     "+": (0, 4, 4, 31, 4, 4, 0),
    "/": (1, 1, 2, 4, 8, 16, 16),      "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),        "&": (12, 18, 20, 8, 21, 18, 13),
    "$": (4, 15, 20, 14, 5, 30, 4),    "*": (0, 21, 14, 21, 0, 0, 0),
    "•": (0, 0, 12, 12, 0, 0, 0),
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, c):
    cx = x
    for ch in s.upper():
        rows = GLYPH.get(ch, GLYPH[" "])
        for r in range(7):
            bits = rows[r]
            for col in range(5):
                if bits & (16 >> col):
                    rect(cx + col * scale, y + r * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def wrap(s, scale, max_w):
    words = s.split()
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def block(x, y, s, scale, c, max_w, leading=None):
    step = (leading or 9 * scale)
    for ln in wrap(s, scale, max_w):
        draw_text(x, y, ln, scale, c)
        y += step
    return y


def centred(y, s, scale, c, x0=0, x1=W):
    draw_text(x0 + (x1 - x0 - text_w(s, scale)) // 2, y, s, scale, c)


# ----------------------------------------------------------------- scenes
def disc_in(cx, cy, r, c, x0, y0, x1, y1):
    for yy in range(max(y0, cy - r), min(y1, cy + r + 1)):
        for xx in range(max(x0, cx - r), min(x1, cx + r + 1)):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                put(xx, yy, c)


def scene_port(x, y, w, h):
    """Lead scene: a Red Sea port at night, cranes, a ship, fire, a drone."""
    rect(x, y, w, h, (18, 34, 58))
    # smoke cloud over the port, clipped to the scene
    for cx, cy, r in ((x + 90, y + 40, 26), (x + 148, y + 28, 32),
                      (x + 214, y + 42, 24), (x + 124, y + 54, 28)):
        disc_in(cx, cy, r, SMOKE, x, y, x + w, y + h)
    # flames where the strike landed
    for fx in (x + 96, x + 128, x + 160):
        tri(fx - 16, y + 104, fx + 16, y + 104, fx, y + 56, RED)
        tri(fx - 9, y + 104, fx + 9, y + 104, fx, y + 76, AMBER)
    # cranes: two gantries standing on the quay
    for gx in (x + 300, x + 430):
        rect(gx, y + 34, 10, 82, FAINT)
        rect(gx - 60, y + 34, 170, 10, FAINT)
        line(gx + 96, y + 44, gx + 96, y + 78, FAINT, 3)
        rect(gx + 84, y + 78, 26, 16, GOLD)
    rect(x + 240, y + 114, 320, 10, (52, 62, 78))  # quay
    # sea
    rect(x, y + 124, w, h - 124, SEA)
    for i in range(12):
        sx = x + 18 + (i * 67) % (w - 60)
        sy = y + 132 + (i * 17) % max(10, h - 142)
        rect(sx, sy, 26, 3, (70, 120, 170))
    # tanker hull riding low in the foreground water
    rect(x + 330, y + 134, 230, 22, (40, 44, 52))
    rect(x + 330, y + 128, 230, 8, RED)
    rect(x + 520, y + 106, 26, 24, PAPER)
    for i in range(5):
        disc(x + 356 + i * 42, y + 145, 5, GOLD)
    # drone silhouette top-right with a red eye
    dx, dy = x + w - 110, y + 34
    rect(dx - 26, dy - 5, 52, 10, (30, 34, 42))
    line(dx - 40, dy - 16, dx - 18, dy - 2, (30, 34, 42), 4)
    line(dx + 40, dy - 16, dx + 18, dy - 2, (30, 34, 42), 4)
    disc(dx - 44, dy - 18, 7, (30, 34, 42))
    disc(dx + 44, dy - 18, 7, (30, 34, 42))
    disc(dx, dy, 4, RED)


def scene_orbit(x, y, w, h):
    """SpaceX card: Earth arc, a swarm of small satellites."""
    rect(x, y, w, h, (16, 26, 48))
    for i in range(26):
        sx = x + (i * 53) % w
        sy = y + (i * 31) % (h - 60)
        put(sx, sy, WHITE)
        put(sx + 1, sy, WHITE)
    disc_in(x + w // 2, y + h + 30, 62, SKY, x, y, x + w, y + h)
    disc_in(x + w // 2, y + h + 30, 50, (58, 108, 178), x, y, x + w, y + h)
    for i in range(9):
        a = i / 9.0
        sx = int(x + 24 + a * (w - 90))
        sy = int(y + 26 + 34 * ((i * 7) % 3) / 2.0)
        rect(sx, sy, 16, 8, GOLD)
        rect(sx - 12, sy + 1, 10, 6, TEAL)
        rect(sx + 18, sy + 1, 10, 6, TEAL)


def scene_storm(x, y, w, h):
    """Storm card: parade balloons grounded under rain and lightning."""
    rect(x, y, w, h, (30, 40, 58))
    for i in range(30):
        sx = x + (i * 37) % w
        sy = y + (i * 19) % (h - 30)
        line(sx, sy, sx - 5, sy + 14, SKY, 2)
    # lightning bolt
    bx, by = x + w - 52, y + 8
    tri(bx, by, bx + 20, by, bx + 6, by + 26, AMBER)
    tri(bx - 4, by + 22, bx + 16, by + 22, bx - 8, by + 52, AMBER)
    # a deflated parade balloon slumped on the street
    disc(x + 74, y + h - 44, 34, RED)
    disc(x + 118, y + h - 36, 26, (178, 52, 40))
    rect(x + 40, y + h - 14, 190, 6, FAINT)
    line(x + 74, y + h - 74, x + 60, y + h - 96, FAINT, 2)


# ------------------------------------------------------------------- page
def masthead():
    rect(0, 0, W, 118, PANEL)
    rect(0, 114, W, 4, GOLD)
    centred(16, "THE WORLD IN ONE PAGE", 7, PAPER)
    centred(78, "THURSDAY 26 NOVEMBER 2026  •  NIGHT EDITION  •  NO. 26", 2, GOLD)


def kicker(x, y, s, c=RED):
    rect(x, y + 2, 26, 10, c)
    draw_text(x + 36, y, s, 2, c)


def card(x, y, w, h, kick, head, body, head_scale=3, body_scale=2):
    rect(x, y, w, h, PANEL)
    frame(x, y, w, h, RULE, 2)
    kicker(x + 16, y + 14, kick)
    yy = block(x + 16, y + 42, head, head_scale, PAPER, w - 32)
    rect(x + 16, yy + 2, w - 32, 2, RULE)
    block(x + 16, yy + 12, body, body_scale, FAINT, w - 32)


def main():
    rect(0, 0, W, H, INK)
    masthead()

    # lead story, left two-thirds
    lx, ly, lw = 28, 138, 620
    rect(lx, ly, lw, 428, PANEL)
    frame(lx, ly, lw, 428, RULE, 2)
    kicker(lx + 18, ly + 16, "LEAD  •  RED SEA")
    block(lx + 18, ly + 46, "HOUTHIS HIT TWO SAUDI PORTS AS MISSILES CROSS RIYADH",
          4, PAPER, lw - 36)
    scene_port(lx + 18, ly + 168, lw - 36, 168)
    block(lx + 18, ly + 350,
          "A projectile struck Jizan port and a drone was downed near "
          "Jeddah, the Saudi-led coalition said. The Houthis claimed "
          "Saudi Arabia's largest oil refinery was also hit.",
          2, FAINT, lw - 36)

    # right rail: two stacked cards
    rx, rw = 668, 328
    rect(rx, ly, rw, 196, PANEL)
    frame(rx, ly, rw, 196, RULE, 2)
    scene_orbit(rx + 14, ly + 12, rw - 28, 72)
    kicker(rx + 16, ly + 94, "SPACE  •  ORBIT")
    block(rx + 16, ly + 118, "SPACEX CLEARED TO FLY 1 MILLION SATELLITES",
          3, PAPER, rw - 32)

    card(rx, ly + 212, rw, 216, "TRADE  •  WASHINGTON",
         "US TARIFFS UP TO 20% ON 14 NATIONS",
         "New duties on China, the EU and 12 others drew pushback "
         "from Beijing and Brussels.")

    # middle row: three cards
    my, mh, mw = 582, 218, 316
    card(28, my, mw, mh, "EGYPT  •  CAIRO",
         "31 DIE AS TANKER BURNS ON CAIRO ROAD",
         "A tanker overturned in Giza's Warraq district; 21 were "
         "injured, the health ministry said.",
         head_scale=3)
    card(354, my, mw, mh, "THAILAND  •  BANGKOK",
         "BANGKOK DEPOT BLAST HURTS SEVEN",
         "A huge explosion injured seven, four critically; nearby "
         "homes were evacuated.",
         head_scale=3)
    cx3 = 680
    rect(cx3, my, mw, mh, PANEL)
    frame(cx3, my, mw, mh, RULE, 2)
    scene_storm(cx3 + 14, my + 12, mw - 28, 76)
    kicker(cx3 + 16, my + 100, "UNITED STATES  •  STORM")
    block(cx3 + 16, my + 124, "STORM HALTS NEW YORK PARADE",
          3, PAPER, mw - 32)
    block(cx3 + 16, my + 182,
          "Put off for the first time in 100 years.",
          2, FAINT, mw - 32)

    # numbers strip
    ny = 812
    rect(28, ny, W - 56, 82, PANEL2)
    frame(28, ny, W - 56, 82, GOLD, 2)
    stats = [("31", "KILLED IN CAIRO FIRE", 4), ("1,000,000", "SPACEX SATELLITES OK'D", 3),
             ("3.5 BN", "RECORDS IN DATA LEAK", 4), ("250", "BODIES SWAPPED, UKRAINE", 4)]
    sw = (W - 56) // 4
    for i, (num, lab, ns) in enumerate(stats):
        sx = 28 + i * sw + 18
        draw_text(sx, ny + 14, num, ns, GOLD)
        block(sx, ny + 52, lab, 1, PAPER, sw - 30)

    # ticker
    ty = 906
    rect(0, ty, W, H - ty, PANEL)
    rect(0, ty, W, 4, RED)
    draw_text(28, ty + 12, "ALSO TODAY", 2, RED)
    draw_text(28, ty + 36, "KIM JONG UN CALLS FOR WIDER USE OF TACTICAL NUCLEAR WEAPONS", 2, FAINT)
    draw_text(28, ty + 64, "KUWAIT: FOUR HURT AS IRANIAN DRONES DOWNED  •  OIL RISES ON MINES", 2, FAINT)
    draw_text(28, ty + 92, "GAZA JOURNALIST KILLED IN STRIKE WINS RORY PECK PRIZE", 2, FAINT)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes())
    print("wrote", path)


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for yy in range(H):
        raw.append(0)
        raw += BUF[yy * stride:(yy + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    head = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", head)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
