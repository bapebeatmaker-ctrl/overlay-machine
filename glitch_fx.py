
import math
import random
from PIL import Image, ImageDraw, ImageFilter


GLITCH_MODES = [
    "VHS Tracking",
    "VHS Head Switching",
    "VHS Noise",
    "VHS Color Bleed",
    "Horizontal Tear",
    "Vertical Tear",
    "Left Side Tear",
    "Right Side Tear",
    "RGB Split",
    "RGB Jitter",
    "RGB Echo",
    "Chromatic Offset",
    "Datamosh Blocks",
    "VRAM Corruption",
    "Macroblock Burst",
    "Pixel Grid",
    "TV Snow",
    "Analog Static",
    "Scanline Noise",
    "Sync Failure",
    "Horizontal Slice",
    "Vertical Slice",
    "Multi Slice",
    "Slice Wave",
    "Digital Displacement",
    "Signal Fold",
    "Signal Dropout",
    "Signal Warp",
    "Pixel Sorting",
    "Pixel Drift",
    "Block Shift",
    "Block Rain",
    "Color Bars",
    "Broken Color Bars",
    "Neon Edges",
    "Channel Inversion",
    "Ghost Frames",
    "Image Echo",
    "Feedback Lines",
    "Interference Bands",
    "Wave Distortion",
    "Rolling Distortion",
    "Frequency Noise",
    "Data Corruption",
    "Compressed Image",
    "Glitch Mosaic",
    "Digital Shards",
    "Raster Break",
    "Horizontal Displacement",
    "Vertical Displacement",
    "Fragment Storm",
    "Signal Collapse",
    "Random Digital Chaos",
]


def _safe_colors(colors):
    result = []
    for color in colors or []:
        try:
            result.append(tuple(
                max(0, min(255, int(v)))
                for v in color[:3]
            ))
        except (TypeError, ValueError):
            pass

    return result or [
        (255, 35, 90),
        (0, 220, 255),
        (240, 240, 240)
    ]


def draw_glitch_overlay(
    w, h, rng, colors, progress=0.5, is_anim=False
):
    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    colors = _safe_colors(colors)

    # Выбор режима делается один раз на seed генерации.
    mode = rng.randrange(53)
    effect_seed = rng.randrange(1, 2**30)

    p = max(0.0, min(1.0, float(progress)))
    t = p * math.tau * 3.0 if is_anim else 0.0

    # Во время анимации меняется рисунок эффекта,
    # но номер выбранного алгоритма остаётся прежним.
    r = random.Random(
        effect_seed + int(p * 100000) * 7919
    )

    c1 = colors[0]
    c2 = colors[min(1, len(colors)-1)]
    c3 = colors[min(2, len(colors)-1)]
    white = (245, 245, 245)
    black = (5, 7, 10)

    short = max(2, min(w, h) // 90)
    medium = max(4, min(w, h) // 35)

    def rect(x, y, rw, rh, color, alpha=150):
        x1 = max(0, int(x))
        y1 = max(0, int(y))
        x2 = min(w, int(x + rw))
        y2 = min(h, int(y + rh))

        if x2 > x1 and y2 > y1:
            d.rectangle(
                (x1, y1, x2-1, y2-1),
                fill=(*color[:3], max(0, min(255, int(alpha))))
            )

    def line(x1, y1, x2, y2, color, alpha=150, width=1):
        d.line(
            (int(x1), int(y1), int(x2), int(y2)),
            fill=(*color[:3], max(0, min(255, int(alpha)))),
            width=max(1, int(width))
        )

    def noise(count, palette=None, size=2):
        palette = palette or [c1, c2, c3, white]
        for _ in range(count):
            x = r.randrange(w)
            y = r.randrange(h)
            s = r.randint(1, max(1, size))
            rect(x, y, s, s, r.choice(palette), r.randint(35, 180))

    def horizontal_bands(count, thickness, amplitude, palette=None):
        palette = palette or [c1, c2, c3]
        for i in range(count):
            y = r.randrange(h)
            shift = int(
                math.sin(t + i * 1.7) * amplitude
                + r.randint(-amplitude, amplitude)
            )
            x = r.randrange(max(1, w))
            rw = r.randint(max(2, w//8), max(3, w))
            rect(x + shift, y, rw, thickness, r.choice(palette),
                 r.randint(45, 170))

    def vertical_bands(count, thickness, amplitude, palette=None):
        palette = palette or [c1, c2, c3]
        for i in range(count):
            x = r.randrange(w)
            shift = int(
                math.sin(t + i * 1.3) * amplitude
                + r.randint(-amplitude, amplitude)
            )
            y = r.randrange(h)
            rh = r.randint(max(2, h//8), max(3, h))
            rect(x, y + shift, thickness, rh, r.choice(palette),
                 r.randint(45, 170))

    # 00 — VHS TRACKING
    if mode == 0:
        center = int((p * 1.8 % 1.0) * h)
        band = max(8, h//22)
        for dy in range(-band, band, max(2, band//15)):
            a = int(190 * (1 - abs(dy)/band))
            shift = int(math.sin(dy*.13+t)*w*.12)
            rect(shift, center+dy, w, 2, c1, a)
            rect(-shift, center+dy+2, w, 2, c2, a//2)
        line(0, center, w, center, white, 220, 2)
        horizontal_bands(12, 2, w//15)

    # 01 — VHS HEAD SWITCHING
    elif mode == 1:
        y = int(h*.92 + math.sin(t)*h*.015)
        rect(0, y, w, max(5, h//35), c1, 85)
        for x in range(0, w, max(3, w//90)):
            rect(x, y+r.randint(-4, 4), w//100+2, 2,
                 r.choice([c1, c2, white]), r.randint(70, 190))
        line(0, y-3, w, y-3, white, 150, 1)

    # 02 — VHS NOISE
    elif mode == 2:
        noise(int(w*h/1500), [white, c1, c2, black], 2)
        horizontal_bands(30, 1, w//30, [white, c1, c2])

    # 03 — VHS COLOR BLEED
    elif mode == 3:
        for _ in range(45):
            y = r.randrange(h)
            x = r.randrange(w)
            length = r.randint(w//15, max(w//15+1, w//3))
            rect(x, y, length, r.randint(2, 8), c1, 70)
            rect(x+5, y+2, length, 2, c2, 90)
            rect(x+10, y+4, length, 1, c3, 70)

    # 04 — HORIZONTAL TEAR
    elif mode == 4:
        for _ in range(20):
            y = r.randrange(h)
            sh = r.randint(2, max(3, h//45))
            shift = r.randint(-w//8, w//8)
            rect(shift, y, w, sh, c1, 65)
            rect(-shift, y+sh, w, 1, white, 170)

    # 05 — VERTICAL TEAR
    elif mode == 5:
        for _ in range(18):
            x = r.randrange(w)
            sw = r.randint(2, max(3, w//50))
            shift = r.randint(-h//12, h//12)
            rect(x, shift, sw, h, c2, 75)
            line(x+sw, 0, x+sw, h, white, 110, 1)

    # 06 — LEFT SIDE TEAR
    elif mode == 6:
        edge = int(w*.38)
        for _ in range(24):
            y = r.randrange(h)
            rect(r.randint(-w//12, edge), y, edge, r.randint(2, 12),
                 c1, r.randint(60, 160))
        line(edge, 0, edge, h, white, 170, 2)

    # 07 — RIGHT SIDE TEAR
    elif mode == 7:
        edge = int(w*.62)
        for _ in range(24):
            y = r.randrange(h)
            rect(edge+r.randint(-w//12, w//12), y, w-edge,
                 r.randint(2, 12), c2, r.randint(60, 160))
        line(edge, 0, edge, h, white, 170, 2)

    # 08 — RGB SPLIT
    elif mode == 8:
        for _ in range(28):
            x, y = r.randrange(w), r.randrange(h)
            rw, rh = r.randint(w//15, max(w//15+1, w//3)), r.randint(2, 9)
            shift = r.randint(4, max(5, w//18))
            rect(x-shift, y, rw, rh, c1, 130)
            rect(x+shift, y+2, rw, rh, c2, 125)
            rect(x, y+4, rw, 1, c3, 180)

    # 09 — RGB JITTER
    elif mode == 9:
        for _ in range(100):
            x, y = r.randrange(w), r.randrange(h)
            rect(x+r.randint(-8, 8), y+r.randint(-3, 3),
                 r.randint(2, 10), 1, r.choice(colors), 150)

    # 10 — RGB ECHO
    elif mode == 10:
        for i in range(1, 9):
            y = int((p*1.3*h + i*h/9) % h)
            shift = int(math.sin(t+i)*w*.08)
            rect(shift, y, w//2, 2, colors[i % len(colors)], 65)

    # 11 — CHROMATIC OFFSET
    elif mode == 11:
        for _ in range(55):
            y = r.randrange(h)
            x = r.randrange(w)
            length = r.randint(w//20, max(w//20+1, w//5))
            line(x, y, x+length, y, c1, 150, 2)
            line(x+5, y+3, x+length+5, y+3, c2, 150, 2)

    # 12 — DATAMOSH BLOCKS
    elif mode == 12:
        for _ in range(35):
            x, y = r.randrange(w), r.randrange(h)
            bw = r.randint(medium, max(medium+1, w//7))
            bh = r.randint(short, max(short+1, h//14))
            rect(x, y, bw, bh, r.choice(colors), r.randint(45, 140))
            for sy in range(y, min(h, y+bh), max(2, short//2)):
                line(x, sy, x+bw, sy, white, 70, 1)

    # 13 — VRAM CORRUPTION
    elif mode == 13:
        for _ in range(70):
            x, y = r.randrange(w), r.randrange(h)
            bw = r.randint(3, max(4, w//30))
            bh = r.randint(3, max(4, h//35))
            rect(x, y, bw, bh, r.choice(colors), r.randint(30, 130))
            rect(x+bw, y, 2, bh, white, 100)

    # 14 — MACROBLOCK BURST
    elif mode == 14:
        cx, cy = r.randrange(w), r.randrange(h)
        for _ in range(55):
            x = cx+r.randint(-w//4, w//4)
            y = cy+r.randint(-h//5, h//5)
            size = r.randint(medium, max(medium+1, w//12))
            rect(x, y, size, size, r.choice(colors), r.randint(50, 150))

    # 15 — PIXEL GRID
    elif mode == 15:
        step = max(5, min(w, h)//35)
        for y in range(0, h, step):
            for x in range(0, w, step):
                if r.random() < .18:
                    rect(x, y, step-1, step-1,
                         r.choice(colors), r.randint(40, 125))

    # 16 — TV SNOW
    elif mode == 16:
        noise(int(w*h/500), [white, black, c1, c2], 2)

    # 17 — ANALOG STATIC
    elif mode == 17:
        for _ in range(400):
            y = r.randrange(h)
            x = r.randrange(w)
            line(x, y, x+r.randint(1, 18), y,
                 r.choice([white, c1, c2]), r.randint(50, 180), 1)

    # 18 — SCANLINE NOISE
    elif mode == 18:
        step = max(3, h//180)
        for y in range(0, h, step):
            if r.random() < .7:
                line(0, y, w, y, r.choice([white, black, c1]),
                     r.randint(20, 100), 1)

    # 19 — SYNC FAILURE
    elif mode == 19:
        for band in range(5):
            y = int((p*h*1.4 + band*h/5) % h)
            rect(0, y, w, max(3, h//90), c1, 130)
            line(0, y+3, w, y+3, white, 220, 2)

    # 20 — HORIZONTAL SLICE
    elif mode == 20:
        for _ in range(28):
            y = r.randrange(h)
            height = r.randint(2, max(3, h//35))
            shift = r.randint(-w//5, w//5)
            rect(shift, y, w, height, c1, 90)
            rect(-shift, y+height, w, 1, white, 120)

    # 21 — VERTICAL SLICE
    elif mode == 21:
        for _ in range(28):
            x = r.randrange(w)
            width = r.randint(2, max(3, w//35))
            shift = r.randint(-h//8, h//8)
            rect(x, shift, width, h, c2, 85)

    # 22 — MULTI SLICE
    elif mode == 22:
        for _ in range(55):
            y = r.randrange(h)
            x = r.randrange(w)
            rect(x, y, r.randint(w//12, max(w//12+1, w//2)),
                 r.randint(2, 8), r.choice(colors), 100)

    # 23 — SLICE WAVE
    elif mode == 23:
        for i in range(45):
            y = int(i*h/45)
            shift = int(math.sin(t+i*.35)*w*.1)
            rect(shift, y, w, max(2, h//100), c1, 90)

    # 24 — DIGITAL DISPLACEMENT
    elif mode == 24:
        for _ in range(40):
            y = r.randrange(h)
            shift = r.randint(-w//6, w//6)
            rect(shift, y, r.randint(w//8, max(w//8+1, w//2)),
                 r.randint(2, 7), c2, 110)
            line(shift, y, shift+w//5, y, white, 150, 1)

    # 25 — SIGNAL FOLD
    elif mode == 25:
        center = w//2
        for i in range(24):
            y = int(i*h/24)
            offset = int(math.sin(t+i*.6)*w*.1)
            line(center-offset, y, center+offset, y, c1, 160, 3)

    # 26 — SIGNAL DROPOUT
    elif mode == 26:
        for _ in range(35):
            y = r.randrange(h)
            x = r.randrange(w)
            rect(x, y, r.randint(w//15, max(w//15+1, w//3)),
                 r.randint(2, 5), black, 180)
            line(x, y+5, x+w//12, y+5, white, 100, 1)

    # 27 — SIGNAL WARP
    elif mode == 27:
        for y in range(0, h, max(3, h//100)):
            shift = int(math.sin(y*.025+t)*w*.045)
            line(shift, y, w+shift, y, c1, 80, 2)

    # 28 — PIXEL SORTING
    elif mode == 28:
        for _ in range(60):
            x, y = r.randrange(w), r.randrange(h)
            length = r.randint(5, max(6, w//8))
            for j in range(0, length, 3):
                rect(x+j, y, 3, 2, colors[(j//3) % len(colors)], 140)

    # 29 — PIXEL DRIFT
    elif mode == 29:
        for _ in range(180):
            x = r.randrange(w)
            y = r.randrange(h)
            dx = int(math.sin(t+x*.04)*w*.015)
            rect(x+dx, y, short, short, r.choice(colors), 130)

    # 30 — BLOCK SHIFT
    elif mode == 30:
        for _ in range(45):
            x, y = r.randrange(w), r.randrange(h)
            bw, bh = r.randint(medium, w//8+medium), r.randint(short, h//15+short)
            shift = r.randint(-w//9, w//9)
            rect(x+shift, y, bw, bh, c1, 100)
            line(x+shift, y, x+shift+bw, y, white, 140, 1)

    # 31 — BLOCK RAIN
    elif mode == 31:
        for _ in range(90):
            x = r.randrange(w)
            y = int((p*h*1.8 + r.randrange(h)) % h)
            rect(x, y, r.randint(3, 12), r.randint(5, 30),
                 r.choice(colors), r.randint(55, 150))

    # 32 — COLOR BARS
    elif mode == 32:
        palette = [
            (235, 235, 235), (230, 220, 30),
            (20, 210, 220), (20, 210, 60),
            (220, 30, 200), (220, 30, 30),
            (30, 30, 210)
        ]
        for i, color in enumerate(palette):
            rect(i*w//len(palette), int(h*.35),
                 w//len(palette)+1, int(h*.3), color, 135)

    # 33 — BROKEN COLOR BARS
    elif mode == 33:
        palette = [c1, c2, c3, white]
        for i in range(12):
            x = i*w//12
            rect(x, int(h*.3), w//12+1, int(h*.4),
                 palette[i % len(palette)], 115)
            for _ in range(5):
                y = r.randint(int(h*.3), int(h*.7))
                rect(x+r.randint(-10, 10), y, w//25, 3,
                     black, 180)

    # 34 — NEON EDGES
    elif mode == 34:
        for _ in range(45):
            x, y = r.randrange(w), r.randrange(h)
            length = r.randint(5, max(6, w//12))
            line(x, y, x+length, y, c1, 190, 2)
            line(x, y+3, x+length, y+3, c2, 150, 1)

    # 35 — CHANNEL INVERSION
    elif mode == 35:
        for _ in range(65):
            x, y = r.randrange(w), r.randrange(h)
            rw = r.randint(5, max(6, w//10))
            rh = r.randint(3, max(4, h//35))
            rect(x, y, rw, rh, white, 80)
            line(x, y+rh, x+rw, y+rh, black, 130, 1)

    # 36 — GHOST FRAMES
    elif mode == 36:
        for i in range(1, 7):
            shift = int(math.sin(t+i)*w*.025*i)
            alpha = max(20, 110-i*12)
            rect(shift, i*h//8, w//2, 2, colors[i % len(colors)], alpha)

    # 37 — IMAGE ECHO
    elif mode == 37:
        for i in range(1, 12):
            shift = int(i*w*.012*math.sin(t+i))
            y = int((p*h + i*h/12) % h)
            line(shift, y, w//2+shift, y, c2, 90-i*5, 2)

    # 38 — FEEDBACK LINES
    elif mode == 38:
        for i in range(35):
            y = int((i*h/35 + math.sin(t+i)*h*.01) % h)
            line(0, y, w, y, colors[i % len(colors)],
                 45+i*2, 1)

    # 39 — INTERFERENCE BANDS
    elif mode == 39:
        for i in range(16):
            y = int((i*h/16 + math.sin(t*2+i)*h*.025) % h)
            rect(0, y, w, max(2, h//100),
                 colors[i % len(colors)], 85)

    # 40 — WAVE DISTORTION
    elif mode == 40:
        for x in range(0, w, max(3, w//130)):
            y = int(h*.5 + math.sin(x*.025+t)*h*.12)
            line(x, y, x, y+h//5, c1, 120, 2)

    # 41 — ROLLING DISTORTION
    elif mode == 41:
        center = int((p*h*1.5) % h)
        for dy in range(-h//12, h//12, max(2, h//180)):
            shift = int(math.sin(dy*.08+t)*w*.1)
            rect(shift, center+dy, w, 2, c2,
                 int(150*(1-abs(dy)/(h//12+1))))

    # 42 — FREQUENCY NOISE
    elif mode == 42:
        for i in range(100):
            x = r.randrange(w)
            y = int(h*.5 + math.sin(i*.25+t)*h*.4)
            rect(x, y, r.randint(2, 8), 2,
                 r.choice(colors), r.randint(60, 180))

    # 43 — DATA CORRUPTION
    elif mode == 43:
        for _ in range(75):
            x, y = r.randrange(w), r.randrange(h)
            width = r.randint(2, max(3, w//18))
            height = r.randint(2, max(3, h//30))
            rect(x, y, width, height, r.choice(colors), 130)
            rect(x+width, y, 2, height, white, 170)

    # 44 — COMPRESSED IMAGE
    elif mode == 44:
        cell = max(6, min(w, h)//24)
        for y in range(0, h, cell):
            for x in range(0, w, cell):
                if r.random() < .32:
                    rect(x, y, cell, cell,
                         r.choice(colors), r.randint(35, 115))
                    line(x, y+cell-1, x+cell, y+cell-1,
                         white, 70, 1)

    # 45 — GLITCH MOSAIC
    elif mode == 45:
        cell = max(5, min(w, h)//30)
        for _ in range(130):
            x = r.randrange(w)//cell*cell
            y = r.randrange(h)//cell*cell
            rect(x, y, cell, cell,
                 r.choice(colors), r.randint(40, 150))

    # 46 — DIGITAL SHARDS
    elif mode == 46:
        for _ in range(65):
            x, y = r.randrange(w), r.randrange(h)
            dx = r.randint(-w//14, w//14)
            dy = r.randint(-h//25, h//25)
            pts = [
                (x, y),
                (max(0, min(w, x+dx)), max(0, min(h, y+dy))),
                (max(0, min(w, x+dx//2)), max(0, min(h, y+dy+medium)))
            ]
            d.polygon(pts, fill=(*r.choice(colors), 105))
            d.line(pts+[pts[0]], fill=(*white, 110), width=1)

    # 47 — RASTER BREAK
    elif mode == 47:
        for y in range(0, h, max(3, h//75)):
            if r.random() < .65:
                x = r.randint(-w//10, w//10)
                line(x, y, w+x, y, c1, r.randint(50, 150), 2)
        for _ in range(12):
            y = r.randrange(h)
            rect(0, y, w, 1, white, 180)

    # 48 — HORIZONTAL DISPLACEMENT
    elif mode == 48:
        for i in range(45):
            y = int(i*h/45)
            shift = int(math.sin(t+i*.8)*w*.08)
            rect(shift, y, w, max(2, h//100), c1, 95)

    # 49 — VERTICAL DISPLACEMENT
    elif mode == 49:
        for i in range(35):
            x = int(i*w/35)
            shift = int(math.sin(t+i*.7)*h*.07)
            rect(x, shift, max(2, w//100), h, c2, 80)

    # 50 — FRAGMENT STORM
    elif mode == 50:
        for _ in range(150):
            x, y = r.randrange(w), r.randrange(h)
            size = r.randint(2, max(3, min(w, h)//25))
            rect(x, y, size, r.randint(1, size*2),
                 r.choice(colors), r.randint(40, 170))

    # 51 — SIGNAL COLLAPSE
    elif mode == 51:
        center = int(h*.5 + math.sin(t)*h*.12)
        for i in range(30):
            width = int(w*(1-i/35))
            x = (w-width)//2 + r.randint(-w//20, w//20)
            y = center + r.randint(-h//20, h//20)
            rect(x, y, width, max(2, h//150),
                 colors[i % len(colors)], 110)
        line(0, center, w, center, white, 220, 2)

    # 52 — RANDOM DIGITAL CHAOS
    elif mode == 52:
        for _ in range(110):
            x, y = r.randrange(w), r.randrange(h)
            kind = r.randrange(4)
            color = r.choice(colors)
            if kind == 0:
                rect(x, y, r.randint(2, 30), 2, color, 130)
            elif kind == 1:
                rect(x, y, 2, r.randint(3, 35), color, 130)
            elif kind == 2:
                line(x, y, x+r.randint(-20, 20),
                     y+r.randint(-10, 10), color, 150, 2)
            else:
                rect(x, y, r.randint(2, 8), r.randint(2, 8),
                     white, 120)

    return img
