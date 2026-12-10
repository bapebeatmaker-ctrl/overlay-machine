
import math
import random
from PIL import Image, ImageDraw, ImageFilter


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
            (115, 82, 55),
            (145, 150, 158),
            (75, 82, 90)
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _stone_texture(draw, x, y, radius, color, rng):
    shade = rng.randint(-25, 25)
    stone = tuple(
        max(0, min(255, c + shade))
        for c in color
    )

    points = []

    for i in range(7):
        a = math.tau * i / 7
        r = radius * rng.uniform(0.65, 1.3)

        points.append((
            int(x + math.cos(a) * r),
            int(y + math.sin(a) * r * 0.65)
        ))

    draw.polygon(
        points,
        fill=(*stone, rng.randint(130, 225)),
        outline=(*_shade(stone, 0.55), 170)
    )

    if rng.random() < 0.55:
        draw.line(
            (x-radius//2, y-radius//3,
             x+radius//2, y-radius//3),
            fill=(225, 220, 205, 100),
            width=1
        )


def draw_rails_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    w = max(1, int(w))
    h = max(1, int(h))

    seed = rng.randint(1, 2**30)
    r = random.Random(seed)

    palette = _palette(colors)
    wood = palette[0]
    steel = palette[1]
    ballast_color = palette[2]

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    horizon_y = int(h * r.uniform(0.20, 0.32))
    vanishing_x = int(w * r.uniform(0.44, 0.56))
    gauge = w * r.uniform(0.48, 0.65)

    curve = r.choice([-1, 0, 0, 0, 1])
    curve_amount = curve * w * 0.20

    def center_at(t):
        return vanishing_x + curve_amount * ((1.0 - t) ** 2)

    def rail_positions(t):
        cx = center_at(t)
        half = max(2, gauge * (t ** 0.92) * 0.5)
        return cx - half, cx + half

    p = max(0.0, min(1.0, float(progress)))
    motion = (p * 0.72) % 1.0 if is_anim else 0.0

    # -------------------------------------------------
    # ЩЕБЕНЬ И БАЛЛАСТ
    # -------------------------------------------------
    ballast = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(ballast, "RGBA")

    for _ in range(max(500, w)):
        t = r.uniform(0.10, 1.0)
        cx = center_at(t)
        left, right = rail_positions(t)

        spread = max(8, gauge * t * 1.0)
        side = r.choice([-1, 1])

        x = int(
            cx + side * (
                gauge * t * 0.5 + r.uniform(3, spread)
            )
        )
        y = int(horizon_y + (h - horizon_y) * t)

        if not (0 <= x < w and 0 <= y < h):
            continue

        size = max(1, int(r.uniform(1, 5) * (0.25 + t)))
        _stone_texture(
            bd, x, y, size, ballast_color, r
        )

    img.alpha_composite(ballast)
    draw = ImageDraw.Draw(img, "RGBA")

    # -------------------------------------------------
    # ШПАЛЫ
    # -------------------------------------------------
    sleeper_count = 34

    for i in range(sleeper_count):
        base_t = (i / sleeper_count) ** 1.65
        t = base_t + motion / sleeper_count

        if t > 1.0:
            t -= 1.0

        t = max(0.015, min(1.0, t))

        y = int(horizon_y + (h - horizon_y) * t)
        cx = center_at(t)
        left, right = rail_positions(t)

        sw = max(5, int(gauge * t * 1.65))
        sh = max(2, int(4 + 22 * t))

        x0 = int(cx - sw / 2)
        x1 = int(cx + sw / 2)

        # Тень и нижняя грань.
        draw.polygon(
            [
                (x0 + 5, y + sh // 2),
                (x1 + 8, y + sh // 2),
                (x1 + 15, y + sh),
                (x0 + 10, y + sh)
            ],
            fill=(5, 5, 5, 170)
        )

        concrete = r.random() < 0.24

        if concrete:
            base = _mix(wood, (125, 130, 135), 0.75)
        else:
            base = _mix(wood, (62, 39, 25), 0.38)

        side_color = _shade(base, 0.48)
        top_color = _mix(base, (235, 220, 190), 0.25)

        # Боковая грань балки.
        draw.polygon(
            [
                (x0, y - sh // 2),
                (x1, y - sh // 2),
                (x1 + 6, y + sh // 2),
                (x0 + 6, y + sh // 2)
            ],
            fill=(*side_color, 255),
            outline=(20, 18, 16, 255)
        )

        # Верхняя поверхность.
        draw.polygon(
            [
                (x0, y - sh // 2),
                (x1, y - sh // 2),
                (x1 + 2, y),
                (x0 + 2, y)
            ],
            fill=(*top_color, 255)
        )

        draw.line(
            (x0 + 2, y - sh // 2 + 1,
             x1 - 2, y - sh // 2 + 1),
            fill=(235, 220, 190, 210),
            width=max(1, int(2 * t))
        )

        # Деревянные волокна, трещины и сучки.
        if not concrete and t > 0.12:
            for _ in range(5):
                tx = r.randint(x0 + 3, max(x0 + 3, x1 - 3))
                ty = y + r.randint(-sh//3, sh//3)

                draw.line(
                    (
                        tx, ty,
                        tx + r.randint(-8, 8),
                        ty + r.randint(-2, 2)
                    ),
                    fill=(35, 20, 12, r.randint(70, 165)),
                    width=1
                )

            if r.random() < 0.22:
                rr = max(1, int(3*t))
                draw.ellipse(
                    (cx-rr, y-rr, cx+rr, y+rr),
                    outline=(35, 20, 12, 180),
                    width=1
                )

        else:
            # Зернистость бетона.
            for _ in range(max(2, int(12*t))):
                tx = r.randint(x0, max(x0, x1))
                ty = r.randint(y-sh//2, y+sh//2)

                draw.ellipse(
                    (tx, ty, tx+1, ty+1),
                    fill=(35, 38, 40, 100)
                )

        # -------------------------------------------------
        # ПОДКЛАДКИ И КРЕПЛЕНИЯ
        # -------------------------------------------------
        plate_w = max(3, int(13*t))
        plate_h = max(2, int(5*t))

        for rx in (left, right):
            rx = int(rx)

            draw.polygon(
                [
                    (rx-plate_w, y-plate_h),
                    (rx+plate_w, y-plate_h),
                    (rx+plate_w+2, y+plate_h),
                    (rx-plate_w+2, y+plate_h)
                ],
                fill=(22, 26, 30, 255),
                outline=(8, 10, 12, 255)
            )

            draw.line(
                (rx-plate_w+2, y-plate_h+1,
                 rx+plate_w-2, y-plate_h+1),
                fill=(190, 195, 200, 220),
                width=max(1, int(2*t))
            )

            bolt_r = max(1, int(2.7*t))

            draw.ellipse(
                (rx-bolt_r, y-bolt_r,
                 rx+bolt_r, y+bolt_r),
                fill=(185, 190, 195, 255),
                outline=(25, 28, 31, 255)
            )

            draw.arc(
                (rx-bolt_r+1, y-bolt_r+1,
                 rx+bolt_r-1, y+bolt_r-1),
                190, 310,
                fill=(255, 255, 255, 220),
                width=1
            )

    # -------------------------------------------------
    # РЕЛЬСЫ: ПОДОШВА, СТЕНКА, ГОЛОВКА
    # -------------------------------------------------
    steps = 100
    left_points = []
    right_points = []

    for i in range(steps + 1):
        t = (i / steps) ** 1.4
        y = int(horizon_y + (h - horizon_y) * t)
        left, right = rail_positions(t)

        left_points.append((int(left), y))
        right_points.append((int(right), y))

    dark_steel = _mix(steel, (15, 18, 22), 0.78)
    mid_steel = _mix(steel, (90, 100, 110), 0.42)
    bright_steel = _mix(steel, (245, 248, 255), 0.72)

    for points in (left_points, right_points):
        # Тёмная широкая подошва.
        draw.line(
            points,
            fill=(*dark_steel, 255),
            width=max(6, int(w * 0.024))
        )

        # Основная стенка рельса.
        draw.line(
            points,
            fill=(*mid_steel, 255),
            width=max(4, int(w * 0.014))
        )

        # Светлая верхняя головка.
        draw.line(
            points,
            fill=(*bright_steel, 255),
            width=max(2, int(w * 0.007))
        )

        # Узкий зеркальный блик.
        highlight_points = [
            (x - max(1, int(w * 0.002)), y)
            for x, y in points
        ]

        draw.line(
            highlight_points,
            fill=(255, 255, 255, 220),
            width=max(1, int(w * 0.002))
        )

        # Тёмная боковая грань.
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
    # ДОПОЛНИТЕЛЬНЫЙ ЩЕБЕНЬ, ПЫЛЬ И МЕТАЛЛИЧЕСКИЕ БЛИКИ
    # -------------------------------------------------
    for _ in range(max(60, w // 8)):
        t = r.uniform(0.25, 1.0)
        y = int(horizon_y + (h - horizon_y) * t)
        cx = center_at(t)

        side = r.choice([-1, 1])
        x = int(
            cx + side * (
                gauge * t * 0.5 + r.uniform(5, 35) * t
            )
        )

        if 0 <= x < w and 0 <= y < h:
            radius = max(1, int(r.uniform(1, 3) * t))
            draw.ellipse(
                (x-radius, y-radius, x+radius, y+radius),
                fill=(190, 185, 170, r.randint(60, 170))
            )

    return img
