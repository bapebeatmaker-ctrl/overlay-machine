
import math
import random
from PIL import Image, ImageDraw, ImageFilter


def _rgb(color):
    return tuple(max(0, min(255, int(v))) for v in color[:3])


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color
    )


def _light(color, amount):
    return tuple(
        max(0, min(255, int(v + amount)))
        for v in color
    )


def _paste_clipped(base, overlay, xy):
    x, y = int(xy[0]), int(xy[1])
    left = max(0, x)
    top = max(0, y)
    right = min(base.width, x + overlay.width)
    bottom = min(base.height, y + overlay.height)

    if right <= left or bottom <= top:
        return

    crop = overlay.crop((
        left - x,
        top - y,
        right - x,
        bottom - y
    ))
    base.alpha_composite(crop, (left, top))


def _draw_reel(draw, cx, cy, radius, tape_radius,
               angle, color):

    dark = (17, 20, 24)
    light = (220, 225, 228)
    color = _rgb(color)

    # Тёмная лента внутри бобины.
    draw.ellipse(
        (
            cx - tape_radius, cy - tape_radius,
            cx + tape_radius, cy + tape_radius
        ),
        fill=(29, 27, 25, 255),
        outline=(105, 105, 100, 255),
        width=max(2, radius // 10)
    )

    # Витки магнитной ленты.
    for ring in range(3):
        rr = max(radius + 2, tape_radius - ring * max(2, radius // 5))
        draw.arc(
            (cx - rr, cy - rr, cx + rr, cy + rr),
            start=15 + ring * 35,
            end=330 + ring * 35,
            fill=(90 + ring * 20, 82 + ring * 15, 70 + ring * 12, 210),
            width=max(1, radius // 14)
        )

    # Корпус бобины.
    draw.ellipse(
        (
            cx - radius, cy - radius,
            cx + radius, cy + radius
        ),
        fill=dark,
        outline=color,
        width=max(2, radius // 8)
    )

    draw.ellipse(
        (
            cx - radius * 0.78, cy - radius * 0.78,
            cx + radius * 0.78, cy + radius * 0.78
        ),
        outline=(125, 132, 139, 255),
        width=max(1, radius // 12)
    )

    # Спицы бобины.
    for k in range(6):
        a = math.radians(angle + k * 60)

        x1 = cx + math.cos(a) * radius * 0.25
        y1 = cy + math.sin(a) * radius * 0.25
        x2 = cx + math.cos(a) * radius * 0.78
        y2 = cy + math.sin(a) * radius * 0.78

        draw.line(
            (int(x1), int(y1), int(x2), int(y2)),
            fill=light,
            width=max(2, radius // 7)
        )

    hub = max(3, radius // 4)

    draw.ellipse(
        (
            cx - hub, cy - hub,
            cx + hub, cy + hub
        ),
        fill=color,
        outline=light,
        width=max(1, radius // 12)
    )

    draw.ellipse(
        (
            cx - max(1, hub // 3),
            cy - max(1, hub // 3),
            cx + max(1, hub // 3),
            cy + max(1, hub // 3)
        ),
        fill=(35, 38, 42, 255)
    )


def _draw_screw(draw, x, y, radius):
    draw.ellipse(
        (x-radius, y-radius, x+radius, y+radius),
        fill=(105, 111, 116, 255),
        outline=(25, 28, 32, 255),
        width=max(1, radius // 4)
    )
    draw.line(
        (x-radius//2, y, x+radius//2, y),
        fill=(28, 30, 34, 255),
        width=max(1, radius//3)
    )


def _make_vhs(w, body_color, label_color,
              angle, tape_ratio, style, rng):

    h = max(1, int(w * 0.56))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")

    body_color = _rgb(body_color)
    label_color = _rgb(label_color)

    dark = (22, 25, 29)
    border = (105, 112, 119)

    if style == 0:
        body = dark
    elif style == 1:
        body = body_color
    else:
        body = _shade(body_color, 0.72)

    # Основной корпус.
    d.rounded_rectangle(
        (3, 5, w-4, h-4),
        radius=max(7, w//28),
        fill=(*_shade(body, 0.48), 255),
        outline=(10, 12, 15, 255),
        width=max(2, w//90)
    )

    d.rounded_rectangle(
        (5, 3, w-6, h-8),
        radius=max(7, w//28),
        fill=(*body, 255),
        outline=(*border, 255),
        width=max(2, w//100)
    )

    # Верхний отражающий кант.
    d.line(
        (int(w*.05), int(h*.045), int(w*.95), int(h*.045)),
        fill=(225, 230, 235, 100),
        width=max(1, w//180)
    )

    # Верхняя техническая полоса.
    d.rectangle(
        (
            int(w*.05), int(h*.12),
            int(w*.95), int(h*.18)
        ),
        fill=(45, 49, 55, 255)
    )

    # Окошки бобин.
    wy0 = int(h*.25)
    wy1 = int(h*.84)
    lx = int(w*.07)
    rx = int(w*.93)

    for x0, x1 in (
        (lx, int(w*.34)),
        (int(w*.66), rx)
    ):
        d.rounded_rectangle(
            (x0, wy0, x1, wy1),
            radius=max(4, w//50),
            fill=(24, 31, 37, 235),
            outline=(160, 170, 177, 220),
            width=max(2, w//160)
        )

        d.line(
            (x0+4, wy0+3, x1-4, wy0+3),
            fill=(220, 230, 235, 75),
            width=1
        )

    center_y = (wy0 + wy1)//2
    hub = max(5, int(w*.055))
    max_tape = max(hub+2, int(w*.125))

    left_tape = int(
        hub + (max_tape-hub)*tape_ratio
    )
    right_tape = int(
        hub + (max_tape-hub)*(1.0-tape_ratio)
    )

    _draw_reel(
        d, int(w*.205), center_y, hub,
        left_tape, angle, label_color
    )
    _draw_reel(
        d, int(w*.795), center_y, hub,
        right_tape, -angle*1.12, label_color
    )

    # Центральная наклейка.
    cx0 = int(w*.37)
    cx1 = int(w*.63)

    label = (
        label_color if style == 2
        else (225, 226, 218)
    )

    d.rounded_rectangle(
        (cx0, wy0, cx1, wy1),
        radius=max(3, w//60),
        fill=(*label, 245),
        outline=(65, 70, 76, 255),
        width=max(1, w//180)
    )

    for i in range(3):
        y = int(wy0+(wy1-wy0)*(0.25+i*.22))
        d.line(
            (cx0+5, y, cx1-5, y),
            fill=(65, 70, 75, 170),
            width=max(1, w//250)
        )

    # Нижний механизм и зубцы.
    d.rectangle(
        (
            int(w*.15), int(h*.87),
            int(w*.85), int(h*.94)
        ),
        fill=(17, 20, 24, 255)
    )

    for i in range(9):
        x = int(w*(.19+i*.077))
        d.line(
            (x, int(h*.88), x, int(h*.93)),
            fill=(120, 126, 132, 190),
            width=max(1, w//300)
        )

    # Винты.
    screw_r = max(2, w//100)

    for x, y in (
        (int(w*.07), int(h*.10)),
        (int(w*.93), int(h*.10)),
        (int(w*.07), int(h*.90)),
        (int(w*.93), int(h*.90))
    ):
        _draw_screw(d, x, y, screw_r)

    # Мелкие царапины на пластике.
    for _ in range(max(12, w//12)):
        x = rng.randint(8, w-9)
        y = rng.randint(8, h-9)

        if rng.random() < 0.5:
            d.line(
                (x, y, min(w-5, x+rng.randint(2, 10)), y),
                fill=(225, 230, 235, rng.randint(12, 45)),
                width=1
            )

    return im


def _make_audio_cassette(w, body_color, label_color,
                         angle, tape_ratio, style, rng):

    h = max(1, int(w*.63))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")

    body_color = _rgb(body_color)
    label_color = _rgb(label_color)

    body = (
        body_color if style != 0
        else (37, 40, 43)
    )

    # Корпус с глубокой нижней кромкой.
    d.rounded_rectangle(
        (3, 5, w-4, h-4),
        radius=max(7, w//25),
        fill=(*_shade(body, .48), 255),
        outline=(12, 14, 17, 255),
        width=max(2, w//90)
    )

    d.rounded_rectangle(
        (5, 3, w-6, h-9),
        radius=max(7, w//25),
        fill=(*body, 245 if style % 2 else 255),
        outline=(105, 112, 119, 255),
        width=max(2, w//100)
    )

    # Наклейка.
    d.rounded_rectangle(
        (
            int(w*.08), int(h*.12),
            int(w*.92), int(h*.75)
        ),
        radius=max(4, w//50),
        fill=(*label_color, 225),
        outline=(45, 50, 56, 255),
        width=max(2, w//150)
    )

    # Прозрачное окно.
    d.rounded_rectangle(
        (
            int(w*.19), int(h*.29),
            int(w*.81), int(h*.65)
        ),
        radius=max(5, w//35),
        fill=(24, 29, 34, 225),
        outline=(175, 185, 190, 220),
        width=max(2, w//160)
    )

    hub = max(5, int(w*.065))
    max_tape = max(hub+2, int(w*.16))

    left_tape = int(
        hub+(max_tape-hub)*tape_ratio
    )
    right_tape = int(
        hub+(max_tape-hub)*(1-tape_ratio)
    )

    _draw_reel(
        d, int(w*.31), int(h*.47),
        hub, left_tape, angle, (230, 230, 225)
    )

    _draw_reel(
        d, int(w*.69), int(h*.47),
        hub, right_tape, -angle*1.1,
        (230, 230, 225)
    )

    # Нижний прижимной механизм.
    d.polygon(
        [
            (int(w*.15), h-4),
            (int(w*.23), int(h*.77)),
            (int(w*.77), int(h*.77)),
            (int(w*.85), h-4)
        ],
        fill=(30, 34, 39, 255),
        outline=(130, 137, 143, 220)
    )

    for x in (int(w*.12), int(w*.88)):
        rr = max(3, w//65)
        d.ellipse(
            (
                x-rr, int(h*.12)-rr,
                x+rr, int(h*.12)+rr
            ),
            fill=(190, 45, 45, 255),
            outline=(35, 35, 35, 255)
        )

    # Винты и мелкие детали.
    screw_r = max(2, w//100)

    for x, y in (
        (int(w*.09), int(h*.88)),
        (int(w*.91), int(h*.88))
    ):
        _draw_screw(d, x, y, screw_r)

    # Царапины и следы эксплуатации.
    for _ in range(max(10, w//15)):
        x = rng.randint(8, w-9)
        y = rng.randint(8, h-9)

        d.point(
            (x, y),
            fill=(235, 235, 230, rng.randint(15, 65))
        )

    return im


def draw_cassettes_overlay(w, h, rng, colors,
                           progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA", (w, h), (0, 0, 0, 0)
    )

    palette = []

    for color in colors or []:
        try:
            palette.append(_rgb(color))
        except (TypeError, ValueError):
            pass

    if not palette:
        palette = [
            (220, 50, 65),
            (40, 170, 210),
            (230, 190, 80)
        ]

    # Композиция сохраняется при смене кадров.
    total = rng.randint(1, 5)
    objects = []

    for i in range(total):
        is_vhs = rng.random() > .45
        style = rng.randint(0, 2)

        body_color = rng.choice(palette)
        label_color = rng.choice(palette)

        if total == 1:
            cw = int(min(w, h)*.66)
            cx = w//2
            cy = h//2
        else:
            cw = int(min(w, h)*rng.uniform(.27, .43))

            # Не размещаем кассету так, чтобы большая
            # часть объекта уходила за границы кадра.
            margin_x = max(1, cw//2)
            margin_y = max(1, int(cw*.34))

            cx = rng.randint(
                min(margin_x, w//2),
                max(min(margin_x, w//2), w-min(margin_x, w//2))
            )
            cy = rng.randint(
                min(margin_y, h//2),
                max(min(margin_y, h//2), h-min(margin_y, h//2))
            )

        rotation = rng.choice([
            0, 0, 0, 90, -90, 180,
            rng.uniform(-25, 25)
        ])

        direction = rng.choice([-1, 1])
        start_angle = rng.uniform(0, 360)
        phase = rng.uniform(0, math.tau)

        objects.append((
            is_vhs, style, body_color, label_color,
            cw, cx, cy, rotation, direction,
            start_angle, phase
        ))

    p = max(0.0, min(1.0, float(progress)))

    for index, item in enumerate(objects):
        (
            is_vhs, style, body_color, label_color,
            cw, cx, cy, rotation, direction,
            start_angle, phase
        ) = item

        motion = p if is_anim else 0.0

        angle = (
            start_angle +
            motion*1440.0*direction
        )

        tape_ratio = .5 + .34*math.sin(
            motion*math.tau*2.0+phase
        )

        tape_ratio = max(.12, min(.88, tape_ratio))

        object_rng = random.Random(
            rng.randint(1, 999999)
        )

        if is_vhs:
            cass = _make_vhs(
                cw, body_color, label_color,
                angle, tape_ratio, style, object_rng
            )
        else:
            cass = _make_audio_cassette(
                cw, body_color, label_color,
                angle, tape_ratio, style, object_rng
            )

        cass = cass.rotate(
            rotation,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        # Мягкая тень.
        alpha = cass.getchannel("A")
        shadow = Image.new(
            "RGBA", cass.size, (0, 0, 0, 0)
        )
        shadow.putalpha(
            alpha.point(lambda a: int(a*.48))
        )
        shadow = shadow.filter(
            ImageFilter.GaussianBlur(
                max(2, cw//55)
            )
        )

        x = int(cx-cass.width//2)
        y = int(cy-cass.height//2)

        _paste_clipped(img, shadow, (x+5, y+7))
        _paste_clipped(img, cass, (x, y))

    return img
