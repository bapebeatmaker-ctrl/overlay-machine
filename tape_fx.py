
import math
import random
from PIL import Image, ImageDraw, ImageFilter


def _clamp(color):
    try:
        return tuple(
            max(0, min(255, int(v)))
            for v in color[:3]
        )
    except Exception:
        return (220, 220, 220)


def _light(color, amount):
    return tuple(
        min(255, c + amount) for c in color
    )


def _dark(color, amount):
    return tuple(
        max(0, c - amount) for c in color
    )


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1-t) + b[i] * t)
        for i in range(3)
    )


def _rough_edge(x, y, length, width, rng, side):
    points = []
    step = max(3, width // 8)

    for pos in range(0, width + step, step):
        offset = rng.randint(-3, 3)

        if side == "left":
            points.append((x + offset, y + pos))
        else:
            points.append((x + length + offset, y + pos))

    return points


def _make_tape(length, width, style, color, rng):
    pad = max(12, width // 2)

    im = Image.new(
        "RGBA",
        (length + pad*2, width + pad*2),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(im, "RGBA")

    x0 = pad
    y0 = pad
    x1 = x0 + length
    y1 = y0 + width

    color = _clamp(color)

    if style == 0:
        # Прозрачный упаковочный скотч.
        fill = (205, 222, 230, 78)
        edge = (255, 255, 255, 175)
        opacity = 75
        paper = False

    elif style == 1:
        # Старая пожелтевшая лента.
        fill = (190, 163, 112, 220)
        edge = (238, 216, 171, 245)
        opacity = 220
        paper = True

    elif style == 2:
        # Цветная виниловая изолента.
        fill = (*color, 238)
        edge = (*_light(color, 42), 255)
        opacity = 238
        paper = False

    elif style == 3:
        # Малярная лента.
        fill = (190, 181, 151, 225)
        edge = (235, 226, 198, 250)
        opacity = 225
        paper = True

    else:
        # Полупрозрачная техническая плёнка.
        fill = (*color, 125)
        edge = (*_light(color, 55), 205)
        opacity = 125
        paper = False

    left = _rough_edge(
        x0, y0, length, width, rng, "left"
    )

    right = _rough_edge(
        x0, y0, length, width, rng, "right"
    )

    polygon = left + list(reversed(right))

    # Основной материал.
    d.polygon(
        polygon,
        fill=fill,
        outline=edge
    )

    # Затемнённая нижняя кромка.
    d.line(
        (x0, y1-1, x1, y1-1),
        fill=(*_dark(color, 45), min(190, opacity)),
        width=max(1, width//18)
    )

    # Светлая верхняя кромка.
    d.line(
        (x0+2, y0+1, x1-2, y0+1),
        fill=edge,
        width=max(1, width//24)
    )

    # Продольные складки и блики.
    for _ in range(rng.randint(3, 8)):
        px = rng.randint(x0+4, max(x0+4, x1-4))
        py = rng.randint(y0+3, max(y0+3, y1-3))

        fold_len = rng.randint(
            max(3, width//5),
            max(4, width)
        )

        d.line(
            (px, py, px+fold_len, py+rng.randint(-3, 3)),
            fill=(255, 255, 255, rng.randint(25, 100)),
            width=1
        )

    # Микроцарапины и волокна.
    for _ in range(rng.randint(8, 20)):
        px = rng.randint(x0+2, max(x0+2, x1-2))
        py = rng.randint(y0+2, max(y0+2, y1-2))

        if paper:
            line_color = (95, 73, 43, rng.randint(25, 85))
        else:
            line_color = (255, 255, 255, rng.randint(20, 75))

        d.line(
            (
                px, py,
                px+rng.randint(2, 12),
                py+rng.randint(-2, 2)
            ),
            fill=line_color,
            width=1
        )

    # Мягкие отражения на плёнке.
    if not paper:
        d.line(
            (
                x0+width//2,
                y0+width//4,
                x1-width//2,
                y0+width//4
            ),
            fill=(255, 255, 255, 95),
            width=max(1, width//10)
        )

    # Бумажная лента имеет заметные волокна.
    if paper:
        for _ in range(max(5, width//2)):
            px = rng.randint(x0+2, max(x0+2, x1-2))
            py = rng.randint(y0+2, max(y0+2, y1-2))

            d.line(
                (px, py, px+rng.randint(2, 8), py),
                fill=(95, 73, 45, rng.randint(25, 85)),
                width=1
            )

    # Отогнутый угол с тенью.
    if rng.random() < 0.55:
        side = rng.choice([x0, x1])

        fold = [
            (side, y0),
            (side+rng.randint(-10, 10), y0+rng.randint(5, 13)),
            (side, y0+rng.randint(12, max(13, width//2)))
        ]

        d.polygon(
            fold,
            fill=(*_light(color, 35), 185)
        )

        d.line(
            fold[:2],
            fill=(255, 255, 255, 180),
            width=1
        )

    # Отверстия и мелкие дефекты.
    if rng.random() < 0.25:
        px = rng.randint(x0+5, max(x0+5, x1-5))
        py = rng.randint(y0+3, max(y0+3, y1-3))
        rr = max(1, width//18)

        d.ellipse(
            (px-rr, py-rr, px+rr, py+rr),
            fill=(25, 22, 18, 75)
        )

    return im


def _place(canvas, strip, cx, cy, angle):
    rotated = strip.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )

    x = int(cx - rotated.width/2)
    y = int(cy - rotated.height/2)

    # Тень под лентой.
    alpha = rotated.getchannel("A")
    shadow = Image.new(
        "RGBA", rotated.size, (0, 0, 0, 0)
    )

    shadow.putalpha(
        alpha.point(lambda a: int(a * 0.35))
    )

    shadow = shadow.filter(
        ImageFilter.GaussianBlur(
            max(2, strip.width//12)
        )
    )

    canvas.alpha_composite(
        shadow,
        (x+3, y+5)
    )

    canvas.alpha_composite(
        rotated,
        (x, y)
    )


def draw_tape_overlay(w, h, rng, colors,
                      progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA", (w, h), (0, 0, 0, 0)
    )

    if not colors:
        colors = [(225, 215, 190)]

    p = max(0.0, min(1.0, float(progress)))

    count = rng.randint(2, 6)

    min_dim = min(w, h)
    max_dim = max(w, h)

    for i in range(count):

        # Последовательное появление фрагментов.
        if is_anim:
            visibility = p * count - i

            if visibility <= 0:
                continue

            reveal = min(1.0, visibility)
        else:
            reveal = 1.0

        style = rng.randint(0, 4)
        color = _clamp(rng.choice(colors))

        width = rng.randint(
            max(14, min_dim//65),
            max(24, min_dim//25)
        )

        full_length = rng.randint(
            max(45, int(min_dim*0.22)),
            max(60, int(max_dim*0.75))
        )

        current_length = max(
            25, int(full_length*reveal)
        )

        strip = _make_tape(
            current_length,
            width,
            style,
            color,
            rng
        )

        angle = rng.choice([
            0, 0, 90, -90, 45, -45,
            rng.uniform(-35, 35)
        ])

        cx = rng.randint(
            int(w*0.12),
            max(int(w*0.12), int(w*0.88))
        )

        cy = rng.randint(
            int(h*0.10),
            max(int(h*0.10), int(h*0.90))
        )

        _place(
            img,
            strip,
            cx,
            cy,
            angle
        )

    return img
