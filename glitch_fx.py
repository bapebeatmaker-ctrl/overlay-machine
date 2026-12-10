
import math
import random
from PIL import Image, ImageDraw


GLITCH_MODES = [
    "VHS Tracking", "VHS Head Switching", "VHS Noise", "VHS Color Bleed",
    "Horizontal Tear", "Vertical Tear", "Left Side Tear", "Right Side Tear",
    "RGB Split", "RGB Jitter", "RGB Echo", "Chromatic Offset",
    "Datamosh Blocks", "VRAM Corruption", "Macroblock Burst", "Pixel Grid",
    "TV Snow", "Analog Static", "Scanline Noise", "Sync Failure",
    "Horizontal Slice", "Vertical Slice", "Multi Slice", "Slice Wave",
    "Digital Displacement", "Signal Fold", "Signal Dropout", "Signal Warp",
    "Pixel Sorting", "Pixel Drift", "Block Shift", "Block Rain",
    "Color Bars", "Broken Color Bars", "Neon Edges", "Channel Inversion",
    "Ghost Frames", "Image Echo", "Feedback Lines", "Interference Bands",
    "Wave Distortion", "Rolling Distortion", "Frequency Noise",
    "Data Corruption", "Compressed Image", "Glitch Mosaic",
    "Digital Shards", "Raster Break", "Horizontal Displacement",
    "Vertical Displacement", "Fragment Storm", "Signal Collapse",
    "Random Digital Chaos"
]


def _safe_colors(colors):
    result = []
    for c in colors or []:
        try:
            result.append(tuple(max(0, min(255, int(v))) for v in c[:3]))
        except (TypeError, ValueError):
            pass
    return result or [(255, 40, 90), (0, 220, 255), (240, 240, 240)]


def draw_glitch_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    w = max(1, int(w))
    h = max(1, int(h))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    colors = _safe_colors(colors)

    # Режим выбирается один раз из исходного seed.
    mode = rng.randint(0, len(GLITCH_MODES) - 1)
    seed = rng.randint(1, 2**30)

    p = max(0.0, min(1.0, float(progress)))
    frame = int(p * 240) if is_anim else 0
    phase = p * math.tau * 12.0

    # Каждый кадр получает собственную случайность,
    # но выбранный алгоритм остаётся неизменным.
    r = random.Random(seed + frame * 7919)
    c1 = colors[r.randrange(len(colors))]
    c2 = colors[r.randrange(len(colors))]
    white = (245, 245, 245)

    family = mode % 7
    variant = mode // 7
    density = 1.0 + variant * 0.12

    def rect(x, y, rw, rh, color, alpha=200):
        x1 = max(0, int(x))
        y1 = max(0, int(y))
        x2 = min(w, int(x + rw))
        y2 = min(h, int(y + rh))
        if x2 > x1 and y2 > y1:
            draw.rectangle((x1, y1, x2, y2), fill=(*color, alpha))

    def line(x1, y1, x2, y2, color, alpha=200, width=1):
        draw.line(
            (int(x1), int(y1), int(x2), int(y2)),
            fill=(*color, alpha),
            width=max(1, int(width))
        )

    if family == 0:
        # VHS tracking, horizontal and vertical signal tears.
        band_count = 1 + variant % 4
        for b in range(band_count):
            center = int(
                ((p * (1.3 + b * 0.17) + b * 0.31) % 1.0) * h
            )
            bh = max(8, h // (9 + variant))
            for dy in range(-bh, bh, max(2, bh // 18)):
                y = center + dy
                shift = int(
                    math.sin(dy * 0.12 + phase + b) * w * 0.12
                    + r.randint(-w // 30, w // 30)
                )
                alpha = int(210 * (1 - abs(dy) / bh))
                rect(shift, y, w, 2, c1, alpha)
                rect(-shift, y + 2, w, 2, c2, alpha)

        for _ in range(int(12 * density)):
            y = r.randrange(h)
            x = r.randrange(max(1, w // 2))
            rect(x, y, r.randint(w // 12 + 1, w // 2), r.randint(1, 5),
                 r.choice(colors), r.randint(100, 230))

    elif family == 1:
        # RGB separation and colored channel offsets.
        count = int((18 + variant * 5) * density)
        for _ in range(count):
            y = r.randrange(h)
            sh = r.randint(2, max(3, h // 45))
            shift = r.randint(-w // 6, w // 6)
            width = r.randint(max(2, w // 8), max(3, w // 2))
            x = r.randrange(w)
            rect(x + shift, y, width, sh, c1, r.randint(100, 225))
            rect(x - shift, y + 2, width, sh, c2, r.randint(100, 225))
            if r.random() < 0.5:
                rect(x, y + 1, width // 2, 1, white, 230)

    elif family == 2:
        # Digital blocks, VRAM corruption and macroblock bursts.
        cell = max(8, min(w, h) // (20 + variant))
        count = int((18 + variant * 7) * density)

        for _ in range(count):
            x = r.randrange(w)
            y = r.randrange(h)
            bw = cell * r.randint(1, 4)
            bh = cell * r.randint(1, 3)
            col = r.choice(colors)
            rect(x, y, bw, bh, col, r.randint(100, 230))

            if r.random() < 0.65:
                for sy in range(y, min(h, y + bh), max(2, cell // 5)):
                    line(x, sy, min(w, x + bw), sy,
                         white, r.randint(80, 190))

            if r.random() < 0.35:
                rect(x, y + bh, bw, max(2, cell // 5), c2, 210)

    elif family == 3:
        # TV snow, scanlines and analog interference.
        step = max(3, min(w, h) // (90 + variant * 8))
        for _ in range(int(250 * density)):
            x = r.randrange(w)
            y = r.randrange(h)
            size = r.randint(1, step)
            rect(x, y, size, size, r.choice(colors + [white]),
                 r.randint(45, 180))

        for y in range(0, h, max(3, 7 - variant % 3)):
            if r.random() < 0.7:
                line(0, y, w, y, r.choice([c1, c2, white]),
                     r.randint(35, 115), 1)

        for _ in range(4 + variant):
            y = int((p * h * (1.5 + variant * 0.1) +
                     r.randrange(h)) % h)
            line(0, y, w, y, c1, r.randint(120, 230),
                 r.randint(2, 6))

    elif family == 4:
        # Horizontal and vertical slicing.
        vertical = variant % 2 == 1
        count = int((16 + variant * 4) * density)

        for _ in range(count):
            if vertical:
                x = r.randrange(w)
                sw = r.randint(3, max(4, w // 35))
                offset = r.randint(-h // 8, h // 8)
                rect(x, offset, sw, h, c1, 150)
                rect(x + 2, -offset, sw, h, c2, 175)
            else:
                y = r.randrange(h)
                sh = r.randint(3, max(4, h // 35))
                offset = r.randint(-w // 5, w // 5)
                rect(offset, y, w, sh, c1, 170)
                rect(-offset, y + 2, w, sh, c2, 190)

    elif family == 5:
        # Waves, displacement, signal folds and interference.
        amplitude = max(4, int(w * (0.025 + variant * 0.008)))
        count = 12 + variant * 3

        for i in range(count):
            y = int(i * h / count)
            wave = math.sin(phase + i * 0.7) * amplitude
            wave += r.randint(-amplitude // 2, amplitude // 2)
            band_h = max(2, h // (count * 3))
            rect(wave, y, w, band_h, c1, r.randint(75, 190))
            if i % 2 == 0:
                rect(-wave, y + band_h, w, 2, c2, 170)

        for _ in range(8 + variant):
            x = r.randrange(w)
            y = r.randrange(h)
            line(x, y, x + r.randint(-w // 5, w // 5),
                 y + r.randint(-h // 20, h // 20),
                 white, r.randint(100, 210), r.randint(1, 3))

    else:
        # Fragment storms, digital shards and signal collapse.
        count = int((24 + variant * 8) * density)

        for _ in range(count):
            x = r.randrange(w)
            y = r.randrange(h)
            bw = r.randint(max(3, w // 80), max(4, w // 9))
            bh = r.randint(max(3, h // 100), max(4, h // 35))
            col = r.choice(colors)

            if r.random() < 0.5:
                rect(x, y, bw, bh, col, r.randint(100, 230))
            else:
                points = [
                    (x, y),
                    (min(w, x + bw), y + r.randint(-bh, bh)),
                    (min(w, x + bw // 2), min(h, y + bh))
                ]
                draw.polygon(points, fill=(*col, r.randint(100, 220)))

        for _ in range(8 + variant):
            y = r.randrange(h)
            line(0, y, w, y + r.randint(-8, 8),
                 c2, r.randint(90, 210), r.randint(1, 3))

    return img
