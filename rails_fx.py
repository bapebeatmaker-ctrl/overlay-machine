
import math
import random

from PIL import Image, ImageDraw, ImageFilter


def _mix(a, b, t):
    return tuple(
        max(0, min(255, int(a[i] * (1 - t) + b[i] * t)))
        for i in range(3)
    )


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color
    )


def _palette(colors):
    result = []

    for color in colors or []:
        try:
            result.append(tuple(
                max(0, min(255, int(v)))
                for v in color[:3]
            ))
        except (TypeError, ValueError):
            pass

    if not result:
        result = [
            (115, 82, 55),
            (150, 160, 170),
            (85, 88, 92),
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _path_points(w, h, horizon, center, gauge, curve, steps=100):
    left = []
    right = []

    for i in range(steps + 1):
        t = i / steps
        perspective = t ** 1.08

        cx = center + curve * ((1 - t) ** 2)
        half = max(1.0, gauge * perspective * 0.5)

        y = int(horizon + (h - horizon) * t)

        left.append((cx - half, y))
        right.append((cx + half, y))

    return left, right


def _rail_polygon(points, width_func, side=0):
    left_edge = []
    right_edge = []

    for x, y in points:
        width = width_func(y)

        left_edge.append((int(x - width / 2), y))
        right_edge.append((int(x + width / 2), y))

    return left_edge + list(reversed(right_edge))


def _draw_stone(draw, x, y, radius, color, rng):
    points = []

    for i in range(rng.randint(5, 8)):
        angle = math.tau * i / 7
        r = radius * rng.uniform(0.65, 1.25)

        points.append((
            int(x + math.cos(angle) * r),
            int(y + math.sin(angle) * r * 0.7),
        ))

    base = _mix(
        color,
        (rng.randint(35, 75), rng.randint(35, 75), rng.randint(35, 75)),
        rng.uniform(0.08, 0.3)
    )

    draw.polygon(
        points,
        fill=(*base, rng.randint(150, 235)),
        outline=(*_shade(base, 0.5), 170),
    )

    if rng.random() < 0.6:
        x0 = int(x - radius * 0.45)
        x1 = int(x + radius * 0.45)
        yy = int(y - radius * 0.2)

        draw.line(
            (x0, yy, x1, yy),
            fill=(*_mix(base, (255, 255, 255), 0.4), 110),
            width=1,
        )


def _draw_ballast(img, horizon, center, gauge, curve, color, rng):
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")

    # Щебень лежит под путями и по обе стороны от них.
    for _ in range(max(700, w * 2)):
        t = rng.uniform(0.08, 1.0)

        cx = center + curve * ((1 - t) ** 2)
        half = gauge * (t ** 1.08) * 0.5

        side = rng.choice([-1, 1])
        distance = rng.uniform(2, 1.7 * gauge * t)

        x = int(cx + side * (half + distance))
        y = int(horizon + (h - horizon) * t)

        if not (0 <= x < w and 0 <= y < h):
            continue

        radius = max(
            1,
            int(rng.uniform(1, 4) * (0.25 + t))
        )

        _draw_stone(
            draw,
            x,
            y,
            radius,
            color,
            rng,
        )

    img.alpha_composite(layer)


def _draw_sleeper(draw, cx, y, t, wood, rng):
    # Шпалы увеличиваются к камере.
    sw = max(7, int(t * 1.9 * 100))
    sh = max(2, int(3 + 25 * t))

    x0 = int(cx - sw / 2)
    x1 = int(cx + sw / 2)

    depth = max(2, int(8 * t))

    concrete = rng.random() < 0.22

    if concrete:
        base = _mix(wood, (145, 150, 155), 0.76)
    else:
        base = _mix(wood, (66, 42, 28), 0.42)

    top = _mix(base, (225, 215, 195), 0.24)
    side = _shade(base, 0.48)
    end = _shade(base, 0.35)

    # Тень под массивной шпалой.
    draw.polygon(
        [
            (x0 + 5, y),
            (x1 + 5, y),
            (x1 + depth, y + sh),
            (x0 + depth, y + sh),
        ],
        fill=(0, 0, 0, 155),
    )

    # Передняя торцевая грань.
    draw.polygon(
        [
            (x0, y),
            (x1, y),
            (x1 + depth, y + sh),
            (x0 + depth, y + sh),
        ],
        fill=(*side, 255),
        outline=(18, 17, 15, 255),
    )

    # Верхняя поверхность.
    draw.polygon(
        [
            (x0, y - sh // 2),
            (x1, y - sh // 2),
            (x1, y),
            (x0, y),
        ],
        fill=(*top, 255),
        outline=(*end, 230),
    )

    # Древесные волокна и трещины.
    if not concrete:
        for _ in range(max(3, int(10 * t))):
            tx = rng.randint(x0 + 2, max(x0 + 2, x1 - 2))
            ty = rng.randint(y - sh // 2, y)

            draw.line(
                (
                    tx,
                    ty,
                    tx + rng.randint(-12, 12),
                    ty + rng.randint(-2, 2),
                ),
                fill=(35, 22, 14, rng.randint(60, 160)),
                width=1,
            )

        if rng.random() < 0.2:
            rr = max(1, int(4 * t))

            draw.ellipse(
                (cx - rr, y - rr, cx + rr, y + rr),
                outline=(38, 24, 16, 200),
                width=1,
            )

    else:
        # Зернистость бетонной шпалы.
        for _ in range(max(3, int(14 * t))):
            tx = rng.randint(x0, max(x0, x1))
            ty = rng.randint(y - sh // 2, y)

            draw.ellipse(
                (tx, ty, tx + 1, ty + 1),
                fill=(45, 48, 52, 130),
            )

    # Светлая верхняя кромка.
    draw.line(
        (x0 + 3, y - sh // 2 + 1, x1 - 3, y - sh // 2 + 1),
        fill=(245, 230, 205, 150),
        width=max(1, int(t * 2)),
    )


def _draw_fastener(draw, x, y, t):
    plate_w = max(3, int(14 * t))
    plate_h = max(2, int(5 * t))

    # Металлическая подкладка.
    draw.polygon(
        [
            (x - plate_w, y - plate_h),
            (x + plate_w, y - plate_h),
            (x + plate_w + 2, y + plate_h),
            (x - plate_w + 2, y + plate_h),
        ],
        fill=(28, 33, 38, 255),
        outline=(8, 10, 12, 255),
    )

    # Блик на пластине.
    draw.line(
        (x - plate_w + 2, y - plate_h + 1,
         x + plate_w - 2, y - plate_h + 1),
        fill=(190, 200, 210, 220),
        width=max(1, int(t * 2)),
    )

    bolt_r = max(1, int(3 * t))

    # Болт.
    draw.ellipse(
        (x - bolt_r, y - bolt_r,
         x + bolt_r, y + bolt_r),
        fill=(185, 192, 198, 255),
        outline=(25, 28, 32, 255),
    )

    draw.arc(
        (x - bolt_r + 1, y - bolt_r + 1,
         x + bolt_r - 1, y + bolt_r - 1),
        190,
        310,
        fill=(255, 255, 255, 230),
        width=1,
    )


def _draw_rail(draw, points, tmax):
    def width_at(y, factor):
        t = max(0.0, min(1.0, (y - tmax[0]) / max(1, tmax[1] - tmax[0])))
        return max(1.0, factor * (0.22 + 0.78 * t))

    # Широкая подошва рельса.
    base = _rail_polygon(
        points,
        lambda y: width_at(y, 15),
    )

    draw.polygon(
        base,
        fill=(34, 39, 44, 255),
        outline=(8, 10, 12, 255),
    )

    # Боковая стенка профиля.
    web = _rail_polygon(
        points,
        lambda y: width_at(y, 8),
    )

    draw.polygon(
        web,
        fill=(95, 105, 115, 255),
        outline=(25, 29, 33, 255),
    )

    # Головка рельса.
    head = _rail_polygon(
        points,
        lambda y: width_at(y, 5),
    )

    draw.polygon(
        head,
        fill=(190, 198, 205, 255),
        outline=(55, 62, 70, 255),
    )

    # Светлая рабочая поверхность.
    draw.line(
        points,
        fill=(235, 240, 245, 255),
        width=3,
    )

    # Узкая тёмная боковая грань.
    side_points = [
        (x + max(2, int(4 * ((y - tmax[0]) / max(1, tmax[1] - tmax[0])))), y)
        for x, y in points
    ]

    draw.line(
        side_points,
        fill=(35, 42, 49, 230),
        width=2,
    )


def draw_rails_overlay(
    w,
    h,
    rng,
    colors,
    progress=0.5,
    is_anim=False,
):
    w = max(1, int(w))
    h = max(1, int(h))

    seed = rng.randint(1, 2**30)
    r = random.Random(seed)

    palette = _palette(colors)

    wood = palette[0]
    steel = palette[1]
    ballast_color = palette[2]

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0),
    )

    horizon = int(h * r.uniform(0.19, 0.30))
    center = int(w * r.uniform(0.45, 0.55))
    gauge = w * r.uniform(0.48, 0.65)
    curve = r.choice([-1, 0, 0, 0, 1]) * w * 0.18

    left, right = _path_points(
        w,
        h,
        horizon,
        center,
        gauge,
        curve,
    )

    # Щебёночная насыпь.
    _draw_ballast(
        img,
        horizon,
        center,
        gauge,
        curve,
        ballast_color,
        r,
    )

    draw = ImageDraw.Draw(img, "RGBA")

    # Движение камеры вдоль путей.
    p = max(0.0, min(1.0, float(progress)))
    motion = (p * 0.8) % 1.0 if is_anim else 0.0

    sleeper_count = 36

    for i in range(sleeper_count):
        base_t = (i / sleeper_count) ** 1.65
        t = base_t + motion / sleeper_count

        if t > 1:
            t -= 1

        t = max(0.015, min(1.0, t))

        cx = center + curve * ((1 - t) ** 2)
        y = int(horizon + (h - horizon) * t)

        _draw_sleeper(
            draw,
            cx,
            y,
            t,
            wood,
            r,
        )

        half = gauge * (t ** 1.08) * 0.5

        _draw_fastener(
            draw,
            int(cx - half),
            y,
            t,
        )

        _draw_fastener(
            draw,
            int(cx + half),
            y,
            t,
        )

    # Тёмные основания и металлические профили.
    y_range = (horizon, h)

    _draw_rail(draw, left, y_range)
    _draw_rail(draw, right, y_range)

    # Дополнительные металлические блики на головках.
    for points in (left, right):
        for i in range(0, len(points), 5):
            x, y = points[i]

            t = (y - horizon) / max(1, h - horizon)
            alpha = int(70 + 150 * t)

            draw.line(
                (x - 1, y, x + 1, y),
                fill=(255, 255, 255, alpha),
                width=max(1, int(1 + 2 * t)),
            )

    # Отдельные камни и пыль на насыпи.
    for _ in range(max(80, w // 5)):
        t = r.uniform(0.25, 1.0)

        cx = center + curve * ((1 - t) ** 2)
        half = gauge * (t ** 1.08) * 0.5

        side = r.choice([-1, 1])

        x = int(
            cx + side * (
                half + r.uniform(5, 38) * t
            )
        )

        y = int(horizon + (h - horizon) * t)

        if 0 <= x < w and 0 <= y < h:
            radius = max(1, int(r.uniform(1, 3) * t))

            draw.ellipse(
                (
                    x - radius,
                    y - radius,
                    x + radius,
                    y + radius,
                ),
                fill=(195, 190, 178, r.randint(45, 135)),
            )

    return img
