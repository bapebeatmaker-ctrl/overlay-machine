
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# =========================================================
# ОБЩИЕ ИНСТРУМЕНТЫ
# =========================================================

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
    frame = int(max(0.0, progress) * rate)
    seed = rng.randint(1, 999999)
    return random.Random(seed + frame * salt)


def _noise_array(w, h, rng, strength=5):
    generator = np.random.default_rng(
        rng.randint(1, 999999)
    )
    return generator.normal(
        0,
        strength,
        (h, w)
    ).astype(np.float32)


def _material_surface(w, h, color, rng, strength=7):
    """Мелкозернистая поверхность материала."""

    base = np.array(
        _rgb(color),
        dtype=np.float32
    )

    noise = _noise_array(
        w, h, rng, strength
    )

    # Крупные пятна неоднородности.
    small_w = max(2, w // 45)
    small_h = max(2, h // 45)

    coarse = Image.fromarray(
        np.uint8(
            np.clip(
                np.random.default_rng(
                    rng.randint(1, 999999)
                ).normal(
                    128, 24,
                    (small_h, small_w)
                ),
                0, 255
            )
        ),
        "L"
    ).resize(
        (w, h),
        Image.Resampling.BICUBIC
    )

    coarse_noise = (
        np.asarray(coarse, dtype=np.float32) - 128
    ) * 0.16

    values = (
        base[None, None, :]
        + noise[:, :, None]
        + coarse_noise[:, :, None]
    )

    values = np.clip(values, 0, 255).astype(np.uint8)

    alpha = np.full(
        (h, w, 1),
        255,
        dtype=np.uint8
    )

    return Image.fromarray(
        np.concatenate((values, alpha), axis=2),
        "RGBA"
    )


def _make_irregular_mask(w, h, rng, roughness=0.07):
    """Неровная рваная форма отдельного куска материала."""

    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)

    points = []
    steps = 9

    # Верхний край.
    for i in range(steps + 1):
        x = int(i * w / steps)
        y = int(rng.uniform(0, h * roughness))
        points.append((x, y))

    # Правый край.
    for i in range(1, steps + 1):
        y = int(i * h / steps)
        x = int(w - rng.uniform(0, w * roughness))
        points.append((x, y))

    # Нижний край.
    for i in range(1, steps + 1):
        x = int(w - i * w / steps)
        y = int(h - rng.uniform(0, h * roughness))
        points.append((x, y))

    # Левый край.
    for i in range(1, steps):
        y = int(h - i * h / steps)
        x = int(rng.uniform(0, w * roughness))
        points.append((x, y))

    draw.polygon(points, fill=255)

    return mask


def _paste_shadow(canvas, mask, x, y, blur=8, opacity=115):
    shadow = Image.new(
        "RGBA",
        canvas.size,
        (0, 0, 0, 0)
    )

    blurred = mask.filter(
        ImageFilter.GaussianBlur(max(1, blur))
    )

    blurred = blurred.point(
        lambda p: int(p * opacity / 255)
    )

    shadow.putalpha(blurred)

    shifted = Image.new(
        "RGBA",
        canvas.size,
        (0, 0, 0, 0)
    )

    shifted.alpha_composite(
        shadow,
        (x, y)
    )

    canvas.alpha_composite(shifted)


# =========================================================
# 2. МЯТАЯ БУМАГА
# =========================================================

def draw_crumpled_paper(
    w,
    h,
    rng,
    color_rgb=(242, 242, 240),
    progress=0.0,
):
    """
    Полноразмерный лист мятой бумаги.
    Многоугольные складки, светлые грани,
    глубокие тени и мелкая бумажная фактура.
    """

    color = _rgb(color_rgb)
    r = _frame_rng(rng, progress, 8, 7919)

    cols = max(6, min(16, w // 85))
    rows = max(8, min(22, h // 85))

    points = []

    for y in range(rows + 1):
        row = []

        for x in range(cols + 1):
            px = int(
                x * w / cols
                + r.uniform(-w / cols * 0.22, w / cols * 0.22)
            )
            py = int(
                y * h / rows
                + r.uniform(-h / rows * 0.22, h / rows * 0.22)
            )

            row.append((
                max(0, min(w - 1, px)),
                max(0, min(h - 1, py))
            ))

        points.append(row)

    img = _material_surface(
        w, h, color, r, 3.5
    )

    # Грани складок.
    faces = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )
    fd = ImageDraw.Draw(faces, "RGBA")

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
                shade = r.uniform(0.72, 1.22)
                face_color = _shade(color, shade)

                fd.polygon(
                    tri,
                    fill=(*face_color, 105)
                )

    img.alpha_composite(faces)

    # Узкие тени и блики вдоль заломов.
    folds = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )
    draw = ImageDraw.Draw(folds, "RGBA")

    for _ in range(r.randint(35, 65)):
        x1 = r.randint(-w // 8, w)
        y1 = r.randint(-h // 8, h)
        x2 = x1 + r.randint(-w // 3, w // 3)
        y2 = y1 + r.randint(-h // 4, h // 4)

        bend = r.randint(-45, 45)

        mid = (
            (x1 + x2) // 2 + bend,
            (y1 + y2) // 2 - bend
        )

        points_line = [
            (x1, y1),
            mid,
            (x2, y2)
        ]

        draw.line(
            points_line,
            fill=(40, 34, 27, 105),
            width=max(2, min(w, h) // 300)
        )

        highlight = [
            (x1 - 2, y1 - 2),
            (mid[0] - 2, mid[1] - 2),
            (x2 - 2, y2 - 2)
        ]

        draw.line(
            highlight,
            fill=(255, 255, 255, 145),
            width=max(1, min(w, h) // 650)
        )

    folds = folds.filter(
        ImageFilter.GaussianBlur(
            max(1, min(w, h) // 1200)
        )
    )

    img.alpha_composite(folds)

    # Тонкие волокна бумаги.
    fibers = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )
    draw = ImageDraw.Draw(fibers, "RGBA")

    for _ in range(max(100, (w * h) // 18000)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)
        length = r.randint(3, 18)

        draw.line(
            (x, y, min(w - 1, x + length), y + r.randint(-2, 2)),
            fill=(80, 72, 62, r.randint(8, 28)),
            width=1
        )

    img.alpha_composite(fibers)

    return img


# =========================================================
# 2. КАРТОН — РВАНЫЕ СЛОИ И ГОФРА
# =========================================================

def _draw_corrugated_edge(draw, box, color, rng, vertical=False):
    """Видимый срез гофры с тёмными каналами и светлыми дугами."""

    x1, y1, x2, y2 = box

    if vertical:
        length = y2 - y1
        thickness = x2 - x1
    else:
        length = x2 - x1
        thickness = y2 - y1

    step = max(7, int(thickness * 0.34))
    dark = _shade(color, 0.32)
    middle = _shade(color, 0.72)
    light = _shade(color, 1.45)

    for pos in range(0, length + step, step):
        if vertical:
            xx = x1 + int(thickness * 0.5)
            yy = y1 + pos

            draw.line(
                (x1, yy, x2, yy),
                fill=(*dark, 210),
                width=max(2, step // 3)
            )

            draw.arc(
                (
                    x1,
                    yy - step // 2,
                    x2,
                    yy + step // 2
                ),
                190,
                350,
                fill=(*light, 245),
                width=max(1, step // 7)
            )

        else:
            xx = x1 + pos
            cy = y1 + int(thickness * 0.5)

            draw.line(
                (
                    xx,
                    y1,
                    xx,
                    y2
                ),
                fill=(*dark, 220),
                width=max(2, step // 3)
            )

            draw.arc(
                (
                    xx - step // 2,
                    y1,
                    xx + step // 2,
                    y2
                ),
                190,
                350,
                fill=(*light, 245),
                width=max(1, step // 7)
            )


def _make_cardboard_piece(w, h, color, rng):
    """Создаёт отдельный объёмный кусок картона."""

    mask = _make_irregular_mask(
        w, h, rng, roughness=0.055
    )

    surface = _material_surface(
        w, h, color, rng, 8
    )

    # Мягкие крупные пятна на бумажном слое.
    shade_layer = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )
    sd = ImageDraw.Draw(shade_layer, "RGBA")

    for _ in range(22):
        x = rng.randint(0, w)
        y = rng.randint(0, h)
        radius = rng.randint(
            max(3, min(w, h) // 25),
            max(5, min(w, h) // 8)
        )

        shade = rng.choice([
            (30, 20, 10, 13),
            (255, 245, 220, 22),
        ])

        sd.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=shade
        )

    shade_layer = shade_layer.filter(
        ImageFilter.GaussianBlur(
            max(2, min(w, h) // 22)
        )
    )

    surface.alpha_composite(shade_layer)

    # Открытый торец с видимой гофрой.
    edge = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )
    ed = ImageDraw.Draw(edge, "RGBA")

    edge_height = max(8, int(h * rng.uniform(0.08, 0.17)))
    edge_y = h - edge_height

    ed.rectangle(
        (0, edge_y, w, h),
        fill=(*_shade(color, 0.48), 235)
    )

    _draw_corrugated_edge(
        ed,
        (0, edge_y, w - 1, h - 1),
        color,
        rng,
        vertical=False
    )

    # Рваные белёсые волокна на верхнем крае торца.
    for _ in range(max(20, w // 12)):
        x = rng.randint(0, w - 1)
        y = edge_y + rng.randint(-3, 4)
        length = rng.randint(2, 12)

        ed.line(
            (x, y, min(w - 1, x + length), y - rng.randint(0, 3)),
            fill=(235, 220, 190, rng.randint(45, 135)),
            width=1
        )

    surface.alpha_composite(edge)

    # Тёмные повреждения и вмятины.
    dents = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )
    dd = ImageDraw.Draw(dents, "RGBA")

    for _ in range(rng.randint(8, 20)):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, max(1, h - edge_height))
        rx = rng.randint(2, max(3, w // 35))
        ry = rng.randint(1, max(2, h // 70))

        dd.ellipse(
            (x - rx, y - ry, x + rx, y + ry),
            fill=(40, 27, 15, rng.randint(12, 45))
        )

    dents = dents.filter(
        ImageFilter.GaussianBlur(1.2)
    )
    surface.alpha_composite(dents)

    # Маска ограничивает материал рваными краями.
    surface.putalpha(mask)

    return surface, mask


def draw_corrugated_cardboard(
    w,
    h,
    rng,
    base_rgb,
    progress=0.5,
    is_anim=False,
):
    """
    Рваные куски настоящего гофрокартона.
    Видимые слои бумаги, открытая гофра,
    волокна, тени и фактура.
    """

    if is_anim:
        r = _frame_rng(rng, progress, 9, 5381)
    else:
        r = random.Random(rng.randint(1, 999999))

    color = _rgb(base_rgb)

    if sum(color) < 100:
        color = _shade(color, 1.65)
    elif sum(color) > 690:
        color = _shade(color, 0.76)

    canvas = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    count = r.randint(1, 3)

    for index in range(count):
        piece_w = int(
            w * r.uniform(0.24, 0.58)
        )
        piece_h = int(
            h * r.uniform(0.09, 0.23)
        )

        if r.random() < 0.35:
            piece_w = int(w * r.uniform(0.10, 0.23))
            piece_h = int(h * r.uniform(0.22, 0.48))

        piece_w = max(80, min(w, piece_w))
        piece_h = max(55, min(h, piece_h))

        x = r.randint(
            -piece_w // 5,
            max(-piece_w // 5, w - piece_w // 2)
        )
        y = r.randint(
            -piece_h // 4,
            max(-piece_h // 4, h - piece_h // 2)
        )

        piece_color = _shade(
            color,
            r.uniform(0.78, 1.22)
        )

        piece, mask = _make_cardboard_piece(
            piece_w,
            piece_h,
            piece_color,
            r
        )

        # Отдельная глубокая тень под картоном.
        shadow_canvas = Image.new(
            "RGBA",
            (w, h),
            (0, 0, 0, 0)
        )

        shadow_mask = mask.filter(
            ImageFilter.GaussianBlur(
                max(2, min(piece_w, piece_h) // 24)
            )
        )

        shadow_mask = shadow_mask.point(
            lambda p: int(p * 0.62)
        )

        shadow = Image.new(
            "RGBA",
            (piece_w, piece_h),
            (12, 9, 6, 0)
        )
        shadow.putalpha(shadow_mask)

        shadow_canvas.alpha_composite(
            shadow,
            (x + max(3, piece_w // 35),
             y + max(4, piece_h // 16))
        )

        canvas.alpha_composite(shadow_canvas)
        canvas.alpha_composite(piece, (x, y))

        # Тонкий свет по верхней рваной кромке.
        edge = mask.filter(ImageFilter.FIND_EDGES)
        edge = edge.point(
            lambda p: 255 if p > 35 else 0
        )

        highlight = Image.new(
            "RGBA",
            (piece_w, piece_h),
            (*_shade(piece_color, 1.5), 0)
        )

        highlight.putalpha(
            edge.point(lambda p: int(p * 0.42))
        )

        canvas.alpha_composite(
            highlight,
            (x, y)
        )

    return canvas


# =========================================================
# 4. ПЛЁНКА И КАДРЫ
# =========================================================

def draw_film_frames(
    w,
    h,
    rng,
    base_rgb,
    progress=0.0,
):
    """
    Киноплёнка, перфорация, потёртости,
    маркировка и отдельные фрагменты плёнки.
    """

    r = _frame_rng(rng, progress, 12, 313)

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(img, "RGBA")

    color = _rgb(base_rgb)
    dark = (12, 13, 16, 245)
    light = (238, 235, 224, 245)

    mode = r.randint(0, 5)
    shift = int(progress * max(w, h) * 1.5)

    if mode in (0, 1, 2):
        bw = max(32, int(w * 0.105))
        step = max(48, int(h / 14))
        offset = shift % step

        draw.rectangle(
            (0, 0, bw, h),
            fill=dark
        )

        if mode != 2:
            draw.rectangle(
                (w - bw, 0, w, h),
                fill=dark
            )

        for y in range(-step + offset, h + step, step):
            top = y + int(step * 0.2)
            bottom = y + int(step * 0.78)

            draw.rounded_rectangle(
                (
                    int(bw * 0.28),
                    top,
                    int(bw * 0.72),
                    bottom
                ),
                radius=max(3, bw // 12),
                fill=light
            )

            if mode != 2:
                draw.rounded_rectangle(
                    (
                        w - int(bw * 0.72),
                        top,
                        w - int(bw * 0.28),
                        bottom
                    ),
                    radius=max(3, bw // 12),
                    fill=light
                )

    elif mode == 3:
        bh = max(34, int(h * 0.09))
        step = max(55, int(w / 10))
        offset = shift % step

        draw.rectangle(
            (0, 0, w, bh),
            fill=dark
        )
        draw.rectangle(
            (0, h - bh, w, h),
            fill=dark
        )

        for x in range(-step + offset, w + step, step):
            draw.rounded_rectangle(
                (
                    x + 5,
                    int(bh * 0.22),
                    x + int(step * 0.58),
                    int(bh * 0.75)
                ),
                radius=5,
                fill=light
            )

            draw.rounded_rectangle(
                (
                    x + 5,
                    h - int(bh * 0.75),
                    x + int(step * 0.58),
                    h - int(bh * 0.22)
                ),
                radius=5,
                fill=light
            )

    elif mode == 4:
        # Единственный режим с полноценной рамкой плёнки.
        bw = int(w * 0.075)
        bh = int(h * 0.06)

        draw.rectangle(
            (0, 0, w, h),
            fill=dark
        )

        draw.rectangle(
            (bw, bh, w - bw, h - bh),
            fill=(0, 0, 0, 0)
        )

        for x in range(
            bw,
            w - bw,
            max(35, w // 15)
        ):
            draw.rounded_rectangle(
                (
                    x,
                    5,
                    x + max(12, w // 30),
                    bh - 5
                ),
                radius=4,
                fill=light
            )

            draw.rounded_rectangle(
                (
                    x,
                    h - bh + 5,
                    x + max(12, w // 30),
                    h - 5
                ),
                radius=4,
                fill=light
            )

    else:
        # Вертикальная полоса плёнки.
        bw = int(w * 0.19)
        x0 = r.choice([0, w - bw])

        draw.rectangle(
            (x0, 0, x0 + bw, h),
            fill=dark
        )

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

    # Цветные маркировочные царапины и следы проявки.
    for _ in range(r.randint(8, 20)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)

        length = r.randint(
            max(8, min(w, h) // 80),
            max(15, min(w, h) // 18)
        )

        draw.line(
            (
                x,
                y,
                min(w - 1, x + length),
                y + r.randint(-3, 3)
            ),
            fill=(*color, r.randint(35, 110)),
            width=1
        )

    # Мелкая пыль на самой плёнке.
    for _ in range(r.randint(35, 90)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)
        radius = r.choice([1, 1, 2, 3])

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(235, 235, 225, r.randint(25, 100))
        )

    return img


# =========================================================
# 5. ПЫЛЬ И ЦАРАПИНЫ
# =========================================================

def draw_dust_and_scratches(
    w,
    h,
    rng,
    base_rgb,
    progress=0.0,
):
    """
    Пыль, волоски, длинные царапины,
    дефекты эмульсии и вспышки киноплёнки.
    """

    frame_seed = (
        rng.randint(1, 999999)
        + int(progress * 24) * 1009
    )

    r = random.Random(frame_seed)

    color = _rgb(base_rgb)

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(img, "RGBA")

    scale = max(
        0.55,
        min(w, h) / 900
    )

    # Мелкая пыль.
    for _ in range(r.randint(220, 480)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)

        radius = r.choices(
            [1, 2, 3, 4],
            weights=[48, 30, 16, 6]
        )[0]

        alpha = r.randint(25, 175)

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(*color, alpha)
        )

    # Длинные царапины.
    for _ in range(r.randint(12, 25)):
        direction = r.choice([
            "horizontal",
            "vertical",
            "diagonal",
            "curved",
        ])

        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)

        length = r.randint(
            max(20, int(min(w, h) * 0.05)),
            max(40, int(min(w, h) * 0.48))
        )

        if direction == "horizontal":
            points = [
                (x, y),
                (
                    min(w - 1, x + length),
                    max(0, min(h - 1, y + r.randint(-3, 3)))
                )
            ]

        elif direction == "vertical":
            points = [
                (x, y),
                (
                    max(0, min(w - 1, x + r.randint(-3, 3))),
                    min(h - 1, y + length)
                )
            ]

        elif direction == "diagonal":
            angle = r.uniform(-math.pi, math.pi)

            end_x = max(
                0,
                min(
                    w - 1,
                    int(x + math.cos(angle) * length)
                )
            )

            end_y = max(
                0,
                min(
                    h - 1,
                    int(y + math.sin(angle) * length)
                )
            )

            points = [
                (x, y),
                (end_x, end_y)
            ]

        else:
            points = [(x, y)]
            angle = r.uniform(0, math.tau)
            px, py = x, y

            for _ in range(r.randint(5, 12)):
                angle += r.uniform(-0.45, 0.45)

                px += math.cos(angle) * r.randint(5, 18)
                py += math.sin(angle) * r.randint(5, 18)

                points.append((
                    max(0, min(w - 1, int(px))),
                    max(0, min(h - 1, int(py)))
                ))

        alpha = r.randint(65, 225)
        width = r.choice([1, 1, 2, 3])

        draw.line(
            points,
            fill=(*color, alpha),
            width=width
        )

    # Тонкие волоски и волокна.
    for _ in range(r.randint(18, 38)):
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

            points.append((
                max(0, min(w - 1, int(px))),
                max(0, min(h - 1, int(py)))
            ))

        draw.line(
            points,
            fill=(*color, r.randint(45, 155)),
            width=1
        )

    # Пятна старой эмульсии.
    for _ in range(r.randint(8, 20)):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)

        rx = r.randint(
            2,
            max(3, int(12 * scale))
        )

        ry = r.randint(
            2,
            max(3, int(18 * scale))
        )

        draw.ellipse(
            (
                x - rx,
                y - ry,
                x + rx,
                y + ry
            ),
            fill=(*color, r.randint(15, 75))
        )

    # Редкие яркие вспыхивающие царапины.
    if r.random() < 0.35:
        for _ in range(r.randint(1, 3)):
            if r.random() < 0.5:
                x = r.randint(0, w - 1)

                draw.line(
                    (
                        x,
                        0,
                        max(0, min(w - 1, x + r.randint(-5, 5))),
                        h - 1
                    ),
                    fill=(*color, r.randint(130, 235)),
                    width=r.choice([1, 2])
                )

            else:
                y = r.randint(0, h - 1)

                draw.line(
                    (
                        0,
                        y,
                        w - 1,
                        max(0, min(h - 1, y + r.randint(-4, 4)))
                    ),
                    fill=(*color, r.randint(100, 220)),
                    width=1
                )

    return img
