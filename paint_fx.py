
import math
import random

from PIL import Image, ImageDraw, ImageFilter


def _rgba(color, alpha=255):
    return (
        int(color[0]),
        int(color[1]),
        int(color[2]),
        max(0, min(255, int(alpha))),
    )


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(
        int(a[i] * (1.0 - t) + b[i] * t)
        for i in range(3)
    )


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _curve(points, steps=80):
    """Catmull-Rom interpolation for natural flowing strokes."""
    if len(points) < 2:
        return points

    extended = [points[0]] + list(points) + [points[-1]]
    result = []

    for i in range(1, len(extended) - 2):
        p0 = extended[i - 1]
        p1 = extended[i]
        p2 = extended[i + 1]
        p3 = extended[i + 2]

        count = max(4, steps // (len(points) - 1))

        for j in range(count):
            t = j / count
            t2 = t * t
            t3 = t2 * t

            x = 0.5 * (
                2 * p1[0]
                + (-p0[0] + p2[0]) * t
                + (2*p0[0] - 5*p1[0] + 4*p2[0] - p3[0]) * t2
                + (-p0[0] + 3*p1[0] - 3*p2[0] + p3[0]) * t3
            )

            y = 0.5 * (
                2 * p1[1]
                + (-p0[1] + p2[1]) * t
                + (2*p0[1] - 5*p1[1] + 4*p2[1] - p3[1]) * t2
                + (-p0[1] + 3*p1[1] - 3*p2[1] + p3[1]) * t3
            )

            result.append((int(x), int(y)))

    result.append(tuple(map(int, points[-1])))
    return result


def _stroke_mask(size, points, widths):
    """Build a variable-width stroke mask."""
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)

    if len(points) < 2:
        return mask

    for i in range(len(points) - 1):
        t = i / max(1, len(points) - 2)
        width = int(
            widths[0] * (1.0 - t) + widths[1] * t
        )
        width = max(1, width)

        draw.line(
            [points[i], points[i + 1]],
            fill=255,
            width=width,
        )

        r = max(1, width // 2)
        x, y = points[i]
        draw.ellipse(
            (x-r, y-r, x+r, y+r),
            fill=255,
        )

    x, y = points[-1]
    r = max(1, widths[1] // 2)
    draw.ellipse(
        (x-r, y-r, x+r, y+r),
        fill=255,
    )

    return mask


def _paint_mask(canvas, mask, color, alpha=255):
    layer = Image.new(
        "RGBA",
        canvas.size,
        _rgba(color, alpha),
    )
    canvas.alpha_composite(
        Image.composite(
            layer,
            Image.new("RGBA", canvas.size, (0, 0, 0, 0)),
            mask,
        )
    )


def _draw_calligraphy(canvas, rng, color, w, h, progress, is_anim):
    """Large expressive marker and brush lettering strokes."""
    scale = max(1.0, min(w, h) / 900.0)

    margin = int(0.07 * min(w, h))
    cx = rng.randint(margin, max(margin, w - margin))
    cy = rng.randint(margin, max(margin, h - margin))

    length = rng.uniform(0.20, 0.48) * min(w, h)
    direction = rng.uniform(-0.9, 0.9)

    start = (
        cx - math.cos(direction) * length * 0.5,
        cy - math.sin(direction) * length * 0.5,
    )

    end = (
        cx + math.cos(direction) * length * 0.5,
        cy + math.sin(direction) * length * 0.5,
    )

    bend = rng.uniform(-0.35, 0.35) * length

    controls = [
        start,
        (
            cx - length * 0.18,
            cy + bend * 0.25,
        ),
        (
            cx + length * 0.16,
            cy - bend * 0.35,
        ),
        end,
    ]

    points = _curve(controls, 90)

    width = max(3, int(scale * rng.uniform(12, 30)))

    mask = _stroke_mask(
        canvas.size,
        points,
        (width, max(2, int(width * 0.12))),
    )

    # Dark offset gives the paint a slightly raised edge.
    shadow = Image.new("L", canvas.size, 0)
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.bitmap((0, 0), mask)

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow_mask = Image.new("L", canvas.size, 0)
    shadow_mask.paste(mask, (int(scale * 3), int(scale * 4)))
    shadow.putalpha(shadow_mask.point(lambda p: int(p * 0.35)))
    canvas.alpha_composite(shadow)

    _paint_mask(canvas, mask, color, rng.randint(190, 245))

    # Thin highlight follows one edge of the brush stroke.
    if rng.random() < 0.65:
        highlight = _mix(color, (255, 255, 255), 0.45)
        thin = _stroke_mask(
            canvas.size,
            points[::3],
            (max(1, width // 8), 1),
        )
        _paint_mask(canvas, thin, highlight, 125)


def _draw_spray(canvas, rng, color, w, h, progress, is_anim):
    """Dense aerosol center with a soft overspray halo."""
    scale = max(1.0, min(w, h) / 900.0)

    cx = rng.randint(int(w * 0.08), int(w * 0.92))
    cy = rng.randint(int(h * 0.08), int(h * 0.92))

    radius_x = rng.randint(
        max(20, int(w * 0.035)),
        max(25, int(w * 0.12)),
    )
    radius_y = rng.randint(
        max(20, int(h * 0.018)),
        max(25, int(h * 0.07)),
    )

    spray = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(spray)

    count = int(180 * scale)

    for _ in range(count):
        angle = rng.uniform(0, math.tau)
        distance = rng.random() ** 0.55

        x = cx + math.cos(angle) * radius_x * distance
        y = cy + math.sin(angle) * radius_y * distance

        dot_size = rng.choices(
            [1, 2, 3, 4, 5],
            weights=[35, 30, 20, 10, 5],
        )[0]

        alpha = rng.randint(20, 105)

        draw.ellipse(
            (
                int(x - dot_size),
                int(y - dot_size),
                int(x + dot_size),
                int(y + dot_size),
            ),
            fill=_rgba(color, alpha),
        )

    # A soft cloud around the dense center.
    halo = spray.filter(
        ImageFilter.GaussianBlur(max(2, int(scale * 5)))
    )

    canvas.alpha_composite(halo)
    canvas.alpha_composite(spray)


def _draw_splatter(canvas, rng, color, w, h, progress, is_anim):
    """Irregular impact splashes and elongated paint drops."""
    scale = max(1.0, min(w, h) / 900.0)

    cx = rng.randint(int(w * 0.08), int(w * 0.92))
    cy = rng.randint(int(h * 0.08), int(h * 0.92))

    radius = rng.uniform(12, 42) * scale
    draw = ImageDraw.Draw(canvas)

    # Uneven central impact.
    vertices = []
    for i in range(18):
        angle = math.tau * i / 18
        r = radius * rng.uniform(0.45, 1.25)
        vertices.append(
            (
                int(cx + math.cos(angle) * r),
                int(cy + math.sin(angle) * r * 0.75),
            )
        )

    draw.polygon(
        vertices,
        fill=_rgba(color, rng.randint(145, 225)),
    )

    # Long irregular splashes.
    for _ in range(rng.randint(9, 22)):
        angle = rng.uniform(0, math.tau)
        distance = rng.uniform(0.7, 2.8) * radius

        x = cx + math.cos(angle) * distance
        y = cy + math.sin(angle) * distance

        length = rng.uniform(3, 18) * scale
        width = rng.uniform(1, 4) * scale

        ex = x + math.cos(angle) * length
        ey = y + math.sin(angle) * length

        draw.line(
            (int(x), int(y), int(ex), int(ey)),
            fill=_rgba(color, rng.randint(100, 220)),
            width=max(1, int(width)),
        )

        r = rng.uniform(1, 4) * scale
        draw.ellipse(
            (
                int(ex-r),
                int(ey-r),
                int(ex+r),
                int(ey+r),
            ),
            fill=_rgba(color, rng.randint(100, 220)),
        )

    # Gravity-driven drips.
    for _ in range(rng.randint(2, 6)):
        x = cx + rng.uniform(-radius, radius)
        y = cy + radius * 0.3
        drip_length = rng.uniform(15, 75) * scale

        draw.line(
            (
                int(x),
                int(y),
                int(x + rng.uniform(-3, 3) * scale),
                int(y + drip_length),
            ),
            fill=_rgba(color, rng.randint(110, 210)),
            width=max(1, int(rng.uniform(2, 5) * scale)),
        )


def _draw_dry_brush(canvas, rng, color, w, h, progress, is_anim):
    """Ragged dry-brush streaks with broken pigment coverage."""
    scale = max(1.0, min(w, h) / 900.0)

    x1 = rng.randint(0, w)
    y1 = rng.randint(0, h)
    x2 = x1 + rng.randint(-int(w * 0.35), int(w * 0.35))
    y2 = y1 + rng.randint(-int(h * 0.12), int(h * 0.12))

    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy) or 1.0

    nx = -dy / length
    ny = dx / length

    draw = ImageDraw.Draw(canvas)

    fibers = rng.randint(28, 65)

    for i in range(fibers):
        offset = rng.uniform(-18, 18) * scale
        start_t = rng.uniform(0, 0.20)
        end_t = rng.uniform(0.65, 1.0)

        sx = x1 + dx * start_t + nx * offset
        sy = y1 + dy * start_t + ny * offset
        ex = x1 + dx * end_t + nx * offset * rng.uniform(0.65, 1.2)
        ey = y1 + dy * end_t + ny * offset * rng.uniform(0.65, 1.2)

        draw.line(
            (int(sx), int(sy), int(ex), int(ey)),
            fill=_rgba(color, rng.randint(35, 150)),
            width=max(1, int(rng.uniform(1, 4) * scale)),
        )


def _draw_drips(canvas, rng, color, w, h, progress, is_anim):
    """A few thick gravity-driven paint runs."""
    scale = max(1.0, min(w, h) / 900.0)
    draw = ImageDraw.Draw(canvas)

    for _ in range(rng.randint(2, 5)):
        x = rng.randint(0, w)
        y = rng.randint(0, int(h * 0.8))

        length = rng.uniform(20, 95) * scale
        width = rng.uniform(2, 7) * scale

        end_x = x + rng.uniform(-4, 4) * scale
        end_y = y + length

        draw.line(
            (x, y, int(end_x), int(end_y)),
            fill=_rgba(color, rng.randint(115, 205)),
            width=max(1, int(width)),
        )

        r = max(1, int(width * 0.65))
        draw.ellipse(
            (
                int(end_x-r),
                int(end_y-r),
                int(end_x+r),
                int(end_y+r),
            ),
            fill=_rgba(color, rng.randint(120, 210)),
        )


def draw_paint_and_spray(
    w,
    h,
    rng,
    colors,
    progress=0.5,
    is_anim=False,
):
    """
    Slot 1: ART.

    Transparent multi-layer street-art overlay.
    Supports user palette, deterministic random seed,
    static generation and animated progress.
    """

    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    palette = [
        tuple(max(0, min(255, int(v))) for v in c[:3])
        for c in colors
        if isinstance(c, (tuple, list)) and len(c) >= 3
    ]

    if not palette:
        palette = [(245, 245, 245)]

    # Each animation frame uses the same composition seed
    # supplied by generator.py. Progress controls reveal.
    if is_anim:
        reveal = _smooth(progress)
    else:
        reveal = 1.0

    effects = [
        "calligraphy",
        "spray",
        "splatter",
        "dry_brush",
        "drips",
    ]

    rng.shuffle(effects)

    visible_count = max(
        1,
        min(
            len(effects),
            int(math.ceil(reveal * len(effects))),
        ),
    )

    effects = effects[:visible_count]

    for index, effect in enumerate(effects):
        color = palette[index % len(palette)]

        if effect == "calligraphy":
            _draw_calligraphy(
                image, rng, color, w, h, progress, is_anim
            )

        elif effect == "spray":
            _draw_spray(
                image, rng, color, w, h, progress, is_anim
            )

        elif effect == "splatter":
            _draw_splatter(
                image, rng, color, w, h, progress, is_anim
            )

        elif effect == "dry_brush":
            _draw_dry_brush(
                image, rng, color, w, h, progress, is_anim
            )

        elif effect == "drips":
            _draw_drips(
                image, rng, color, w, h, progress, is_anim
            )

    return image
