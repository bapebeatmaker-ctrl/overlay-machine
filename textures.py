
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageChops


def fast_erode(img, intensity=0.32):
    w, h = img.size

    noise = Image.effect_noise(
        (max(4, w // 4), max(4, h // 4)), 90
    ).resize((w, h), Image.Resampling.NEAREST)

    r, g, b, a = img.split()

    threshold = max(0, min(255, int(255 * intensity)))
    mask = noise.point(lambda p: 0 if p < threshold else 255)

    return Image.merge(
        "RGBA",
        (r, g, b, ImageChops.multiply(a, mask))
    )


def draw_corrugated_cardboard(w, h, rng, rgb):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    dark = (
        max(0, rgb[0] - 75),
        max(0, rgb[1] - 65),
        max(0, rgb[2] - 55),
        245
    )

    middle = rgb + (245,)
    light = (
        min(255, rgb[0] + 45),
        min(255, rgb[1] + 40),
        min(255, rgb[2] + 35),
        245
    )

    band_h = rng.randint(
        max(120, h // 6),
        max(260, h // 3)
    )

    y0 = rng.randint(
        int(h * 0.1),
        max(int(h * 0.15), h - band_h - 50)
    )

    draw.rectangle(
        [0, y0, w, y0 + band_h],
        fill=dark
    )

    layers = rng.randint(2, 4)
    step_y = max(1, band_h // layers)
    thickness = max(5, step_y // 7)

    for layer in range(layers):
        ly = y0 + layer * step_y
        phase = rng.uniform(0, math.tau)
        frequency = rng.uniform(0.025, 0.055)

        points = []

        for x in range(0, w + 16, 8):
            y = (
                ly + step_y * 0.5
                + math.sin(x * frequency + phase) * step_y * 0.34
            )
            points.append((x, int(y)))

        draw.line(
            points,
            fill=middle,
            width=thickness,
            joint="curve"
        )

        highlight = [
            (x, y - 2) for x, y in points
        ]

        draw.line(
            highlight,
            fill=light,
            width=2,
            joint="curve"
        )

    # Irregular torn edges
    for _ in range(rng.randint(12, 24)):
        x = rng.randint(0, w)
        y = rng.choice([y0, y0 + band_h])
        size = rng.randint(3, max(5, w // 180))

        draw.polygon(
            [
                (x - size, y),
                (x, y + rng.choice([-size, size])),
                (x + size, y)
            ],
            fill=middle
        )

    return fast_erode(img, 0.18)


def draw_crumpled_paper(w, h, rng, rgb):
    sw = max(180, w // 3)
    sh = max(180, h // 3)

    height_map = Image.new("L", (sw, sh), 135)
    draw = ImageDraw.Draw(height_map)

    for _ in range(rng.randint(75, 130)):
        cx = rng.randint(-20, sw + 20)
        cy = rng.randint(-20, sh + 20)

        radius = rng.randint(
            max(10, sw // 10),
            max(12, sw // 3)
        )

        count = rng.randint(4, 7)
        points = []

        for k in range(count):
            angle = math.tau * k / count
            angle += rng.uniform(-0.3, 0.3)

            distance = radius * rng.uniform(0.5, 1.3)

            points.append((
                int(cx + math.cos(angle) * distance),
                int(cy + math.sin(angle) * distance)
            ))

        shade = rng.randint(70, 210)

        draw.polygon(
            points,
            fill=shade,
            outline=min(255, shade + 45)
        )

    for _ in range(rng.randint(90, 160)):
        x1 = rng.randint(0, sw)
        y1 = rng.randint(0, sh)

        angle = rng.uniform(0, math.tau)
        length = rng.randint(15, max(20, sw // 3))

        x2 = x1 + int(math.cos(angle) * length)
        y2 = y1 + int(math.sin(angle) * length)

        draw.line(
            [(x1, y1), (x2, y2)],
            fill=rng.randint(215, 255),
            width=1
        )

        draw.line(
            [(x1 + 1, y1 + 1), (x2 + 1, y2 + 1)],
            fill=rng.randint(40, 95),
            width=1
        )

    height_map = height_map.filter(
        ImageFilter.GaussianBlur(0.8)
    )

    embossed = ImageChops.blend(
        height_map,
        height_map.filter(ImageFilter.EMBOSS),
        0.55
    )

    embossed = embossed.resize(
        (w, h),
        Image.Resampling.BICUBIC
    )

    noise = Image.effect_noise((w, h), 14)

    final_map = ImageChops.blend(
        embossed,
        noise,
        0.16
    )

    channels = [
        Image.eval(
            final_map,
            lambda p, c=c: max(
                0,
                min(255, int(c * (0.58 + p / 260.0)))
            )
        )
        for c in rgb
    ]

    alpha = Image.new("L", (w, h), 225)

    return Image.merge(
        "RGBA",
        (*channels, alpha)
    )


def draw_film_frames(w, h, rng, colors_rgb):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    color = colors_rgb[0] + (245,)

    frame_w = max(34, w // 15)
    frame_h = max(26, h // 28)

    step = frame_h * 3

    start = rng.randint(0, step)

    for y in range(-step + start, h + step, step):
        draw.rounded_rectangle(
            [
                int(w * 0.03),
                y,
                int(w * 0.03) + frame_w,
                y + frame_h
            ],
            radius=7,
            fill=color
        )

    if rng.random() > 0.4:
        y = rng.randint(int(h * 0.1), int(h * 0.8))

        draw.rectangle(
            [0, y, w, y + max(6, h // 120)],
            fill=color
        )

    if rng.random() > 0.35:
        lens = Image.new(
            "RGBA",
            (max(1, w // 4), max(1, h // 4)),
            (0, 0, 0, 0)
        )

        lx = rng.randint(0, max(0, w // 4 - 1))
        ly = rng.randint(0, max(0, h // 4 - 1))

        radius = rng.randint(
            max(1, w // 8),
            max(2, w // 4)
        )

        ImageDraw.Draw(lens, "RGBA").ellipse(
            [
                lx - radius,
                ly - radius,
                lx + radius,
                ly + radius
            ],
            fill=(255, 140, 60, rng.randint(110, 185))
        )

        lens = lens.filter(
            ImageFilter.GaussianBlur(16)
        ).resize(
            (w, h),
            Image.Resampling.BILINEAR
        )

        img = Image.alpha_composite(img, lens)

    return img
