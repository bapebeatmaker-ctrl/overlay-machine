
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter


WORDS = [
    "RAW", "CUT", "NOISE", "BEAT", "TAPE",
    "REC", "STOP", "PLAY", "BOOM", "KICK",
    "BASS", "LOOP", "DROP", "HARD", "DARK",
    "WAVE", "ZONE", "LIVE", "REAL", "VOID",
    "ERROR", "STATIC", "SIGNAL", "404", "808",
    "OVER", "LOUD", "BREAK", "SYSTEM"
]

CHARS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

FONTS = [
    "impact.ttf",
    "arialbd.ttf",
    "ariblk.ttf",
    "consolab.ttf",
    "courbd.ttf",
    "seguibl.ttf",
    "georgiab.ttf"
]


def _font(size, rng):
    names = list(FONTS)
    rng.shuffle(names)

    for name in names:
        try:
            return ImageFont.truetype(
                name, max(12, int(size))
            )
        except Exception:
            pass

    return ImageFont.load_default()


def _color(colors, rng):
    try:
        if colors:
            c = rng.choice(colors)
            return tuple(
                max(0, min(255, int(v)))
                for v in c[:3]
            )
    except Exception:
        pass

    return (235, 235, 235)


def _contrast(color):
    if sum(color) > 390:
        return (12, 14, 18)
    return (245, 245, 240)


def _measure(text, font):
    temp = Image.new("RGBA", (8, 8))
    d = ImageDraw.Draw(temp)
    return d.textbbox((0, 0), text, font=font)


def _rotate(tile, angle):
    return tile.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )


def _paste_clipped(canvas, tile, cx, cy):
    """
    Безопасное размещение с обрезкой за границами холста.
    """
    x = int(cx - tile.width / 2)
    y = int(cy - tile.height / 2)

    left = max(0, x)
    top = max(0, y)
    right = min(canvas.width, x + tile.width)
    bottom = min(canvas.height, y + tile.height)

    if right <= left or bottom <= top:
        return

    crop = tile.crop((
        left - x,
        top - y,
        right - x,
        bottom - y
    ))

    canvas.alpha_composite(crop, (left, top))


def _make_stencil(text, color, size, rng, angle):
    font = _font(size, rng)
    bb = _measure(text, font)

    tw = max(40, bb[2] - bb[0] + 42)
    th = max(35, bb[3] - bb[1] + 32)

    tile = Image.new(
        "RGBA", (tw, th), (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(tile, "RGBA")

    background = _contrast(color)

    # Тёмная основа трафаретной наклейки.
    d.rectangle(
        (4, 4, tw - 5, th - 5),
        fill=(*background, 238),
        outline=(*color, 255),
        width=max(2, size // 45)
    )

    # Небольшие сколы краски по краям.
    for _ in range(max(4, size // 12)):
        px = rng.choice([
            rng.randint(5, tw - 6),
            rng.choice([5, tw - 6])
        ])
        py = rng.choice([
            rng.randint(5, th - 6),
            rng.choice([5, th - 6])
        ])

        d.rectangle(
            (px, py, px + 1, py + 1),
            fill=(*color, rng.randint(60, 170))
        )

    d.text(
        (21 - bb[0], 15 - bb[1]),
        text,
        font=font,
        fill=(*color, 255)
    )

    # Потёртая печать.
    for _ in range(max(3, size // 18)):
        px = rng.randint(10, tw - 10)
        py = rng.randint(8, th - 8)

        d.line(
            (px, py, px + rng.randint(1, 5), py),
            fill=(*background, 130),
            width=1
        )

    return _rotate(tile, angle)


def _make_newspaper(text, color, size, rng, angle):
    font = _font(size, rng)
    bb = _measure(text, font)

    tw = max(35, bb[2] - bb[0] + 30)
    th = max(30, bb[3] - bb[1] + 27)

    tile = Image.new(
        "RGBA", (tw, th), (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(tile, "RGBA")

    paper = rng.choice([
        (232, 226, 207, 250),
        (218, 215, 200, 250),
        (242, 238, 224, 250),
        (32, 33, 35, 250)
    ])

    # Неровная газетная вырезка.
    points = [
        (rng.randint(1, 4), rng.randint(1, 4)),
        (tw-rng.randint(2, 5), rng.randint(1, 4)),
        (tw-rng.randint(1, 4), th-rng.randint(2, 5)),
        (rng.randint(1, 5), th-rng.randint(1, 4))
    ]

    d.polygon(
        points,
        fill=paper
    )

    ink = color if sum(paper[:3]) > 380 else (245, 245, 240)

    d.text(
        (14 - bb[0], 10 - bb[1]),
        text,
        font=font,
        fill=(*ink, 255)
    )

    # Полиграфические точки и линии.
    if rng.random() < 0.75:
        for _ in range(max(3, tw // 9)):
            px = rng.randint(4, max(4, tw - 5))
            py = rng.randint(3, max(3, th - 4))

            d.point(
                (px, py),
                fill=(*ink, rng.randint(35, 100))
            )

    if rng.random() < 0.65:
        y = th - 5
        d.line(
            (5, y, tw - 5, y),
            fill=(*ink, 150),
            width=1
        )

    return _rotate(tile, angle)


def _make_letter(text, color, size, rng, angle):
    font = _font(size, rng)
    bb = _measure(text, font)

    tw = max(35, bb[2] - bb[0] + 38)
    th = max(35, bb[3] - bb[1] + 38)

    tile = Image.new(
        "RGBA", (tw, th), (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(tile, "RGBA")

    x = 16 - bb[0]
    y = 12 - bb[1]

    # Объёмная тень.
    d.text(
        (x + 7, y + 8),
        text,
        font=font,
        fill=(0, 0, 0, 185),
        stroke_width=max(2, size // 24),
        stroke_fill=(0, 0, 0, 200)
    )

    # Контрастный контур.
    d.text(
        (x, y),
        text,
        font=font,
        fill=(*color, 255),
        stroke_width=max(2, size // 30),
        stroke_fill=(*_contrast(color), 255)
    )

    # Небольшой блик по верхней кромке.
    d.text(
        (x - 1, y - 2),
        text,
        font=font,
        fill=(255, 255, 255, 45)
    )

    return _rotate(tile, angle)


def _make_spray(canvas, cx, cy, color, radius, rng):
    layer = Image.new(
        "RGBA", canvas.size, (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(layer, "RGBA")

    # Мелкий аэрозольный туман.
    for _ in range(rng.randint(70, 130)):
        angle = rng.uniform(0, math.tau)
        distance = rng.uniform(0, radius)

        x = int(cx + math.cos(angle) * distance)
        y = int(cy + math.sin(angle) * distance)

        dot = rng.choice([1, 1, 1, 2, 2, 3])
        alpha = rng.randint(25, 115)

        d.ellipse(
            (x-dot, y-dot, x+dot, y+dot),
            fill=(*color, alpha)
        )

    # Более крупные капли.
    for _ in range(rng.randint(8, 18)):
        angle = rng.uniform(0, math.tau)
        distance = rng.uniform(0, radius * 1.15)

        x = int(cx + math.cos(angle) * distance)
        y = int(cy + math.sin(angle) * distance)

        dot = rng.randint(2, 5)

        d.ellipse(
            (x-dot, y-dot, x+dot, y+dot),
            fill=(*color, rng.randint(100, 210))
        )

    canvas.alpha_composite(layer)


def _make_splatter(canvas, cx, cy, color, radius, rng):
    d = ImageDraw.Draw(canvas, "RGBA")

    for _ in range(rng.randint(12, 25)):
        angle = rng.uniform(0, math.tau)
        distance = rng.uniform(0, radius)

        x = int(cx + math.cos(angle) * distance)
        y = int(cy + math.sin(angle) * distance)

        rx = rng.randint(1, 5)
        ry = rng.randint(1, 4)

        d.ellipse(
            (x-rx, y-ry, x+rx, y+ry),
            fill=(*color, rng.randint(100, 220))
        )

    # Несколько вытянутых потёков.
    for _ in range(rng.randint(2, 5)):
        x = cx + rng.randint(-radius, radius)
        y = cy + rng.randint(-radius, radius)

        length = rng.randint(5, max(6, radius // 3))

        d.line(
            (x, y, x+rng.randint(-3, 3), y+length),
            fill=(*color, rng.randint(100, 190)),
            width=rng.randint(1, 3)
        )


def draw_abc_overlay(w, h, rng, colors,
                     progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA", (w, h), (0, 0, 0, 0)
    )

    if not colors:
        colors = [(235, 235, 235)]

    # Фиксируем композицию для всей анимации.
    local_rng = random.Random(
        rng.randint(1, 999999)
    )

    p = max(0.0, min(1.0, float(progress)))

    mode = local_rng.choice([
        "stencil",
        "newspaper",
        "letters",
        "mixed",
        "spray"
    ])

    if mode == "stencil":
        count = local_rng.randint(5, 9)
    elif mode == "newspaper":
        count = local_rng.randint(5, 10)
    elif mode == "letters":
        count = local_rng.randint(7, 13)
    else:
        count = local_rng.randint(9, 17)

    min_dim = min(w, h)

    for i in range(count):
        if is_anim:
            reveal = p * count - i

            if reveal <= 0:
                continue

            fade = min(1.0, reveal)
        else:
            fade = 1.0

        color = _color(colors, local_rng)

        if mode == "stencil":
            kind = "stencil"
        elif mode == "newspaper":
            kind = "newspaper"
        elif mode == "letters":
            kind = "letter"
        elif mode == "spray":
            kind = "spray"
        else:
            kind = local_rng.choice([
                "stencil",
                "newspaper",
                "letter",
                "spray"
            ])

        if kind == "stencil":
            text = local_rng.choice(WORDS)
            size = local_rng.randint(
                max(40, min_dim // 14),
                max(75, min_dim // 6)
            )

        elif kind == "newspaper":
            text = local_rng.choice(WORDS)
            size = local_rng.randint(
                max(30, min_dim // 20),
                max(65, min_dim // 10)
            )

        elif kind == "letter":
            text = local_rng.choice(CHARS)
            size = local_rng.randint(
                max(60, min_dim // 10),
                max(140, min_dim // 3)
            )

        else:
            text = ""
            size = 0

        angle = local_rng.choice([
            0, 0, 0, -8, 8, -15, 15,
            -25, 25, 90, -90
        ])

        cx = local_rng.randint(
            int(w * 0.10),
            max(int(w * 0.10), int(w * 0.90))
        )

        cy = local_rng.randint(
            int(h * 0.10),
            max(int(h * 0.10), int(h * 0.90))
        )

        if kind == "stencil":
            tile = _make_stencil(
                text, color, size,
                local_rng, angle
            )

        elif kind == "newspaper":
            tile = _make_newspaper(
                text, color, size,
                local_rng, angle
            )

        elif kind == "letter":
            tile = _make_letter(
                text, color, size,
                local_rng, angle
            )

        else:
            _make_spray(
                img,
                cx,
                cy,
                color,
                max(20, min_dim // 13),
                local_rng
            )
            continue

        # Плавное проявление элемента.
        if fade < 1.0:
            alpha = tile.getchannel("A")
            tile.putalpha(
                alpha.point(
                    lambda a: int(a * fade)
                )
            )

        _paste_clipped(img, tile, cx, cy)

        if kind == "stencil" and local_rng.random() < 0.45:
            _make_spray(
                img,
                cx,
                cy,
                color,
                max(15, min_dim // 15),
                local_rng
            )

        if local_rng.random() < 0.18:
            _make_splatter(
                img,
                cx,
                cy,
                color,
                max(12, min_dim // 18),
                local_rng
            )

    return img
