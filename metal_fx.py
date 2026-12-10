
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageChops


METAL_STYLES = [
    "Гофрированный профнастил",
    "Старая ржавая сталь",
    "Листовой металл и заклёпки",
    "Поцарапанная сталь",
    "Алюминиевые пластины",
    "Промышленная решётка",
    "Облупившаяся краска",
    "Металлические полосы",
    "Литой металл",
    "Сварные швы"
]


def _palette(colors):
    result = []
    for c in colors or []:
        try:
            result.append(tuple(max(0, min(255, int(v))) for v in c[:3]))
        except (TypeError, ValueError):
            pass

    if not result:
        result = [(145, 153, 162), (85, 95, 105), (190, 195, 200)]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1 - t) + b[i] * t)
        for i in range(3)
    )


def _shade(color, factor):
    return tuple(max(0, min(255, int(v * factor))) for v in color)


def _surface(w, h, palette, rng):
    """Многослойная металлическая поверхность с зерном и неоднородностью."""
    c1, c2, c3 = palette
    base = _mix(c1, c2, 0.38)

    img = Image.new("RGB", (w, h), base)
    px = img.load()

    # Мелкая неоднородность металла.
    for y in range(h):
        vertical = math.sin(y / max(4, h / 18)) * 5
        for x in range(w):
            grain = rng.gauss(0, 7)
            variation = int(vertical + grain)
            px[x, y] = tuple(
                max(0, min(255, base[k] + variation))
                for k in range(3)
            )

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")

    # Тонкие продольные следы проката.
    for _ in range(max(30, w // 3)):
        y = rng.randrange(h)
        alpha = rng.randint(8, 48)
        color = (255, 255, 255, alpha) if rng.random() < 0.55 else (0, 0, 0, alpha)
        d.line((0, y, w, y + rng.randint(-1, 1)), fill=color, width=1)

    # Мелкие пятна окисления и загрязнения.
    for _ in range(max(15, w // 20)):
        x, y = rng.randrange(w), rng.randrange(h)
        r = rng.randint(1, max(2, min(w, h) // 35))
        if rng.random() < 0.5:
            color = (35, 29, 23, rng.randint(15, 65))
        else:
            color = (225, 220, 205, rng.randint(10, 45))
        d.ellipse((x-r, y-r, x+r, y+r), fill=color)

    overlay = overlay.filter(ImageFilter.GaussianBlur(0.35))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)

    # Широкая полоса отражения света.
    light = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(light, "RGBA")
    center = rng.randint(0, max(0, w - 1))
    width = max(5, w // 5)

    for i in range(width):
        x = center - width // 2 + i
        if 0 <= x < w:
            distance = abs(i - width / 2) / max(1, width / 2)
            alpha = int((1 - distance) ** 2 * 65)
            ld.line((x, 0, x, h), fill=(255, 255, 255, alpha))

    light = light.filter(ImageFilter.GaussianBlur(max(2, width // 5)))
    img = Image.alpha_composite(img, light)

    return img


def _draw_scratches(d, w, h, rng, light, dark, amount=50):
    for _ in range(amount):
        x = rng.randrange(w)
        y = rng.randrange(h)
        length = rng.randint(4, max(5, w // 7))
        dy = rng.randint(-3, 3)

        d.line(
            (x, y, x + length, y + dy),
            fill=(*light, rng.randint(45, 170)),
            width=rng.choice([1, 1, 2])
        )

        if rng.random() < 0.35:
            d.line(
                (x, y + 2, x + length, y + dy + 2),
                fill=(*dark, rng.randint(35, 110)),
                width=1
            )


def _draw_dents(d, w, h, rng, light, dark, amount=12):
    for _ in range(amount):
        x, y = rng.randrange(w), rng.randrange(h)
        rx = rng.randint(4, max(5, w // 18))
        ry = rng.randint(3, max(4, h // 18))

        d.arc(
            (x-rx, y-ry, x+rx, y+ry),
            190, 350,
            fill=(*light, rng.randint(100, 210)),
            width=2
        )
        d.arc(
            (x-rx, y-ry+3, x+rx, y+ry+3),
            10, 170,
            fill=(*dark, rng.randint(100, 210)),
            width=3
        )


def _draw_rust(d, w, h, rng):
    rust_colors = [
        (112, 48, 23),
        (151, 66, 29),
        (185, 91, 39),
        (76, 43, 29)
    ]

    for _ in range(max(12, w // 18)):
        x, y = rng.randrange(w), rng.randrange(h)
        rx = rng.randint(3, max(4, w // 13))
        ry = rng.randint(3, max(4, h // 13))
        color = rng.choice(rust_colors)

        points = []
        for i in range(12):
            a = math.tau * i / 12
            scale = rng.uniform(0.55, 1.35)
            points.append((
                int(x + math.cos(a) * rx * scale),
                int(y + math.sin(a) * ry * scale)
            ))

        d.polygon(points, fill=(*color, rng.randint(90, 210)))

        d.arc(
            (x-rx, y-ry, x+rx, y+ry),
            180, 330,
            fill=(225, 145, 75, 110),
            width=2
        )


def _draw_rivets(d, w, h, rng, light, dark):
    radius = max(3, min(w, h) // 35)

    positions = [
        (radius + 5, radius + 5),
        (w - radius - 5, radius + 5),
        (radius + 5, h - radius - 5),
        (w - radius - 5, h - radius - 5)
    ]

    for x, y in positions:
        d.ellipse(
            (x-radius, y-radius, x+radius, y+radius),
            fill=(*dark, 255),
            outline=(*light, 255),
            width=2
        )
        d.arc(
            (x-radius+2, y-radius+2, x+radius-2, y+radius-2),
            190, 310,
            fill=(255, 255, 255, 210),
            width=2
        )
        d.line(
            (x-radius//2, y, x+radius//2, y),
            fill=(*dark, 230),
            width=1
        )


def _metal_piece(w, h, rng, palette, style):
    c1, c2, c3 = palette
    dark = _shade(_mix(c1, c2, 0.5), 0.35)
    light = _mix(c3, (255, 255, 255), 0.65)

    img = _surface(w, h, palette, rng)
    d = ImageDraw.Draw(img, "RGBA")

    if style == 0:
        # Реальный профнастил: округлые рёбра, тёмные впадины.
        step = max(18, w // 8)

        for x in range(-step, w + step, step):
            d.polygon(
                [(x, 0), (x+step//3, 0),
                 (x+step//3, h), (x, h)],
                fill=(*dark, 105)
            )
            d.polygon(
                [(x+step//3, 0), (x+step*2//3, 0),
                 (x+step*2//3, h), (x+step//3, h)],
                fill=(*light, 95)
            )
            d.line(
                (x+step//3, 0, x+step//3, h),
                fill=(*light, 220),
                width=max(2, step//14)
            )
            d.line(
                (x+step*2//3, 0, x+step*2//3, h),
                fill=(*dark, 180),
                width=max(2, step//16)
            )

        _draw_scratches(d, w, h, rng, light, dark, 35)
        _draw_rivets(d, w, h, rng, light, dark)

    elif style == 1:
        _draw_rust(d, w, h, rng)
        _draw_dents(d, w, h, rng, light, dark, 18)
        _draw_scratches(d, w, h, rng, light, dark, 70)

    elif style == 2:
        # Несколько состыкованных листов.
        gx = rng.randint(w//3, max(w//3, 2*w//3))
        gy = rng.randint(h//3, max(h//3, 2*h//3))

        d.line((gx, 0, gx, h), fill=(*dark, 255), width=7)
        d.line((gx-3, 0, gx-3, h), fill=(*light, 220), width=2)
        d.line((0, gy, w, gy), fill=(*dark, 255), width=7)
        d.line((0, gy-3, w, gy-3), fill=(*light, 220), width=2)

        _draw_rivets(d, w, h, rng, light, dark)
        _draw_scratches(d, w, h, rng, light, dark, 45)

    elif style == 3:
        _draw_scratches(d, w, h, rng, light, dark, max(60, w//2))
        _draw_dents(d, w, h, rng, light, dark, 15)

    elif style == 4:
        # Шлифованный алюминий.
        for y in range(0, h, 2):
            alpha = rng.randint(12, 55)
            d.line(
                (0, y, w, y),
                fill=(255, 255, 255, alpha),
                width=1
            )
        _draw_scratches(d, w, h, rng, light, dark, 25)

    elif style == 5:
        # Решётка с толщиной и тенями.
        step = max(14, min(w, h)//7)
        for x in range(0, w+step, step):
            d.line((x, 0, x, h), fill=(*dark, 240), width=7)
            d.line((x-2, 0, x-2, h), fill=(*light, 230), width=3)

        for y in range(0, h+step, step):
            d.line((0, y, w, y), fill=(*dark, 240), width=7)
            d.line((0, y-2, w, y-2), fill=(*light, 230), width=3)

    elif style == 6:
        # Краска с приподнятыми краями и ржавчиной под ней.
        _draw_rust(d, w, h, rng)

        for _ in range(max(15, w//15)):
            x, y = rng.randrange(w), rng.randrange(h)
            rx = rng.randint(4, max(5, w//12))
            ry = rng.randint(3, max(4, h//12))

            points = []
            for i in range(10):
                a = math.tau*i/10
                scale = rng.uniform(0.65, 1.2)
                points.append((
                    int(x+math.cos(a)*rx*scale),
                    int(y+math.sin(a)*ry*scale)
                ))

            d.polygon(points, fill=(*c2, 220))
            d.line(
                points+[points[0]],
                fill=(*light, 150),
                width=2
            )

    elif style == 7:
        # Полосы листового металла.
        step = max(8, h//14)
        for y in range(0, h, step):
            d.rectangle(
                (0, y, w, y+step//2),
                fill=(*light, 65)
            )
            d.line(
                (0, y, w, y),
                fill=(*light, 190),
                width=2
            )
            d.line(
                (0, y+step//2, w, y+step//2),
                fill=(*dark, 170),
                width=2
            )

        _draw_scratches(d, w, h, rng, light, dark, 35)

    elif style == 8:
        # Литой металл, глубокие вмятины.
        _draw_dents(d, w, h, rng, light, dark, 35)
        _draw_rust(d, w, h, rng)

    else:
        # Сварные швы с валиком и тепловыми следами.
        for y in range(12, h, max(20, h//7)):
            x0 = rng.randint(0, max(0, w//5))
            x1 = rng.randint(max(1, 4*w//5), max(1, w-1))

            d.line(
                (x0, y+3, x1, y+3),
                fill=(*dark, 220),
                width=9
            )
            d.line(
                (x0, y, x1, y),
                fill=(*light, 240),
                width=4
            )

            for x in range(x0, x1, max(5, w//35)):
                d.ellipse(
                    (x-2, y-2, x+2, y+2),
                    fill=(*c3, 230)
                )

    # Общие мелкие дефекты поверхности.
    _draw_scratches(d, w, h, rng, light, dark, max(15, w//12))

    return img


def _make_mask(w, h, rng, style):
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)

    if style == 0:
        # Рваный угол металлического листа.
        corner = rng.randrange(4)
        cw = int(w*rng.uniform(0.35, 0.75))
        ch = int(h*rng.uniform(0.3, 0.7))

        if corner == 0:
            pts = [(0, 0), (cw, 0), (cw//2, ch), (0, ch//2)]
        elif corner == 1:
            pts = [(w, 0), (w-cw, 0), (w-cw//2, ch), (w, ch//2)]
        elif corner == 2:
            pts = [(0, h), (cw, h), (cw//2, h-ch), (0, h-ch//2)]
        else:
            pts = [(w, h), (w-cw, h), (w-cw//2, h-ch), (w, h-ch//2)]

        d.polygon(pts, fill=255)

    elif style == 1:
        # Диагональный обломанный фрагмент.
        y = rng.randint(0, max(0, h//2))
        thickness = max(15, h//3)
        d.polygon(
            [(-20, y), (w+20, y+20),
             (w+20, y+thickness),
             (-20, y+thickness-20)],
            fill=255
        )

    elif style == 2:
        # Боковая полоса.
        width = int(w*rng.uniform(0.25, 0.48))
        x = 0 if rng.random() < 0.5 else w-width
        d.rectangle((x, 0, x+width, h), fill=255)

    elif style == 3:
        # Крупный рваный фрагмент.
        cx, cy = w//2, h//2
        points = []

        for i in range(28):
            a = math.tau*i/28
            scale = rng.uniform(0.72, 1.12)
            points.append((
                int(cx+math.cos(a)*w*0.39*scale),
                int(cy+math.sin(a)*h*0.39*scale)
            ))

        d.polygon(points, fill=255)

    else:
        # Несколько отдельных металлических обломков.
        for _ in range(rng.randint(2, 4)):
            x, y = rng.randrange(w), rng.randrange(h)
            bw = rng.randint(max(8, w//12), max(10, w//3))
            bh = rng.randint(max(8, h//12), max(10, h//3))

            d.polygon(
                [(x, y), (x+bw, y+3),
                 (x+bw-8, y+bh), (x-4, y+bh-4)],
                fill=255
            )

    # Слегка смягчаем только пиксельные края.
    return mask.filter(ImageFilter.GaussianBlur(0.7))


def draw_metal_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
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
            cx, cy = w//2, h//2
        else:
            cx = base_rng.randint(0, w)
            cy = base_rng.randint(0, h)

        objects.append((
            pw, ph, cx, cy,
            base_rng.uniform(-45, 45),
            base_rng.randrange(5),
            base_rng.randint(0, 999999)
        ))

    p = max(0.0, min(1.0, float(progress)))

    for i, obj in enumerate(objects):
        pw, ph, cx, cy, rotation, mask_style, piece_seed = obj
        piece_rng = random.Random(piece_seed)

        piece = _metal_piece(
            pw, ph, piece_rng, palette, style
        )

        mask = _make_mask(pw, ph, piece_rng, mask_style)
        piece.putalpha(mask)

        # Тень под листом.
        shadow = Image.new("RGBA", (pw, ph), (10, 9, 8, 0))
        shadow.putalpha(
            mask.filter(ImageFilter.GaussianBlur(max(4, min(pw, ph)//18)))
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

        # Незначительное движение отражения во время анимации.
        dx = 0
        if is_anim:
            dx = int(math.sin(p*math.tau*2+i)*2)

        sx = int(cx-shadow.width//2+dx+7)
        sy = int(cy-shadow.height//2+8)
        px = int(cx-piece.width//2+dx)
        py = int(cy-piece.height//2)

        canvas.alpha_composite(shadow, (sx, sy))
        canvas.alpha_composite(piece, (px, py))

    return canvas
