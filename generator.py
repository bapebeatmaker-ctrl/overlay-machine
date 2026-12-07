
import math
import random

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from textures import (
    fast_erode,
    draw_corrugated_cardboard,
    draw_crumpled_paper,
    draw_film_frames,
)


CATEGORIES = [
    "1. Линии и штрихи",
    "2. Разрывы и рваная бумага",
    "3. Газета и журналы",
    "4. Царапины и грязь",
    "5. Пятна и краска",
    "6. Надписи и буквы",
    "7. Картон",
    "8. Глитч и помехи",
    "9. Геометрические фигуры",
    "10. Случайный микс",
]

WORDS_EN = [
    "OVERDRIVE", "RAW TAPE", "VOLTAGE", "ARCHIVE",
    "DISTORT", "ANALOG", "SYSTEM", "FREQUENCY",
    "CONCRETE", "NOISE", "FRAGMENT", "SIGNAL",
]

WORDS_RU = [
    "ШУМ", "АРХИВ", "СИГНАЛ", "СИСТЕМА",
    "РАЗРЫВ", "ЧАСТОТА", "ХАОС", "ФРАГМЕНТ",
    "СБОЙ", "ПОМЕХИ", "СЛЕД", "ФОРМА",
]


def _font(size, bold=True):
    names = (
        ["arialbd.ttf", "impact.ttf", "trebucbd.ttf"]
        if bold else ["arial.ttf", "georgia.ttf"]
    )

    for name in names:
        try:
            return ImageFont.truetype(name, size=max(10, size))
        except OSError:
            pass

    return ImageFont.load_default()


def _color(rng, colors):
    return rng.choice(colors) + (255,)


def _torn_paper(w, h, rng, colors):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    horizontal = rng.random() > 0.5

    if horizontal:
        y = rng.randint(int(h * 0.2), int(h * 0.8))
        thickness = rng.randint(max(30, h // 18), max(50, h // 5))
        top = []
        bottom = []

        for x in range(-20, w + 30, max(8, w // 65)):
            top.append((x, y + rng.randint(-thickness // 4, thickness // 4)))
            bottom.append((
                x,
                y + thickness + rng.randint(-thickness // 4, thickness // 4)
            ))

        polygon = top + list(reversed(bottom))

    else:
        x = rng.randint(int(w * 0.2), int(w * 0.8))
        thickness = rng.randint(max(30, w // 18), max(50, w // 5))
        left = []
        right = []

        for y in range(-20, h + 30, max(8, h // 65)):
            left.append((x + rng.randint(-thickness // 4, thickness // 4), y))
            right.append((
                x + thickness + rng.randint(-thickness // 4, thickness // 4),
                y
            ))

        polygon = left + list(reversed(right))

    draw.polygon(polygon, fill=_color(rng, colors))

    # Rough torn edges
    edge_color = (255, 255, 255, 170)

    if horizontal:
        draw.line(top, fill=edge_color, width=max(2, w // 500))
        draw.line(bottom, fill=edge_color, width=max(2, w // 500))
    else:
        draw.line(left, fill=edge_color, width=max(2, w // 500))
        draw.line(right, fill=edge_color, width=max(2, w // 500))

    return fast_erode(img, 0.12)


def _newspaper(w, h, rng, colors):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    for _ in range(rng.randint(2, 5)):
        bw = rng.randint(max(100, w // 4), max(120, w // 2))
        bh = rng.randint(max(130, h // 7), max(180, h // 3))

        x = rng.randint(-bw // 4, max(0, w - bw // 2))
        y = rng.randint(-bh // 4, max(0, h - bh // 2))

        color = _color(rng, colors)
        block = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        bd = ImageDraw.Draw(block, "RGBA")

        margin = max(8, bw // 25)

        # Newspaper headline
        headline_font = _font(max(18, bw // 12))
        body_font = _font(max(10, bw // 35), False)

        title = rng.choice(WORDS_EN + WORDS_RU)
        bd.text((margin, margin), title, fill=color, font=headline_font)

        text_y = margin + max(35, bw // 7)

        for column in range(2):
            cx = margin + column * (bw // 2)
            for row in range(rng.randint(5, 11)):
                yy = text_y + row * max(8, bh // 30)
                if yy < bh - margin:
                    line_w = rng.randint(bw // 9, bw // 2 - margin)
                    bd.line(
                        [(cx, yy), (min(bw - margin, cx + line_w), yy)],
                        fill=color,
                        width=max(1, bw // 220)
                    )

        block = block.rotate(rng.uniform(-12, 12), expand=True)
        img.alpha_composite(block, (x, y))

    return fast_erode(img, 0.15)


def _lines(w, h, rng, colors, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    phase = progress * math.tau

    for _ in range(rng.randint(5, 12)):
        color = _color(rng, colors)
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)

        angle = rng.uniform(0, math.tau)
        length = rng.randint(max(30, w // 10), max(60, w // 2))
        width = rng.randint(max(2, w // 500), max(5, w // 60))

        offset = math.sin(phase + angle) * (w * 0.025)

        points = []
        for i in range(6):
            t = i / 5
            bend = math.sin(t * math.pi * 2 + phase) * length * 0.08
            px = cx + math.cos(angle) * length * t + offset * t
            py = cy + math.sin(angle) * length * t + bend
            points.append((int(px), int(py)))

        draw.line(points, fill=color, width=width, joint="curve")

    return img


def _scratches(w, h, rng, colors, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    phase = progress * math.tau

    for _ in range(rng.randint(65, 135)):
        x = rng.randint(0, w)
        y = rng.randint(0, h)

        if rng.random() > 0.72:
            length = rng.randint(8, max(12, w // 12))
            drift = int(math.sin(phase + x * 0.01) * 5)

            draw.line(
                [(x, y), (x + length, y + drift)],
                fill=_color(rng, colors),
                width=rng.randint(1, 3)
            )
        else:
            r = rng.randint(1, max(2, w // 300))
            draw.ellipse(
                [x - r, y - r, x + r, y + r],
                fill=_color(rng, colors)
            )

    return img.filter(ImageFilter.GaussianBlur(0.25))


def _paint(w, h, rng, colors, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    phase = progress * math.tau

    for _ in range(rng.randint(4, 10)):
        cx = rng.randint(int(w * 0.1), int(w * 0.9))
        cy = rng.randint(int(h * 0.1), int(h * 0.9))
        radius = rng.randint(max(20, w // 25), max(40, w // 7))
        color = _color(rng, colors)

        points = []

        for angle in range(0, 360, 12):
            rad = math.radians(angle)
            irregularity = rng.uniform(0.65, 1.3)

            px = cx + math.cos(rad) * radius * irregularity
            py = cy + math.sin(rad) * radius * irregularity

            points.append((int(px), int(py)))

        draw.polygon(points, fill=color)

        for _ in range(rng.randint(20, 55)):
            angle = rng.uniform(0, math.tau)
            distance = rng.uniform(radius * 0.8, radius * 2.2)

            sx = int(cx + math.cos(angle) * distance)
            sy = int(cy + math.sin(angle) * distance)

            sr = rng.randint(1, max(3, w // 250))

            draw.ellipse(
                [sx - sr, sy - sr, sx + sr, sy + sr],
                fill=color
            )

    return fast_erode(img, 0.18)


def _lettering(w, h, rng, colors, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    for _ in range(rng.randint(3, 8)):
        color = _color(rng, colors)

        text = rng.choice(WORDS_EN + WORDS_RU)
        size = rng.randint(max(30, w // 12), max(60, w // 5))

        font = _font(size)
        block = Image.new("RGBA", (w, size * 2), (0, 0, 0, 0))
        draw = ImageDraw.Draw(block, "RGBA")

        draw.text((10, 5), text, fill=color, font=font)

        rotated = block.rotate(
            rng.choice([-90, -15, 0, 12, 90]),
            expand=True
        )

        x = rng.randint(-rotated.width // 3, max(0, w - rotated.width // 2))
        y = rng.randint(-rotated.height // 3, max(0, h - rotated.height // 2))

        img.alpha_composite(rotated, (x, y))

    return fast_erode(img, 0.12)


def _glitch(w, h, rng, colors, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    phase = progress * math.tau

    # User-selected colors only
    for _ in range(rng.randint(20, 55)):
        x = rng.randint(0, w)
        y = rng.randint(0, h)

        bw = rng.randint(max(10, w // 25), max(20, w // 3))
        bh = rng.randint(max(4, h // 180), max(10, h // 35))

        shift = int(math.sin(phase + y * 0.01) * (w * 0.025))

        draw.rectangle(
            [x + shift, y, x + shift + bw, y + bh],
            fill=_color(rng, colors)
        )

    for _ in range(rng.randint(5, 13)):
        y = rng.randint(0, h)
        band_h = rng.randint(max(5, h // 120), max(12, h // 30))
        shift = int(math.sin(phase + y * 0.02) * (w * 0.04))

        draw.rectangle(
            [shift, y, w + shift, y + band_h],
            fill=_color(rng, colors)
        )

    return img


def _geometry(w, h, rng, colors, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    phase = progress * math.tau

    for _ in range(rng.randint(5, 13)):
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)
        size = rng.randint(max(25, w // 25), max(50, w // 5))
        color = _color(rng, colors)

        shape = rng.choice(["circle", "rectangle", "triangle", "line"])

        drift = int(math.sin(phase + cx * 0.01) * (w * 0.025))

        if shape == "circle":
            draw.ellipse(
                [cx - size + drift, cy - size,
                 cx + size + drift, cy + size],
                outline=color,
                width=max(2, w // 300)
            )

        elif shape == "rectangle":
            draw.rectangle(
                [cx + drift, cy, cx + size + drift, cy + size],
                outline=color,
                width=max(2, w // 300)
            )

        elif shape == "triangle":
            points = [
                (cx + drift, cy - size),
                (cx - size + drift, cy + size),
                (cx + size + drift, cy + size)
            ]
            draw.polygon(points, outline=color)

        else:
            draw.line(
                [(cx + drift, cy), (cx + size + drift, cy + size)],
                fill=color,
                width=max(2, w // 250)
            )

    return img


def render_single(
    w, h, cat_index, seed, colors_rgb,
    progress=0.5, is_anim=False
):
    rng = random.Random(seed)

    colors = list(colors_rgb) or [(255, 255, 255)]
    progress = float(progress) % 1.0

    if cat_index == 0:
        img = _lines(w, h, rng, colors, progress)

    elif cat_index == 1:
        img = _torn_paper(w, h, rng, colors)

    elif cat_index == 2:
        img = _newspaper(w, h, rng, colors)

    elif cat_index == 3:
        img = _scratches(w, h, rng, colors, progress)

    elif cat_index == 4:
        img = _paint(w, h, rng, colors, progress)

    elif cat_index == 5:
        img = _lettering(w, h, rng, colors, progress)

    elif cat_index == 6:
        img = draw_corrugated_cardboard(
            w, h, rng, rng.choice(colors)
        )

    elif cat_index == 7:
        img = _glitch(w, h, rng, colors, progress)

    elif cat_index == 8:
        img = _geometry(w, h, rng, colors, progress)

    elif cat_index == 9:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

        selected = rng.sample(range(9), rng.randint(3, 6))

        for index, category in enumerate(selected):
            layer = render_single(
                w, h, category,
                seed + index * 137,
                colors,
                progress,
                is_anim
            )
            img = Image.alpha_composite(img, layer)

    else:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    if is_anim and rng.random() > 0.92:
        img = img.filter(ImageFilter.GaussianBlur(0.5))

    return img


def compose_frame(
    w, h, cat_indices, seed, colors_rgb,
    progress=0.5, is_anim=False
):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    for index, category in enumerate(cat_indices):
        layer = render_single(
            w, h, category,
            seed + index * 53,
            colors_rgb,
            progress,
            is_anim
        )

        base = Image.alpha_composite(base, layer)

    return base
