
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def fast_erode(img, amount=0.12):
    """Slightly break the alpha edge without damaging RGB."""
    arr = np.array(img.convert("RGBA"), dtype=np.uint8)
    rng = np.random.default_rng(42)
    mask = rng.random(arr.shape[:2]) < amount
    arr[:, :, 3][mask] = (
        arr[:, :, 3][mask] * 0.25
    ).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _rgb(color):
    return tuple(
        max(0, min(255, int(v)))
        for v in color[:3]
    )


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color
    )


def _frame_rng(rng, progress, rate=8, salt=7919):
    seed = rng.randint(1, 999999)
    frame = int(max(0.0, progress) * rate)
    return random.Random(seed + frame * salt)


def _paper_grain(w, h, color, rng, strength=5):
    arr = np.empty((h, w, 4), dtype=np.uint8)
    noise = np.random.default_rng(rng.randint(1, 999999))
    grain = noise.normal(0, strength, (h, w, 1))
    base = np.array(color, dtype=np.float32)
    arr[:, :, :3] = np.clip(
        base[None, None, :] + grain,
        0, 255
    ).astype(np.uint8)
    arr[:, :, 3] = 255
    return Image.fromarray(arr, "RGBA")


# ---------------------------------------------------------
# 2. МЯТАЯ БУМАГА
# ---------------------------------------------------------

def draw_crumpled_paper(
    w,
    h,
    rng,
    color_rgb=(242, 242, 240),
    progress=0.0,
):
    """
    Крупные многоугольные складки.
    Полноразмерная бумажная поверхность для stop-motion.
    """

    color = _rgb(color_rgb)
    r = _frame_rng(rng, progress, 8, 7919)

    # Сетка крупных вершин.
    cols = max(5, min(13, w // 100))
    rows = max(7, min(19, h // 100))

    points = []

    for y in range(rows + 1):
        row = []
        for x in range(cols + 1):
            px = int(x * w / cols + r.uniform(-w / cols * 0.25, w / cols * 0.25))
            py = int(y * h / rows + r.uniform(-h / rows * 0.25, h / rows * 0.25))
            row.append((px, py))
        points.append(row)

    img = Image.new("RGBA", (w, h), (*color, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # Треугольные грани с разным освещением.
    for y in range(rows):
        for x in range(cols):
            p1 = points[y][x]
            p2 = points[y][x + 1]
            p3 = points[y + 1][x]
            p4 = points[y + 1][x + 1]

            if r.random() < 0.5:
                triangles = [
                    (p1, p2, p4),
                    (p1, p4, p3),
                ]
            else:
                triangles = [
                    (p1, p2, p3),
                    (p2, p4, p3),
                ]

            for tri in triangles:
                shade = r.uniform(0.78, 1.18)
                face = _shade(color, shade)
                draw.polygon(
                    tri,
                    fill=(*face, 255)
                )

                # Тонкая светлая грань.
                if r.random() < 0.48:
                    draw.line(
                        [tri[0], tri[1], tri[2], tri[0]],
                        fill=(*_shade(color, 1.28), 100),
                        width=max(1, min(w, h) // 700)
                    )

    # Складки с объёмной тенью.
    crease = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crease, "RGBA")

    for _ in range(r.randint(24, 42)):
        x1 = r.randint(-w // 8, w)
        y1 = r.randint(-h // 8, h)
        x2 = x1 + r.randint(-w // 3, w // 3)
        y2 = y1 + r.randint(-h // 4, h // 4)

        bend = r.randint(-35, 35)
        mid = (
            (x1 + x2) // 2 + bend,
            (y1 + y2) // 2 - bend
        )

        cd.line(
            [(x1, y1), mid, (x2, y2)],
            fill=(25, 22, 18, 55),
            width=max(2, min(w, h) // 260)
        )
        cd.line(
            [
                (x1 - 2, y1 - 2),
                (mid[0] - 2, mid[1] - 2),
                (x2 - 2, y2 - 2)
            ],
            fill=(255, 255, 255, 75),
            width=max(1, min(w, h) // 500)
        )

    crease = crease.filter(
        ImageFilter.GaussianBlur(max(1, min(w, h) // 900))
    )
    img.alpha_composite(crease)

    # Едва заметная бумажная фактура.
    grain = np.array(img, dtype=np.float32)
    noise = np.random.default_rng(r.randint(1, 999999))
    grain[:, :, :3] += noise.normal(
        0, 2.5, (h, w, 1)
    )
    grain[:, :, :3] = np.clip(
        grain[:, :, :3], 0, 255
    )

    return Image.fromarray(grain.astype(np.uint8), "RGBA")


# ---------------------------------------------------------
# 2. КАРТОН — ГОФРА И РВАНЫЕ СЛОИ
# ---------------------------------------------------------

def _draw_flute(draw, box, color, vertical, rng, scale):
    x1, y1, x2, y2 = box
    span = (x2 - x1) if vertical else (y2 - y1)

    step = max(9, int(scale * rng.uniform(18, 34)))
    amplitude = step * rng.uniform(0.28, 0.43)
    length = (y2 - y1) if vertical else (x2 - x1)

    dark = _shade(color, 0.38)
    light = _shade(color, 1.30)
    mid = _shade(color, 0.78)

    # Тёмные каналы гофры.
    for pos in range(0, span + step, step):
        if vertical:
            x = x1 + pos
            draw.rectangle(
                (x, y1, x + step // 2, y2),
                fill=(*dark, 255)
            )
        else:
            y = y1 + pos
            draw.rectangle(
                (x1, y, x2, y + step // 2),
                fill=(*dark, 255)
            )

    # Объёмные волны с бликом и теневой стороной.
    for pos in range(0, span + step, step):
        pts = []

        for t in range(0, length + 9, 8):
            wave = math.sin(
                t * 0.018 + pos * 0.12
            ) * amplitude

            if vertical:
                pts.append((
                    int(x1 + pos + step * 0.5 + wave),
                    y1 + t
                ))
            else:
                pts.append((
                    x1 + t,
                    int(y1 + pos + step * 0.5 + wave)
                ))

        draw.line(
            pts,
            fill=(*mid, 255),
            width=max(2, step // 3)
        )

        shifted = [
            (x + max(1, step // 8), y + max(1, step // 8))
            for x, y in pts
        ]

        draw.line(
            shifted,
            fill=(*light, 230),
            width=max(1, step // 9)
        )


def _torn_mask(w, h, rng):
    """Маска отдельного фрагмента картона, не рамка."""
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)

    mode = rng.randint(0, 5)

    if mode == 0:
        y = rng.randint(int(h * 0.12), int(h * 0.75))
        thickness = rng.randint(
            max(40, h // 9),
            max(65, h // 4)
        )

        top = []
        bottom = []

        for x in range(-20, w + 30, 18):
            top.append((x, y + rng.randint(-13, 13)))
            bottom.append((
                x,
                y + thickness + rng.randint(-13, 13)
            ))

        draw.polygon(top + list(reversed(bottom)), fill=255)

    elif mode == 1:
        side = rng.choice(["left", "right"])
        width = int(w * rng.uniform(0.18, 0.38))
        x = 0 if side == "left" else w - width

        edge = []
        for y in range(-20, h + 30, 22):
            edge.append((
                x + rng.randint(-13, 13),
                y
            ))

        if side == "left":
            polygon = [(0, 0), (width, 0)] + edge + [(0, h)]
        else:
            polygon = [(w, 0), (w - width, 0)] + edge + [(w, h)]

        draw.polygon(polygon, fill=255)

    elif mode == 2:
        x = rng.randint(0, int(w * 0.65))
        y = rng.randint(0, int(h * 0.65))
        bw = int(w * rng.uniform(0.2, 0.45))
        bh = int(h * rng.uniform(0.12, 0.3))

        pts = [
            (x, y),
            (x + bw * 0.8, y - 5),
            (x + bw, y + bh * 0.45),
            (x + bw * 0.72, y + bh),
            (x - 5, y + bh * 0.78),
        ]
        draw.polygon(pts, fill=255)

    elif mode == 3:
        # Диагональный рваный отрез.
        y1 = rng.randint(0, h)
        y2 = rng.randint(0, h)
        thickness = rng.randint(max(35, h // 10), max(55, h // 4))

        draw.polygon(
            [
                (-20, y1),
                (w + 20, y2),
                (w + 20, y2 + thickness),
                (-20, y1 + thickness)
            ],
            fill=255
        )

    elif mode == 4:
        x = rng.choice([0, w])
        y = rng.randint(0, h)
        radius = rng.randint(
            max(35, min(w, h) // 10),
            max(55, min(w, h) // 4)
        )

        points = []
        for i in range(12):
            angle = math.tau * i / 12
            rr = radius * rng.uniform(0.7, 1.3)
            points.append((
                int(x + math.cos(angle) * rr),
                int(y + math.sin(angle) * rr)
            ))

        draw.polygon(points, fill=255)

    else:
        # Небольшой угловой фрагмент.
        side = rng.choice(["tl", "tr", "bl", "br"])
        bw = int(w * rng.uniform(0.25, 0.48))
        bh = int(h * rng.uniform(0.16, 0.32))

        corners = {
            "tl": [(0, 0), (bw, 0), (bw * 0.7, bh * 0.7), (0, bh)],
            "tr": [(w, 0), (w-bw, 0), (w-bw*0.7, bh*0.7), (w, bh)],
            "bl": [(0, h), (bw, h), (bw*0.7, h-bh*0.7), (0, h-bh)],
            "br": [(w, h), (w-bw, h), (w-bw*0.7, h-bh*0.7), (w, h-bh)],
        }

        draw.polygon(corners[side], fill=255)

    return mask


def draw_corrugated_cardboard(
    w,
    h,
    rng,
    base_rgb,
    progress=0.5,
    is_anim=False,
):
    """
    12 вариаций картона.
    Прозрачный фон, отдельные рваные фрагменты,
    видимая многослойная гофра.
    """

    r = _frame_rng(rng, progress, 9, 5381) if is_anim else random.Random(rng.randint(1, 999999))
    color = _rgb(base_rgb)

    # Слишком тёмные/светлые цвета сохраняют читаемость рельефа.
    if sum(color) < 100:
        color = _shade(color, 1.8)
    elif sum(color) > 690:
        color = _shade(color, 0.72)

    scale = max(0.6, min(w, h) / 900)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # Один основной кусок и один-два вторичных.
    count = r.randint(1, 3)

    for layer_index in range(count):
        mask = _torn_mask(w, h, r)

        # Форма должна занимать часть кадра, а не превращаться в рамку.
        if layer_index == 0:
            piece_color = color
        else:
            piece_color = _shade(
                color,
                r.uniform(0.68, 1.18)
            )

        piece = _paper_grain(
            w, h, piece_color, r, 7
        )

        # Подложка и тень от рваного края.
        shadow_mask = mask.filter(
            ImageFilter.GaussianBlur(max(2, int(5 * scale)))
        )
        shadow = Image.new(
            "RGBA", (w, h), (0, 0, 0, 0)
        )
        shadow.putalpha(
            shadow_mask.point(lambda p: int(p * 0.42))
        )
        shadow = ImageChops_offset(shadow, int(5 * scale), int(7 * scale))
        canvas.alpha_composite(shadow)

        # Рисуем рельеф гофры в отдельном слое.
        flute = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(flute, "RGBA")

        vertical = r.choice([True, False])
        _draw_flute(
            fd,
            (0, 0, w - 1, h - 1),
            piece_color,
            vertical,
            r,
            scale
        )

        # Горизонтальная перемычка между рядами гофры.
        if r.random() < 0.75:
            y = r.randint(int(h * 0.25), int(h * 0.75))
            fd.rectangle(
                (0, y, w, y + max(3, int(5 * scale))),
                fill=(*_shade(piece_color, 0.58), 220)
            )

        flute.putalpha(mask)
        piece.putalpha(mask)

        canvas.alpha_composite(piece)
        canvas.alpha_composite(flute)

        # Светлые волокна по рваным кромкам.
        edge = mask.filter(
            ImageFilter.FIND_EDGES
        )
        edge = edge.point(lambda p: 255 if p > 25 else 0)

        fibers = Image.new(
            "RGBA", (w, h), (*_shade(piece_color, 1.45), 0)
        )
        fibers.putalpha(
            edge.point(lambda p: int(p * 0.48))
        )
        canvas.alpha_composite(fibers)

    return canvas


def ImageChops_offset(img, dx, dy):
    """Shift RGBA layer without external dependencies."""
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(img, (dx, dy))
    return out


# ---------------------------------------------------------
# 4. ПЛЁНКА И КАДРЫ
# ---------------------------------------------------------

def draw_film_frames(w, h, rng, base_rgb, progress=0.0):
    """
    Плёночные перфорации и отдельные кинематографические
    фрагменты. Это один из двух слотов, где допустима рамка.
    """

    r = _frame_rng(rng, progress, 12, 313)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    dark = (12, 13, 16, 238)
    light = (238, 235, 224, 240)

    mode = r.randint(0, 5)
    shift = int(progress * max(w, h) * 1.5)

    if mode in (0, 1, 2):
        bw = max(32, int(w * 0.105))
        step = max(48, int(h / 14))
        offset = shift % step

        draw.rectangle((0, 0, bw, h), fill=dark)

        if mode != 2:
            draw.rectangle((w - bw, 0, w, h), fill=dark)

        for y in range(-step + offset, h + step, step):
            top = y + int(step * 0.2)
            bottom = y + int(step * 0.78)

            draw.rounded_rectangle(
                (
                    int(bw * 0.28), top,
                    int(bw * 0.72), bottom
                ),
                radius=max(3, bw // 12),
                fill=light
            )

            if mode != 2:
                draw.rounded_rectangle(
                    (
                        w - int(bw * 0.72), top,
                        w - int(bw * 0.28), bottom
                    ),
                    radius=max(3, bw // 12),
                    fill=light
                )

    elif mode == 3:
        bh = max(34, int(h * 0.09))
        step = max(55, int(w / 10))
        offset = shift % step

        draw.rectangle((0, 0, w, bh), fill=dark)
        draw.rectangle((0, h - bh, w, h), fill=dark)

        for x in range(-step + offset, w + step, step):
            draw.rounded_rectangle(
                (
                    x + 5, int(bh * 0.22),
                    x + int(step * 0.58),
                    int(bh * 0.75)
                ),
                radius=5,
                fill=light
            )
            draw.rounded_rectangle(
                (
                    x + 5, h - int(bh * 0.75),
                    x + int(step * 0.58),
                    h - int(bh * 0.22)
                ),
                radius=5,
                fill=light
            )

    elif mode == 4:
        # Отдельная рамка старой киноплёнки.
        bw = int(w * 0.075)
        bh = int(h * 0.06)

        draw.rectangle((0, 0, w, h), fill=dark)
        draw.rectangle(
            (bw, bh, w - bw, h - bh),
            fill=(0, 0, 0, 0)
        )

        for x in range(bw, w - bw, max(35, w // 15)):
            draw.rounded_rectangle(
                (x, 5, x + max(12, w // 30), bh - 5),
                radius=4,
                fill=light
            )
            draw.rounded_rectangle(
                (
                    x, h - bh + 5,
                    x + max(12, w // 30), h - 5
                ),
                radius=4,
                fill=light
            )

    else:
        # Узкая вертикальная киноплёнка сбоку.
        bw = int(w * 0.19)
        x0 = r.choice([0, w - bw])
        draw.rectangle((x0, 0, x0 + bw, h), fill=dark)

        step = max(65, h // 9)
        for y in range(-step + shift % step, h + step, step):
            draw.rounded_rectangle(
                (
                    x0 + int(bw * 0.18),
                    y + 5,
                    x0 + int(bw * 0.82),
                    y + int(step * 0.55)
                ),
                radius=6,
                fill=light
            )

    return img


# ---------------------------------------------------------
# 5. ПЫЛЬ И ЦАРАПИНЫ
# ---------------------------------------------------------

def draw_dust_and_scratches(
    w,
    h,
    rng,
    base_rgb,
    progress=0.0,
):
    """
    Каждый кадр меняет пыль и царапины.
    24 шага в секунду, разные направления,
    длинные вспышки, волоски и дефекты эмульсии.
    """

    frame_seed = rng.randint(1, 999999) + int(progress * 24) * 1009
    r = random.Random(frame_seed)

    color = _rgb(base_rgb)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    scale = max(0.55, min(w, h) / 900)

    # Мелкая пыль и точки эмульсии.
    for _ in range(r.randint(180, 420)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)
        radius = r.choices(
            [1, 2, 3, 4],
            weights=[48, 30, 16, 6]
        )[0]

        alpha = r.randint(35, 190)

        draw.ellipse(
            (
                x - radius, y - radius,
                x + radius, y + radius
            ),
            fill=(*color, alpha)
        )

    # Длинные царапины: горизонтальные, вертикальные,
    # диагональные и случайно изогнутые.
    directions = [
        "horizontal",
        "vertical",
        "diagonal",
        "curved",
    ]

    for _ in range(r.randint(8, 18)):
        direction = r.choice(directions)

        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)
        length = r.randint(
            max(20, int(min(w, h) * 0.05)),
            max(40, int(min(w, h) * 0.48))
        )

        if direction == "horizontal":
            end = (min(w - 1, x + length), y + r.randint(-3, 3))
            points = [(x, y), end]

        elif direction == "vertical":
            end = (x + r.randint(-3, 3), min(h - 1, y + length))
            points = [(x, y), end]

        elif direction == "diagonal":
            angle = r.uniform(-math.pi, math.pi)
            end = (
                int(x + math.cos(angle) * length),
                int(y + math.sin(angle) * length)
            )
            points = [(x, y), end]

        else:
            points = [(x, y)]
            angle = r.uniform(0, math.tau)
            px, py = x, y

            for _ in range(r.randint(5, 12)):
                angle += r.uniform(-0.45, 0.45)
                px += math.cos(angle) * r.randint(5, 18)
                py += math.sin(angle) * r.randint(5, 18)
                points.append((int(px), int(py)))

        alpha = r.randint(90, 235)
        width = r.choice([1, 1, 2, 3])

        draw.line(
            points,
            fill=(*color, alpha),
            width=width
        )

    # Тонкие волоски и волокна.
    for _ in range(r.randint(12, 28)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)

        length = r.randint(
            max(8, int(10 * scale)),
            max(20, int(100 * scale))
        )

        angle = r.uniform(0, math.tau)
        points = []

        for i in range(7):
            t = i / 6
            bend = math.sin(t * math.pi) * r.uniform(-3, 3)
            px = x + math.cos(angle) * length * t
            py = y + math.sin(angle) * length * t + bend
            points.append((int(px), int(py)))

        draw.line(
            points,
            fill=(*color, r.randint(60, 170)),
            width=1
        )

    # Пятна старой эмульсии.
    for _ in range(r.randint(5, 14)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)
        rx = r.randint(2, max(3, int(12 * scale)))
        ry = r.randint(2, max(3, int(18 * scale)))

        draw.ellipse(
            (x-rx, y-ry, x+rx, y+ry),
            fill=(*color, r.randint(20, 85))
        )

    # Редкие длинные вспыхивающие царапины.
    if r.random() < 0.35:
        for _ in range(r.randint(1, 3)):
            if r.random() < 0.5:
                x = r.randint(0, w - 1)
                draw.line(
                    (x, 0, x + r.randint(-5, 5), h),
                    fill=(*color, r.randint(130, 235)),
                    width=r.choice([1, 2])
                )
            else:
                y = r.randint(0, h - 1)
                draw.line(
                    (0, y, w, y + r.randint(-4, 4)),
                    fill=(*color, r.randint(100, 220)),
                    width=1
                )

    return img
