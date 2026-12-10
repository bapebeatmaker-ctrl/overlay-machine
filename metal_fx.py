
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageChops


METAL_STYLES = [
    "Гофрированный профнастил",
    "Старая ржавая сталь",
    "Листовой металл и заклёпки",
    "Поцарапанная сталь",
    "Шлифованный алюминий",
    "Промышленная решётка",
    "Облупившаяся краска",
    "Металлические полосы",
    "Литой металл",
    "Сварные швы",
]


def _palette(colors):
    result = []

    for color in colors or []:
        try:
            result.append(tuple(
                max(0, min(255, int(v))) for v in color[:3]
            ))
        except (TypeError, ValueError):
            pass

    if not result:
        result = [
            (145, 153, 162),
            (85, 95, 105),
            (205, 210, 215),
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1 - t) + b[i] * t)
        for i in range(3)
    )


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color
    )


def _surface(w, h, palette, rng):
    """Металлическая основа с направленным отражением и зерном."""
    c1, c2, c3 = palette
    base = _mix(c1, c2, 0.38)

    img = Image.new("RGB", (w, h))
    px = img.load()

    light_position = rng.uniform(0.15, 0.85)
    light_width = rng.uniform(0.12, 0.35)

    for y in range(h):
        vertical = math.sin(y / max(3, h / 20)) * 3

        for x in range(w):
            position = x / max(1, w)
            distance = abs(position - light_position)

            reflection = max(
                0,
                1 - distance / light_width
            ) ** 3

            grain = rng.gauss(0, 5)
            variation = vertical + grain + reflection * 30

            px[x, y] = tuple(
                max(0, min(
                    255,
                    int(base[k] + variation)
                ))
                for k in range(3)
            )

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")

    # Мелкие продольные следы проката.
    for _ in range(max(35, w // 2)):
        y = rng.randrange(h)
        alpha = rng.randint(8, 42)

        if rng.random() < 0.55:
            color = (255, 255, 255, alpha)
        else:
            color = (0, 0, 0, alpha)

        d.line(
            (0, y, w, y + rng.choice([-1, 0, 0, 1])),
            fill=color,
            width=1
        )

    # Микропоры и загрязнения.
    for _ in range(max(20, w // 12)):
        x = rng.randrange(w)
        y = rng.randrange(h)
        radius = rng.randint(1, max(2, min(w, h) // 45))

        if rng.random() < 0.5:
            color = (20, 17, 14, rng.randint(20, 75))
        else:
            color = (230, 225, 215, rng.randint(15, 55))

        d.ellipse(
            (x-radius, y-radius, x+radius, y+radius),
            fill=color
        )

    overlay = overlay.filter(ImageFilter.GaussianBlur(0.35))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)

    # Широкое отражение.
    shine = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shine, "RGBA")

    center = int(w * light_position)
    width = max(5, int(w * light_width))

    for i in range(width):
        x = center - width // 2 + i

        if 0 <= x < w:
            distance = abs(i - width / 2) / max(1, width / 2)
            alpha = int((1 - distance) ** 2 * 95)

            sd.line(
                (x, 0, x, h),
                fill=(255, 255, 255, alpha)
            )

    shine = shine.filter(
        ImageFilter.GaussianBlur(max(2, width // 7))
    )

    return Image.alpha_composite(img, shine)


def _draw_scratches(d, w, h, rng, light, dark, amount=50):
    for _ in range(amount):
        x = rng.randrange(w)
        y = rng.randrange(h)

        length = rng.randint(4, max(5, w // 6))
        dy = rng.randint(-3, 3)

        d.line(
            (x, y, x + length, y + dy),
            fill=(*light, rng.randint(65, 185)),
            width=rng.choice([1, 1, 1, 2])
        )

        if rng.random() < 0.5:
            d.line(
                (x, y + 2, x + length, y + dy + 2),
                fill=(*dark, rng.randint(40, 130)),
                width=1
            )


def _draw_dents(d, w, h, rng, light, dark, amount=12):
    for _ in range(amount):
        x = rng.randrange(w)
        y = rng.randrange(h)

        rx = rng.randint(4, max(5, w // 16))
        ry = rng.randint(3, max(4, h // 16))

        d.arc(
            (x-rx, y-ry, x+rx, y+ry),
            190, 350,
            fill=(*light, rng.randint(100, 220)),
            width=2
        )

        d.arc(
            (x-rx, y-ry+3, x+rx, y+ry+3),
            10, 170,
            fill=(*dark, rng.randint(100, 220)),
            width=3
        )


def _draw_rust(d, w, h, rng):
    rust_colors = [
        (83, 39, 23),
        (112, 48, 23),
        (151, 66, 29),
        (185, 91, 39),
        (76, 43, 29),
    ]

    for _ in range(max(15, w // 14)):
        x = rng.randrange(w)
        y = rng.randrange(h)

        rx = rng.randint(3, max(4, w // 12))
        ry = rng.randint(3, max(4, h // 12))

        color = rng.choice(rust_colors)
        points = []

        for i in range(16):
            angle = math.tau * i / 16
            scale = rng.uniform(0.55, 1.35)

            points.append((
                int(x + math.cos(angle) * rx * scale),
                int(y + math.sin(angle) * ry * scale)
            ))

        d.polygon(
            points,
            fill=(*color, rng.randint(80, 190))
        )

        d.arc(
            (x-rx, y-ry, x+rx, y+ry),
            180, 330,
            fill=(225, 145, 75, 120),
            width=2
        )


def _draw_pitting(d, w, h, rng):
    """Мелкие выбоины и пористость поверхности."""
    for _ in range(max(30, w // 5)):
        x = rng.randrange(w)
        y = rng.randrange(h)
        r = rng.choice([1, 1, 2, 3])

        d.ellipse(
            (x-r, y-r, x+r, y+r),
            fill=(12, 13, 14, rng.randint(35, 100))
        )

        if rng.random() < 0.4:
            d.point(
                (x-1, y-1),
                fill=(245, 245, 240, rng.randint(50, 130))
            )


def _draw_rivets(d, w, h, rng, light, dark):
    radius = max(3, min(w, h) // 32)

    positions = [
        (radius + 7, radius + 7),
        (w - radius - 7, radius + 7),
        (radius + 7, h - radius - 7),
        (w - radius - 7, h - radius - 7),
    ]

    for x, y in positions:
        # Тень под головкой.
        d.ellipse(
            (x-radius-2, y-radius-1,
             x+radius+2, y+radius+3),
            fill=(*dark, 210)
        )

        # Корпус заклёпки.
        d.ellipse(
            (x-radius, y-radius,
             x+radius, y+radius),
            fill=(*_shade(light, 0.65), 255),
            outline=(*light, 255),
            width=2
        )

        d.ellipse(
            (x-radius//2, y-radius//2,
             x+radius//2, y+radius//2),
            fill=(*_shade(light, 1.25), 220)
        )

        d.arc(
            (x-radius+2, y-radius+2,
             x+radius-2, y+radius-2),
            190, 310,
            fill=(255, 255, 255, 230),
            width=2
        )


def _draw_edge_bevel(piece, mask, light, dark):
    """Фаска по краям: светлая кромка и тёмная обратная сторона."""
    w, h = mask.size

    shifted_light = ImageChops.offset(mask, -2, -2)
    shifted_dark = ImageChops.offset(mask, 2, 2)

    light_edge = ImageChops.subtract(shifted_light, mask)
    dark_edge = ImageChops.subtract(shifted_dark, mask)

    light_layer = Image.new(
        "RGBA", (w, h), (*light, 0)
    )
    light_layer.putalpha(
        light_edge.point(lambda p: int(p * 0.75))
    )

    dark_layer = Image.new(
        "RGBA", (w, h), (*dark, 0)
    )
    dark_layer.putalpha(
        dark_edge.point(lambda p: int(p * 0.8))
    )

    piece = Image.alpha_composite(piece, dark_layer)
    piece = Image.alpha_composite(piece, light_layer)

    return piece


def _metal_piece(w, h, rng, palette, style):
    c1, c2, c3 = palette

    dark = _shade(_mix(c1, c2, 0.5), 0.35)
    light = _mix(c3, (255, 255, 255), 0.65)

    img = _surface(w, h, palette, rng)
    d = ImageDraw.Draw(img, "RGBA")

    if style == 0:
        # Гофрированный профнастил.
        step = max(18, w // 8)

        for x in range(-step, w + step, step):
            d.polygon(
                [
                    (x, 0),
                    (x+step//3, 0),
                    (x+step//3, h),
                    (x, h)
                ],
                fill=(*dark, 120)
            )

            d.polygon(
                [
                    (x+step//3, 0),
                    (x+step*2//3, 0),
                    (x+step*2//3, h),
                    (x+step//3, h)
                ],
                fill=(*light, 100)
            )

            d.line(
                (x+step//3, 0, x+step//3, h),
                fill=(*light, 230),
                width=max(2, step//13)
            )

            d.line(
                (x+step*2//3, 0, x+step*2//3, h),
                fill=(*dark, 200),
                width=max(2, step//15)
            )

        _draw_rivets(d, w, h, rng, light, dark)
        _draw_scratches(d, w, h, rng, light, dark, 35)

    elif style == 1:
        # Старая ржавая сталь.
        _draw_rust(d, w, h, rng)
        _draw_pitting(d, w, h, rng)
        _draw_dents(d, w, h, rng, light, dark, 20)
        _draw_scratches(d, w, h, rng, light, dark, 65)

    elif style == 2:
        # Стыки листов, болты и металлические швы.
        gx = rng.randint(w//3, max(w//3, 2*w//3))
        gy = rng.randint(h//3, max(h//3, 2*h//3))

        d.line(
            (gx, 0, gx, h),
            fill=(*dark, 255),
            width=8
        )

        d.line(
            (gx-3, 0, gx-3, h),
            fill=(*light, 230),
            width=2
        )

        d.line(
            (0, gy, w, gy),
            fill=(*dark, 255),
            width=8
        )

        d.line(
            (0, gy-3, w, gy-3),
            fill=(*light, 230),
            width=2
        )

        _draw_rivets(d, w, h, rng, light, dark)
        _draw_scratches(d, w, h, rng, light, dark, 45)

    elif style == 3:
        # Поцарапанная сталь.
        _draw_scratches(
            d, w, h, rng, light, dark,
            max(70, w // 2)
        )
        _draw_dents(d, w, h, rng, light, dark, 15)
        _draw_pitting(d, w, h, rng)

    elif style == 4:
        # Шлифованный алюминий.
        for y in range(0, h, 2):
            alpha = rng.randint(15, 65)

            d.line(
                (0, y, w, y),
                fill=(255, 255, 255, alpha),
                width=1
            )

        _draw_scratches(d, w, h, rng, light, dark, 30)

    elif style == 5:
        # Промышленная решётка.
        step = max(14, min(w, h) // 7)

        for x in range(0, w+step, step):
            d.line(
                (x+3, 0, x+3, h),
                fill=(*dark, 230),
                width=8
            )

            d.line(
                (x, 0, x, h),
                fill=(*light, 240),
                width=3
            )

        for y in range(0, h+step, step):
            d.line(
                (0, y+3, w, y+3),
                fill=(*dark, 230),
                width=8
            )

            d.line(
                (0, y, w, y),
                fill=(*light, 240),
                width=3
            )

    elif style == 6:
        # Облупившаяся краска и ржавчина.
        _draw_rust(d, w, h, rng)

        for _ in range(max(15, w//15)):
            x = rng.randrange(w)
            y = rng.randrange(h)

            rx = rng.randint(4, max(5, w//12))
            ry = rng.randint(3, max(4, h//12))

            points = []

            for i in range(12):
                angle = math.tau * i / 12
                scale = rng.uniform(0.6, 1.25)

                points.append((
                    int(x + math.cos(angle)*rx*scale),
                    int(y + math.sin(angle)*ry*scale)
                ))

            d.polygon(points, fill=(*c2, 215))

            d.line(
                points + [points[0]],
                fill=(*light, 180),
                width=2
            )

    elif style == 7:
        # Многослойные металлические полосы.
        step = max(8, h // 14)

        for y in range(0, h, step):
            d.rectangle(
                (0, y, w, y+step//2),
                fill=(*light, 65)
            )

            d.line(
                (0, y, w, y),
                fill=(*light, 210),
                width=2
            )

            d.line(
                (0, y+step//2, w, y+step//2),
                fill=(*dark, 190),
                width=2
            )

        _draw_scratches(d, w, h, rng, light, dark, 40)

    elif style == 8:
        # Литой металл с глубокими следами обработки.
        _draw_dents(d, w, h, rng, light, dark, 35)
        _draw_pitting(d, w, h, rng)
        _draw_rust(d, w, h, rng)

    else:
        # Сварные швы с валиком и тепловыми следами.
        for y in range(12, h, max(20, h//7)):
            x0 = rng.randint(0, max(0, w//5))
            x1 = rng.randint(
                max(1, 4*w//5),
                max(1, w-1)
            )

            d.line(
                (x0, y+4, x1, y+4),
                fill=(*dark, 230),
                width=10
            )

            d.line(
                (x0, y, x1, y),
                fill=(*light, 245),
                width=4
            )

            for x in range(x0, x1, max(5, w//35)):
                d.ellipse(
                    (x-2, y-2, x+2, y+2),
                    fill=(*c3, 220)
                )

    _draw_scratches(
        d, w, h, rng, light, dark,
        max(15, w//12)
    )

    return img


def _make_mask(w, h, rng, style):
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)

    if style == 0:
        # Рваный угол листа.
        corner = rng.randrange(4)

        cw = int(w*rng.uniform(0.35, 0.75))
        ch = int(h*rng.uniform(0.3, 0.7))

        if corner == 0:
            pts = [
                (0, 0), (cw, 0),
                (cw//2, ch), (0, ch//2)
            ]
        elif corner == 1:
            pts = [
                (w, 0), (w-cw, 0),
                (w-cw//2, ch), (w, ch//2)
            ]
        elif corner == 2:
            pts = [
                (0, h), (cw, h),
                (cw//2, h-ch), (0, h-ch//2)
            ]
        else:
            pts = [
                (w, h), (w-cw, h),
                (w-cw//2, h-ch), (w, h-ch//2)
            ]

        d.polygon(pts, fill=255)

    elif style == 1:
        # Длинный обломанный фрагмент.
        y = rng.randint(0, max(0, h//2))
        thickness = max(15, h//3)

        points = [
            (-20, y),
            (w*0.25, y+4),
            (w*0.42, y-3),
            (w*0.65, y+12),
            (w+20, y+20),
            (w+20, y+thickness),
            (w*0.7, y+thickness-8),
            (w*0.4, y+thickness+5),
            (-20, y+thickness-20),
        ]

        d.polygon(points, fill=255)

    elif style == 2:
        # Боковая полоса.
        width = int(w*rng.uniform(0.25, 0.48))
        x = 0 if rng.random() < 0.5 else w-width

        d.polygon(
            [
                (x, 0),
                (x+width, 0),
                (x+width-5, h*0.3),
                (x+width+4, h*0.65),
                (x+width-3, h),
                (x, h),
                (x+5, h*0.6),
                (x-3, h*0.25),
            ],
            fill=255
        )

    elif style == 3:
        # Большой рваный фрагмент.
        cx, cy = w//2, h//2
        points = []

        for i in range(36):
            angle = math.tau * i / 36
            scale = rng.uniform(0.78, 1.12)

            points.append((
                int(cx + math.cos(angle)*w*0.39*scale),
                int(cy + math.sin(angle)*h*0.39*scale)
            ))

        d.polygon(points, fill=255)

    else:
        # Несколько отдельных обломков.
        for _ in range(rng.randint(2, 4)):
            x = rng.randrange(w)
            y = rng.randrange(h)

            bw = rng.randint(
                max(8, w//12),
                max(10, w//3)
            )

            bh = rng.randint(
                max(8, h//12),
                max(10, h//3)
            )

            d.polygon(
                [
                    (x, y),
                    (x+bw, y+3),
                    (x+bw-8, y+bh),
                    (x-4, y+bh-4),
                ],
                fill=255
            )

    return mask.filter(ImageFilter.GaussianBlur(0.65))


def draw_metal_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    """Создаёт реалистичные металлические фрагменты на прозрачном фоне."""
    w = max(1, int(w))
    h = max(1, int(h))

    seed = rng.randint(1, 2**30)
    base_rng = random.Random(seed)

    palette = _palette(colors)
    style = base_rng.randrange(len(METAL_STYLES))
    count = base_rng.randint(1, 3)

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    objects = []

    for i in range(count):
        pw = max(20, int(w*base_rng.uniform(0.32, 0.72)))
        ph = max(20, int(h*base_rng.uniform(0.2, 0.48)))

        if count == 1:
            cx = w//2
            cy = h//2
        else:
            cx = base_rng.randint(0, w)
            cy = base_rng.randint(0, h)

        objects.append((
            pw,
            ph,
            cx,
            cy,
            base_rng.uniform(-45, 45),
            base_rng.randrange(5),
            base_rng.randint(0, 999999),
        ))

    p = max(0.0, min(1.0, float(progress)))

    for i, obj in enumerate(objects):
        pw, ph, cx, cy, rotation, mask_style, piece_seed = obj

        piece_rng = random.Random(piece_seed)

        piece = _metal_piece(
            pw, ph, piece_rng, palette, style
        )

        mask = _make_mask(
            pw, ph, piece_rng, mask_style
        )

        # Фаска по рваному краю.
        piece = _draw_edge_bevel(
            piece, mask,
            _mix(palette[2], (255, 255, 255), 0.7),
            _shade(palette[1], 0.3)
        )

        piece.putalpha(mask)

        # Объёмная тень.
        blur_radius = max(4, min(pw, ph)//16)

        shadow_alpha = mask.filter(
            ImageFilter.GaussianBlur(blur_radius)
        )

        shadow = Image.new(
            "RGBA",
            (pw, ph),
            (8, 7, 6, 0)
        )

        shadow.putalpha(
            shadow_alpha.point(lambda a: int(a*0.8))
        )

        shadow = shadow.rotate(
            rotation,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        piece = piece.rotate(
            rotation,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        dx = 0
        dy = 0

        if is_anim:
            dx = int(math.sin(p*math.tau*2+i)*2)
            dy = int(math.cos(p*math.tau*2+i)*1)

        sx = int(cx-shadow.width//2+dx+7)
        sy = int(cy-shadow.height//2+dy+8)

        px = int(cx-piece.width//2+dx)
        py = int(cy-piece.height//2+dy)

        canvas.alpha_composite(shadow, (sx, sy))
        canvas.alpha_composite(piece, (px, py))

    return canvas
