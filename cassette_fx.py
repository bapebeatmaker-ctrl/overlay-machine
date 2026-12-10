
import math
import random
from PIL import Image, ImageDraw


def _draw_reel(draw, cx, cy, radius, tape_radius, angle, color):
    dark = (20, 22, 26, 245)
    light = (225, 230, 235, 245)

    draw.ellipse(
        (cx - tape_radius, cy - tape_radius,
         cx + tape_radius, cy + tape_radius),
        fill=(35, 29, 27, 245),
        outline=(95, 92, 88, 255),
        width=max(1, radius // 12)
    )

    draw.ellipse(
        (cx - radius, cy - radius,
         cx + radius, cy + radius),
        fill=dark,
        outline=color,
        width=max(2, radius // 9)
    )

    for k in range(6):
        a = math.radians(angle + k * 60)
        x1 = cx + math.cos(a) * radius * 0.3
        y1 = cy + math.sin(a) * radius * 0.3
        x2 = cx + math.cos(a) * radius * 0.82
        y2 = cy + math.sin(a) * radius * 0.82

        draw.line(
            (int(x1), int(y1), int(x2), int(y2)),
            fill=light,
            width=max(2, radius // 7)
        )

    hub = max(3, radius // 4)
    draw.ellipse(
        (cx - hub, cy - hub, cx + hub, cy + hub),
        fill=color,
        outline=light,
        width=max(1, radius // 12)
    )


def _make_vhs(w, body_color, label_color, angle, tape_ratio, style):
    h = max(1, int(w * 0.56))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")

    dark = (25, 27, 31, 255)
    border = (105, 110, 118, 255)

    if style == 0:
        body = dark
    elif style == 1:
        body = (*body_color, 245)
    else:
        body = (*body_color, 215)

    d.rounded_rectangle(
        (2, 2, w - 3, h - 3),
        radius=max(7, w // 28),
        fill=body,
        outline=border,
        width=max(2, w // 100)
    )

    d.rectangle(
        (int(w * 0.05), int(h * 0.12),
         int(w * 0.95), int(h * 0.18)),
        fill=(65, 68, 74, 255)
    )

    wy0 = int(h * 0.25)
    wy1 = int(h * 0.84)

    lx = int(w * 0.07)
    rx = int(w * 0.93)

    d.rounded_rectangle(
        (lx, wy0, int(w * 0.34), wy1),
        radius=max(4, w // 50),
        fill=(150, 165, 175, 100),
        outline=border,
        width=2
    )
    d.rounded_rectangle(
        (int(w * 0.66), wy0, rx, wy1),
        radius=max(4, w // 50),
        fill=(150, 165, 175, 100),
        outline=border,
        width=2
    )

    center_y = (wy0 + wy1) // 2
    hub = max(5, int(w * 0.055))
    max_tape = max(hub + 2, int(w * 0.125))

    left_tape = int(hub + (max_tape - hub) * tape_ratio)
    right_tape = int(hub + (max_tape - hub) * (1.0 - tape_ratio))

    _draw_reel(
        d, int(w * 0.205), center_y, hub,
        left_tape, angle, label_color
    )
    _draw_reel(
        d, int(w * 0.795), center_y, hub,
        right_tape, -angle * 1.12, label_color
    )

    cx0 = int(w * 0.37)
    cx1 = int(w * 0.63)

    if style == 2:
        label = (*label_color, 245)
    else:
        label = (235, 235, 226, 245)

    d.rounded_rectangle(
        (cx0, wy0, cx1, wy1),
        radius=max(3, w // 60),
        fill=label,
        outline=(80, 85, 90, 255),
        width=2
    )

    for i in range(3):
        y = int(wy0 + (wy1 - wy0) * (0.25 + i * 0.22))
        d.line(
            (cx0 + 5, y, cx1 - 5, y),
            fill=(90, 95, 100, 180),
            width=max(1, w // 250)
        )

    return im


def _make_audio_cassette(w, body_color, label_color, angle, tape_ratio, style):
    h = max(1, int(w * 0.63))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")

    body = (*body_color, 225 if style % 2 else 245)
    border = (85, 90, 98, 255)

    d.rounded_rectangle(
        (2, 2, w - 3, h - 3),
        radius=max(7, w // 25),
        fill=body,
        outline=border,
        width=max(2, w // 100)
    )

    d.rounded_rectangle(
        (int(w * 0.08), int(h * 0.12),
         int(w * 0.92), int(h * 0.75)),
        radius=max(4, w // 50),
        fill=(*label_color, 225),
        outline=(65, 70, 78, 255),
        width=2
    )

    d.rounded_rectangle(
        (int(w * 0.19), int(h * 0.29),
         int(w * 0.81), int(h * 0.65)),
        radius=max(5, w // 35),
        fill=(35, 39, 43, 210),
        outline=(165, 170, 175, 230),
        width=2
    )

    hub = max(5, int(w * 0.065))
    max_tape = max(hub + 2, int(w * 0.16))

    left_tape = int(hub + (max_tape - hub) * tape_ratio)
    right_tape = int(hub + (max_tape - hub) * (1.0 - tape_ratio))

    _draw_reel(
        d, int(w * 0.31), int(h * 0.47),
        hub, left_tape, angle, (235, 235, 235)
    )
    _draw_reel(
        d, int(w * 0.69), int(h * 0.47),
        hub, right_tape, -angle * 1.1, (235, 235, 235)
    )

    d.polygon(
        [
            (int(w * 0.15), h - 3),
            (int(w * 0.23), int(h * 0.77)),
            (int(w * 0.77), int(h * 0.77)),
            (int(w * 0.85), h - 3)
        ],
        fill=(38, 42, 48, 245)
    )

    for x in (int(w * 0.12), int(w * 0.88)):
        rr = max(3, w // 65)
        d.ellipse(
            (x - rr, int(h * 0.12) - rr,
             x + rr, int(h * 0.12) + rr),
            fill=(210, 45, 45, 255)
        )

    return im


def draw_cassettes_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    palette = []
    for color in colors or []:
        try:
            palette.append(
                tuple(max(0, min(255, int(v))) for v in color[:3])
            )
        except (TypeError, ValueError):
            pass

    if not palette:
        palette = [
            (220, 50, 65),
            (40, 170, 210),
            (230, 190, 80)
        ]

    # Композиция определяется seed и сохраняется между кадрами.
    total = rng.randint(1, 5)
    objects = []

    for i in range(total):
        is_vhs = rng.random() > 0.45
        style = rng.randint(0, 2)
        body_color = rng.choice(palette)
        label_color = rng.choice(palette)

        if total == 1:
            cw = int(min(w, h) * 0.66)
            cx = w // 2
            cy = h // 2
        else:
            cw = int(min(w, h) * rng.uniform(0.27, 0.43))
            cx = rng.randint(int(w * 0.12), int(w * 0.88))
            cy = rng.randint(int(h * 0.12), int(h * 0.88))

        rotation = rng.choice(
            [0, 0, 0, 90, -90, 180, rng.uniform(-25, 25)]
        )
        direction = rng.choice([-1, 1])
        start_angle = rng.uniform(0, 360)
        phase = rng.uniform(0, math.tau)

        objects.append((
            is_vhs, style, body_color, label_color,
            cw, cx, cy, rotation, direction,
            start_angle, phase
        ))

    p = max(0.0, min(1.0, float(progress)))

    for item in objects:
        (
            is_vhs, style, body_color, label_color,
            cw, cx, cy, rotation, direction,
            start_angle, phase
        ) = item

        # Вращение бобин и движение магнитной ленты.
        motion = p if is_anim else 0.0
        angle = start_angle + motion * 1440.0 * direction
        tape_ratio = 0.5 + 0.34 * math.sin(
            motion * math.tau * 2.0 + phase
        )
        tape_ratio = max(0.12, min(0.88, tape_ratio))

        if is_vhs:
            cass = _make_vhs(
                cw, body_color, label_color,
                angle, tape_ratio, style
            )
        else:
            cass = _make_audio_cassette(
                cw, body_color, label_color,
                angle, tape_ratio, style
            )

        cass = cass.rotate(
            rotation,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        img.alpha_composite(
            cass,
            (int(cx - cass.width // 2),
             int(cy - cass.height // 2))
        )

    return img
