
import math
import random
from PIL import Image, ImageDraw, ImageFont


WORDS = [
    "RAW", "CUT", "NOISE", "BEAT", "TAPE",
    "REC", "STOP", "PLAY", "BOOM", "KICK",
    "BASS", "LOOP", "VIBE", "DROP", "HARD",
    "DARK", "WAVE", "ZONE", "LIVE", "REAL",
    "VOID", "ERROR", "STATIC", "SIGNAL",
    "404", "808", "1999", "2026"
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
            return ImageFont.truetype(name, max(12, int(size)))
        except Exception:
            pass

    return ImageFont.load_default()


def _get_color(colors, rng):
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


def _draw_stencil(img, text, color, size, rng, angle):
    font = _font(size, rng)
    temp = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    measure = ImageDraw.Draw(temp)

    bb = measure.textbbox((0, 0), text, font=font)
    tw = max(24, bb[2] - bb[0] + 34)
    th = max(24, bb[3] - bb[1] + 30)

    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile, "RGBA")

    background = _contrast(color)

    d.rectangle(
        (2, 2, tw - 3, th - 3),
        fill=(*background, 238),
        outline=(*color, 255),
        width=max(2, size // 45)
    )

    d.text(
        (16 - bb[0], 12 - bb[1]),
        text,
        font=font,
        fill=(*color, 255),
        stroke_width=0
    )

    return tile.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )


def _draw_cutout(text, color, size, rng, angle):
    font = _font(size, rng)

    temp = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    measure = ImageDraw.Draw(temp)

    bb = measure.textbbox((0, 0), text, font=font)

    tw = max(24, bb[2] - bb[0] + 32)
    th = max(24, bb[3] - bb[1] + 28)

    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile, "RGBA")

    # Газетная бумага с небольшим неровным краем.
    paper = rng.choice([
        (232, 226, 207, 245),
        (218, 215, 200, 245),
        (242, 238, 224, 245),
        (30, 32, 35, 245)
    ])

    d.polygon(
        [
            (3, 3),
            (tw - 4, 2),
            (tw - 2, th - 4),
            (4, th - 2),
            (2, th // 2)
        ],
        fill=paper
    )

    ink = color if sum(paper[:3]) > 380 else (245, 245, 240)

    d.text(
        (16 - bb[0], 10 - bb[1]),
        text,
        font=font,
        fill=(*ink, 255)
    )

    # Имитация газетной печати.
    if rng.random() < 0.6:
        y = th - 7
        d.line(
            (6, y, tw - 6, y),
            fill=(*ink, 130),
            width=1
        )

    return tile.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )


def _draw_bold_letter(text, color, size, rng, angle):
    font = _font(size, rng)

    temp = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    measure = ImageDraw.Draw(temp)

    bb = measure.textbbox((0, 0), text, font=font)

    tw = max(24, bb[2] - bb[0] + 30)
    th = max(24, bb[3] - bb[1] + 28)

    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile, "RGBA")

    # Тёмная объёмная тень.
    d.text(
        (17 - bb[0], 14 - bb[1]),
        text,
        font=font,
        fill=(0, 0, 0, 180),
        stroke_width=max(1, size // 35),
        stroke_fill=(0, 0, 0, 180)
    )

    # Контрастный контур.
    d.text(
        (12 - bb[0], 9 - bb[1]),
        text,
        font=font,
        fill=(*color, 255),
        stroke_width=max(1, size // 45),
        stroke_fill=(*_contrast(color), 255)
    )

    return tile.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )


def _draw_spray(img, cx, cy, color, radius, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")

    for _ in range(rng.randint(35, 75)):
        angle = rng.uniform(0, math.pi * 2)
        distance = rng.uniform(0, radius)

        x = int(cx + math.cos(angle) * distance)
        y = int(cy + math.sin(angle) * distance)

        dot = rng.choice([1, 1, 2, 2, 3, 4])
        alpha = rng.randint(55, 180)

        d.ellipse(
            (x - dot, y - dot, x + dot, y + dot),
            fill=(*color, alpha)
        )

    img.alpha_composite(layer)


def _place_tile(img, tile, cx, cy):
    x = int(cx - tile.width / 2)
    y = int(cy - tile.height / 2)

    img.alpha_composite(tile, (x, y))


def draw_abc_overlay(w, h, rng, colors,
                     progress=0.5, is_anim=False):

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    if w < 1 or h < 1:
        return img

    if not colors:
        colors = [(235, 235, 235)]

    # Стабильная композиция на протяжении анимации.
    base_seed = rng.randint(1, 999999)
    local_rng = random.Random(base_seed)

    p = max(0.0, min(1.0, float(progress))) if is_anim else 1.0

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
        count = local_rng.randint(8, 15)
    else:
        count = local_rng.randint(10, 20)

    min_dim = min(w, h)

    for i in range(count):
        # Появление отдельных элементов без смены композиции.
        if is_anim:
            reveal = p * count - i
            if reveal <= 0:
                continue
        else:
            reveal = 1.0

        color = _get_color(colors, local_rng)

        if mode == "stencil":
            kind = "stencil"
        elif mode == "newspaper":
            kind = "newspaper"
        elif mode == "letters":
            kind = "letter"
        else:
            kind = local_rng.choice([
                "stencil",
                "newspaper",
                "letter"
            ])

        if kind == "stencil":
            text = local_rng.choice(WORDS)
            size = local_rng.randint(
                max(45, min_dim // 13),
                max(90, min_dim // 6)
            )
        elif kind == "newspaper":
            text = local_rng.choice(WORDS)
            size = local_rng.randint(
                max(34, min_dim // 18),
                max(75, min_dim // 9)
            )
        else:
            text = local_rng.choice(CHARS)
            size = local_rng.randint(
                max(65, min_dim // 9),
                max(150, min_dim // 3)
            )

        angle = local_rng.choice([
            0, 0, 0, -8, 8, -15, 15,
            -25, 25, 90, -90
        ])

        if kind == "stencil":
            tile = _draw_stencil(
                img, text, color, size,
                local_rng, angle
            )
        elif kind == "newspaper":
            tile = _draw_cutout(
                text, color, size,
                local_rng, angle
            )
        else:
            tile = _draw_bold_letter(
                text, color, size,
                local_rng, angle
            )

        cx = local_rng.randint(
            int(w * 0.10),
            max(int(w * 0.10), int(w * 0.90))
        )

        cy = local_rng.randint(
            int(h * 0.10),
            max(int(h * 0.10), int(h * 0.90))
        )

        _place_tile(img, tile, cx, cy)

        if kind == "stencil" and local_rng.random() < 0.35:
            _draw_spray(
                img,
                cx,
                cy,
                color,
                max(15, min_dim // 14),
                local_rng
            )

    return img
