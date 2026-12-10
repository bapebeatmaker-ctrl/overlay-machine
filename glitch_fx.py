
import math
import random
from PIL import Image, ImageDraw, ImageFilter


GLITCH_MODES = [
    "VHS Tracking", "VHS Head Switching", "VHS Noise",
    "VHS Color Bleed", "Horizontal Tear",
    "Vertical Tear", "Left Side Tear", "Right Side Tear",
    "RGB Split", "RGB Jitter", "RGB Echo",
    "Chromatic Offset", "Datamosh Blocks",
    "VRAM Corruption", "Macroblock Burst", "Pixel Grid",
    "TV Snow", "Analog Static", "Scanline Noise",
    "Sync Failure", "Horizontal Slice", "Vertical Slice",
    "Multi Slice", "Slice Wave", "Digital Displacement",
    "Signal Fold", "Signal Dropout", "Signal Warp",
    "Pixel Sorting", "Pixel Drift", "Block Shift",
    "Block Rain", "Color Bars", "Broken Color Bars",
    "Neon Edges", "Channel Inversion", "Ghost Frames",
    "Image Echo", "Feedback Lines", "Interference Bands",
    "Wave Distortion", "Rolling Distortion",
    "Frequency Noise", "Data Corruption",
    "Compressed Image", "Glitch Mosaic", "Digital Shards",
    "Raster Break", "Horizontal Displacement",
    "Vertical Displacement", "Fragment Storm",
    "Signal Collapse", "Random Digital Chaos"
]


def _safe_colors(colors):
    result = []
    for c in colors or []:
        try:
            result.append(tuple(
                max(0, min(255, int(v))) for v in c[:3]
            ))
        except (TypeError, ValueError):
            pass

    return result or [
        (255, 40, 90),
        (0, 220, 255),
        (240, 240, 240)
    ]


def draw_glitch_overlay(w, h, rng, colors,
                        progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    colors = _safe_colors(colors)

    # Выбор алгоритма фиксируется исходным seed.
    mode = rng.randint(0, len(GLITCH_MODES) - 1)
    seed = rng.randint(1, 2**30)

    p = max(0.0, min(1.0, float(progress)))
    frame = int(p * 240) if is_anim else 0
    phase = p * math.tau * 12.0

    # Случайность меняется между кадрами,
    # но сам выбранный алгоритм остаётся прежним.
    r = random.Random(seed + frame * 7919)

    c1 = colors[r.randrange(len(colors))]
    c2 = colors[r.randrange(len(colors))]
    c3 = colors[r.randrange(len(colors))]
    white = (245, 245, 245)
    black = (8, 10, 14)

    family = mode % 7
    variant = mode // 7
    density = 1.0 + variant * 0.12

    def rect(x, y, rw, rh, color, alpha=200):
        x1 = max(0, int(x))
        y1 = max(0, int(y))
        x2 = min(w, int(x + rw))
        y2 = min(h, int(y + rh))

        if x2 > x1 and y2 > y1:
            draw.rectangle(
                (x1, y1, x2, y2),
                fill=(*color[:3], max(0, min(255, int(alpha))))
            )

    def line(x1, y1, x2, y2, color,
             alpha=200, width=1):
        draw.line(
            (int(x1), int(y1), int(x2), int(y2)),
            fill=(*color[:3], max(0, min(255, int(alpha)))),
            width=max(1, int(width))
        )

    def noise_points(count, colors_list, size_min=1, size_max=3):
        for _ in range(count):
            x = r.randrange(w)
            y = r.randrange(h)
            size = r.randint(size_min, max(size_min, size_max))
            rect(
                x, y, size, size,
                r.choice(colors_list),
                r.randint(35, 155)
            )

    # 1. VHS TRACKING / ПОЛОСЫ СИНХРОНИЗАЦИИ.
    if family == 0:
        band_count = 1 + variant % 4
        band_h = max(5, h // (12 + variant))

        for b in range(band_count):
            center = int(
                ((p * (1.3 + b * .17) + b * .31) % 1.0) * h
            )

            for dy in range(-band_h, band_h, max(2, band_h // 18)):
                y = center + dy
                shift = int(
                    math.sin(dy * .12 + phase + b) * w * .12
                    + r.randint(-max(1, w // 30), max(1, w // 30))
                )

                alpha = int(
                    205 * max(0, 1 - abs(dy) / band_h)
                )

                rect(shift, y, w, 2, c1, alpha)
                rect(-shift, y + 2, w, 2, c2, alpha // 2)

            # Яркая линия срыва синхронизации.
            line(
                0, center, w, center,
                white, r.randint(100, 220), r.randint(1, 3)
            )

        for _ in range(int(14 * density)):
            y = r.randrange(h)
            x = r.randrange(max(1, w // 2))
            rect(
                x, y,
                r.randint(max(2, w // 12), max(3, w // 2)),
                r.randint(1, 4),
                r.choice(colors),
                r.randint(65, 190)
            )

        # Узкая зона помех у нижнего края.
        if variant % 2 == 0:
            y = int(h * .91)
            for x in range(0, w, max(4, w // 100)):
                jitter = r.randint(-3, 3)
                rect(
                    x, y + jitter,
                    max(2, w // 90), 2,
                    r.choice([c1, c2, white]),
                    r.randint(80, 190)
                )

    # 2. RGB SPLIT / ХРОМАТИЧЕСКОЕ СМЕЩЕНИЕ.
    elif family == 1:
        count = int((18 + variant * 5) * density)

        for _ in range(count):
            y = r.randrange(h)
            sh = r.randint(2, max(3, h // 45))
            shift = r.randint(-max(1, w // 6), max(1, w // 6))
            width = r.randint(max(2, w // 8), max(3, w // 2))
            x = r.randrange(w)

            rect(x + shift, y, width, sh, c1, r.randint(80, 180))
            rect(x - shift, y + 2, width, sh, c2, r.randint(70, 165))

            if r.random() < .5:
                rect(x, y + 1, width // 2, 1, white, 220)

        # Тонкие цветные контуры и короткие RGB-штрихи.
        for _ in range(10 + variant * 2):
            y = r.randrange(h)
            x = r.randrange(w)
            length = r.randint(max(3, w // 25), max(4, w // 7))

            line(x, y, x + length, y, c1, 170, 1)
            line(x + 2, y + 2, x + length + 2, y + 2, c2, 160, 1)

    # 3. DATAMOSH / VRAM / ЦИФРОВЫЕ БЛОКИ.
    elif family == 2:
        cell = max(8, min(w, h) // (20 + variant))
        count = int((18 + variant * 7) * density)

        for _ in range(count):
            x = r.randrange(w)
            y = r.randrange(h)
            bw = cell * r.randint(1, 4)
            bh = cell * r.randint(1, 3)
            col = r.choice(colors)

            # Не сплошные кирпичи: блоки с разной прозрачностью.
            rect(x, y, bw, bh, col, r.randint(35, 125))

            if r.random() < .7:
                for sy in range(y, min(h, y + bh), max(2, cell // 5)):
                    line(
                        x, sy, min(w, x + bw), sy,
                        white, r.randint(45, 145), 1
                    )

            if r.random() < .5:
                rect(
                    x, y + bh, bw,
                    max(2, cell // 5), c2, 150
                )

            if r.random() < .35:
                rect(
                    x + bw, y,
                    max(2, cell // 4), bh,
                    c1, 170
                )

        # Редкие цифровые обломки.
        noise_points(
            int(35 * density),
            colors + [white],
            1,
            max(2, cell // 3)
        )

    # 4. TV SNOW / АНАЛОГОВЫЙ ШУМ / СТРОКИ.
    elif family == 3:
        step = max(3, min(w, h) // (90 + variant * 8))

        noise_points(
            int(250 * density),
            colors + [white, black],
            1,
            step
        )

        # Нерегулярные строки разной яркости.
        for y in range(0, h, max(3, 7 - variant % 3)):
            if r.random() < .7:
                line(
                    0, y, w, y,
                    r.choice([c1, c2, white]),
                    r.randint(25, 100), 1
                )

        # Плавающие яркие помехи.
        for _ in range(4 + variant):
            y = int(
                (p * h * (1.5 + variant * .1) + r.randrange(h)) % h
            )
            line(
                0, y, w, y,
                c1, r.randint(100, 220), r.randint(2, 5)
            )

        # Отдельные горизонтальные вспышки.
        for _ in range(8):
            x = r.randrange(w)
            y = r.randrange(h)
            rect(
                x, y,
                r.randint(2, max(3, w // 18)),
                1,
                white, r.randint(80, 170)
            )

    # 5. HORIZONTAL / VERTICAL SLICES.
    elif family == 4:
        vertical = variant % 2 == 1
        count = int((16 + variant * 4) * density)

        for _ in range(count):
            if vertical:
                x = r.randrange(w)
                sw = r.randint(3, max(4, w // 35))
                offset = r.randint(-max(1, h // 8), max(1, h // 8))

                rect(x, offset, sw, h, c1, r.randint(35, 105))
                rect(x + 2, -offset, sw, h, c2, r.randint(45, 120))

                line(
                    x, 0, x, h,
                    white, r.randint(30, 95), 1
                )
            else:
                y = r.randrange(h)
                sh = r.randint(3, max(4, h // 35))
                offset = r.randint(-max(1, w // 5), max(1, w // 5))

                rect(offset, y, w, sh, c1, r.randint(40, 115))
                rect(-offset, y + 2, w, sh, c2, r.randint(45, 125))

                line(
                    0, y, w, y,
                    white, r.randint(40, 120), 1
                )

    # 6. WAVE / SIGNAL WARP / ИСКАЖЕНИЕ СИГНАЛА.
    elif family == 5:
        amplitude = max(
            4, int(w * (.025 + variant * .008))
        )
        count = 12 + variant * 3

        for i in range(count):
            y = int(i * h / count)
            wave = math.sin(phase + i * .7) * amplitude
            wave += r.randint(
                -max(1, amplitude // 2),
                max(1, amplitude // 2)
            )

            band_h = max(2, h // (count * 3))

            rect(
                wave, y, w, band_h,
                c1, r.randint(40, 125)
            )

            if i % 2 == 0:
                rect(
                    -wave, y + band_h, w, 2,
                    c2, r.randint(70, 160)
                )

        # Частотные колебания.
        for _ in range(8 + variant):
            x = r.randrange(w)
            y = r.randrange(h)

            line(
                x, y,
                x + r.randint(-max(1, w // 5), max(1, w // 5)),
                y + r.randint(-max(1, h // 20), max(1, h // 20)),
                white, r.randint(70, 190), r.randint(1, 3)
            )

        # Тонкие волновые линии.
        for k in range(5):
            points = []
            for x in range(0, w, max(4, w // 100)):
                y = (
                    int(h * (.25 + k * .1))
                    + int(math.sin(x * .025 + phase + k) * amplitude * .3)
                )
                points.append((x, y))

            if len(points) > 1:
                draw.line(
                    points,
                    fill=(*c2, 85),
                    width=1
                )

    # 7. FRAGMENTS / SHARDS / SIGNAL COLLAPSE.
    else:
        count = int((24 + variant * 8) * density)

        for _ in range(count):
            x = r.randrange(w)
            y = r.randrange(h)
            bw = r.randint(max(3, w // 80), max(4, w // 9))
            bh = r.randint(max(3, h // 100), max(4, h // 35))
            col = r.choice(colors)

            if r.random() < .5:
                rect(
                    x, y, bw, bh,
                    col, r.randint(40, 130)
                )
            else:
                points = [
                    (x, y),
                    (min(w, x + bw), max(0, min(h, y + r.randint(-bh, bh)))),
                    (min(w, x + bw // 2), min(h, y + bh))
                ]

                draw.polygon(
                    points,
                    fill=(*col, r.randint(55, 155))
                )

                if r.random() < .6:
                    draw.line(
                        points + [points[0]],
                        fill=(*white, 100),
                        width=1
                    )

        # Рваные горизонтальные разрывы.
        for _ in range(8 + variant):
            y = r.randrange(h)
            offset = r.randint(-max(1, w // 10), max(1, w // 10))

            line(
                offset, y, w, y + r.randint(-4, 4),
                c2, r.randint(65, 175), r.randint(1, 3)
            )

        # Остаточные цифровые точки.
        noise_points(
            int(45 * density),
            colors + [white],
            1,
            3
        )

    # Лёгкие сканирующие полосы поверх эффекта.
    # Они не закрывают кадр сплошным цветом.
    if variant % 3 == 0:
        scan_step = max(8, h // 120)
        for y in range(0, h, scan_step):
            if r.random() < .45:
                line(
                    0, y, w, y,
                    black, r.randint(15, 45), 1
                )

    return img
