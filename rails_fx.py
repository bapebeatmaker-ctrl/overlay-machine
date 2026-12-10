
import math
import random
from PIL import Image, ImageDraw, ImageFilter


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1 - t) + b[i] * t)
        for i in range(3)
    )


def _get_palette(colors):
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
            (115, 82, 55),
            (145, 150, 158),
            (75, 82, 90)
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def draw_rails_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    w = max(1, int(w))
    h = max(1, int(h))

    # Фиксируем геометрию сцены на время одного прохода.
    seed = rng.randint(1, 2**30)
    r = random.Random(seed)

    palette = _get_palette(colors)
    wood = palette[0]
    steel = palette[1]
    ballast_color = palette[2]

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    horizon_y = int(h * r.uniform(0.20, 0.34))
    vanishing_x = int(w * r.uniform(0.43, 0.57))

    # Ширина колеи внизу кадра.
    gauge = w * r.uniform(0.48, 0.66)

    # Варианты направления пути.
    curve = r.choice([-1, 0, 0, 0, 1])
    curve_amount = curve * w * 0.22

    def center_at(t):
        return (
            vanishing_x
            + curve_amount * ((1.0 - t) ** 2)
        )

    def rail_positions(t):
        cx = center_at(t)
        half = max(2, gauge * (t ** 0.92) * 0.5)
        return cx - half, cx + half

    # Параметр движения: геометрия остаётся неизменной,
    # меняется только положение шпал.
    p = max(0.0, min(1.0, float(progress)))
    motion = (p * 0.72) % 1.0 if is_anim else 0.0

    # -------------------------------------------------
    # 1. Балласт — камни и щебень вдоль полотна.
    # -------------------------------------------------
    ballast = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(ballast, "RGBA")

    for _ in range(max(300, w // 2)):
        t = r.uniform(0.12, 1.0)
        cx = center_at(t)
        left, right = rail_positions(t)

        spread = max(8, gauge * t * 0.95)
        side = r.choice([-1, 1])
        x = int(cx + side * (gauge * t * 0.5 + r.uniform(3, spread)))
        y = int(horizon_y + (h - horizon_y) * t)

        size = max(1, int(r.uniform(1, 5) * (0.25 + t)))
        shade = r.randint(-25, 25)
        stone = tuple(
            max(0, min(255, c + shade))
            for c in ballast_color
        )

        bd.ellipse(
            (x - size, y - size // 2,
             x + size, y + size // 2 + 1),
            fill=(*stone, r.randint(100, 220))
        )

    img.alpha_composite(ballast)
    draw = ImageDraw.Draw(img, "RGBA")

    # -------------------------------------------------
    # 2. Шпалы — массивные деревянные или бетонные балки.
    # -------------------------------------------------
    sleeper_count = 30

    for i in range(sleeper_count):
        base_t = (i / sleeper_count) ** 1.65
        t = base_t + motion / sleeper_count

        if t > 1.0:
            t -= 1.0

        t = max(0.015, min(1.0, t))

        y = int(horizon_y + (h - horizon_y) * t)
        cx = center_at(t)
        left, right = rail_positions(t)

        sleeper_width = max(5, int(gauge * t * 1.65))
        sleeper_height = max(2, int(4 + 22 * t))

        x0 = int(cx - sleeper_width / 2)
        x1 = int(cx + sleeper_width / 2)

        # Тень под шпалой.
        draw.polygon(
            [
                (x0 + 5, y + sleeper_height // 2),
                (x1 + 8, y + sleeper_height // 2),
                (x1 + 14, y + sleeper_height),
                (x0 + 10, y + sleeper_height)
            ],
            fill=(8, 8, 8, 155)
        )

        # Основной объём.
        concrete = r.random() < 0.28
        if concrete:
            base = _mix(wood, (115, 120, 124), 0.72)
        else:
            base = _mix(wood, (65, 43, 29), 0.35)

        draw.polygon(
            [
                (x0, y - sleeper_height // 2),
                (x1, y - sleeper_height // 2),
                (x1 + 5, y + sleeper_height // 2),
                (x0 + 5, y + sleeper_height // 2)
            ],
            fill=(*base, 255),
            outline=(28, 24, 21, 255)
        )

        # Верхняя освещённая грань.
        highlight = _mix(base, (230, 215, 185), 0.30)
        draw.line(
            (x0 + 2, y - sleeper_height // 2 + 1,
             x1 - 2, y - sleeper_height // 2 + 1),
            fill=(*highlight, 235),
            width=max(1, int(2 * t))
        )

        # Текстура древесины.
        if not concrete and t > 0.12:
            for _ in range(3):
                tx = r.randint(x0 + 3, max(x0 + 3, x1 - 3))
                draw.line(
                    (tx, y - sleeper_height // 2 + 2,
                     tx + r.randint(-5, 5),
                     y + sleeper_height // 2 - 1),
                    fill=(35, 22, 14, 150),
                    width=1
                )

        # -------------------------------------------------
        # 3. Металлические подкладки и крепления.
        # -------------------------------------------------
        plate_w = max(3, int(12 * t))
        plate_h = max(2, int(5 * t))

        for rx in (left, right):
            rx = int(rx)

            draw.rectangle(
                (rx - plate_w, y - plate_h,
                 rx + plate_w, y + plate_h),
                fill=(35, 39, 43, 255),
                outline=(15, 17, 20, 255),
                width=1
            )

            draw.line(
                (rx - plate_w + 2, y - plate_h + 1,
                 rx + plate_w - 2, y - plate_h + 1),
                fill=(165, 172, 180, 230),
                width=max(1, int(2 * t))
            )

            bolt_r = max(1, int(2.5 * t))
            draw.ellipse(
                (rx - bolt_r, y - bolt_r,
                 rx + bolt_r, y + bolt_r),
                fill=(195, 199, 202, 255),
                outline=(30, 32, 35, 255)
            )

    # -------------------------------------------------
    # 4. Рельсы — двутавровый профиль.
    # -------------------------------------------------
    steps = 80

    left_points = []
    right_points = []

    for i in range(steps + 1):
        t = (i / steps) ** 1.4
        y = int(horizon_y + (h - horizon_y) * t)
        left, right = rail_positions(t)

        left_points.append((int(left), y))
        right_points.append((int(right), y))

    dark_steel = _mix(steel, (20, 24, 29), 0.75)
    bright_steel = _mix(steel, (245, 248, 255), 0.70)
    mid_steel = _mix(steel, (105, 115, 126), 0.35)

    for points in (left_points, right_points):
        # Тёмная массивная подошва.
        draw.line(
            points,
            fill=(*dark_steel, 255),
            width=max(5, int(w * 0.022))
        )

        # Тело рельса.
        draw.line(
            points,
            fill=(*mid_steel, 255),
            width=max(3, int(w * 0.012))
        )

        # Верхняя головка — светлая сталь.
        draw.line(
            points,
            fill=(*bright_steel, 255),
            width=max(2, int(w * 0.006))
        )

        # Тонкая зеркальная грань.
        highlight_points = [
            (x - max(1, int(w * 0.002)), y)
            for x, y in points
        ]
        draw.line(
            highlight_points,
            fill=(255, 255, 255, 190),
            width=max(1, int(w * 0.002))
        )

    # -------------------------------------------------
    # 5. Боковые грани рельсов.
    # -------------------------------------------------
    for points in (left_points, right_points):
        side_points = [
            (x + max(2, int(w * 0.008)), y)
            for x, y in points
        ]
        draw.line(
            side_points,
            fill=(*dark_steel, 230),
            width=max(2, int(w * 0.009))
        )

    # -------------------------------------------------
    # 6. Дополнительные детали: щебень и металлические блики.
    # -------------------------------------------------
    for _ in range(max(40, w // 10)):
        t = r.uniform(0.25, 1.0)
        y = int(horizon_y + (h - horizon_y) * t)
        cx = center_at(t)
        left, right = rail_positions(t)

        side = r.choice([-1, 1])
        x = int(
            cx + side * (
                gauge * t * 0.5 + r.uniform(5, 30) * t
            )
        )

        if 0 <= x < w:
            radius = max(1, int(r.uniform(1, 3) * t))
            draw.ellipse(
                (x - radius, y - radius,
                 x + radius, y + radius),
                fill=(180, 175, 160, r.randint(70, 180))
            )

    return img
