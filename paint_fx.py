
import math
import random

from PIL import Image, ImageDraw, ImageFilter


def _rgba(color, alpha=255):
    return (
        int(color[0]),
        int(color[1]),
        int(color[2]),
        max(0, min(255, int(alpha)))
    )


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(
        int(a[i] * (1-t) + b[i] * t)
        for i in range(3)
    )


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3-2*t)


def _curve(points, steps=90):
    if len(points) < 2:
        return points

    extended = [points[0]] + list(points) + [points[-1]]
    result = []

    for i in range(1, len(extended)-2):
        p0, p1 = extended[i], extended[i+1]
        p_before, p_after = extended[i-1], extended[i+2]

        count = max(4, steps // (len(points)-1))

        for j in range(count):
            t = j/count
            t2 = t*t
            t3 = t2*t

            x = 0.5 * (
                2*p0[0]
                + (-p_before[0]+p1[0])*t
                + (2*p_before[0]-5*p0[0]+4*p1[0]-p1[0])*t2
                + (-p_before[0]+3*p0[0]-3*p1[0]+p1[0])*t3
            )

            y = 0.5 * (
                2*p0[1]
                + (-p_before[1]+p1[1])*t
                + (2*p_before[1]-5*p0[1]+4*p1[1]-p1[1])*t2
                + (-p_before[1]+3*p0[1]-3*p1[1]+p1[1])*t3
            )

            result.append((int(x), int(y)))

    result.append(tuple(map(int, points[-1])))
    return result


def _stroke_mask(size, points, width_start, width_end=None):
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)

    if len(points) < 2:
        return mask

    if width_end is None:
        width_end = width_start

    total = len(points)-1

    for i in range(total):
        t = i/total
        width = max(
            1,
            int(width_start*(1-t) + width_end*t)
        )

        draw.line(
            [points[i], points[i+1]],
            fill=255,
            width=width
        )

        x, y = points[i]
        r = max(1, width//2)

        draw.ellipse(
            (x-r, y-r, x+r, y+r),
            fill=255
        )

    x, y = points[-1]
    r = max(1, width_end//2)

    draw.ellipse(
        (x-r, y-r, x+r, y+r),
        fill=255
    )

    return mask


def _paint_mask(canvas, mask, color, alpha=255):
    layer = Image.new(
        "RGBA",
        canvas.size,
        _rgba(color, alpha)
    )

    transparent = Image.new(
        "RGBA",
        canvas.size,
        (0, 0, 0, 0)
    )

    canvas.alpha_composite(
        Image.composite(layer, transparent, mask)
    )


def _draw_calligraphy(canvas, rng, color, scale):
    w, h = canvas.size

    cx = rng.randint(int(w*.12), int(w*.88))
    cy = rng.randint(int(h*.12), int(h*.88))

    length = rng.uniform(.22, .48)*min(w, h)
    angle = rng.uniform(-1.0, 1.0)

    start = (
        cx-math.cos(angle)*length*.5,
        cy-math.sin(angle)*length*.5
    )

    end = (
        cx+math.cos(angle)*length*.5,
        cy+math.sin(angle)*length*.5
    )

    bend = rng.uniform(-.35, .35)*length

    controls = [
        start,
        (cx-length*.18, cy+bend*.25),
        (cx+length*.16, cy-bend*.35),
        end
    ]

    points = _curve(controls, 100)

    width = max(4, int(scale*rng.uniform(14, 34)))

    mask = _stroke_mask(
        canvas.size,
        points,
        width,
        max(2, int(width*.12))
    )

    # Тень под толстым мазком.
    shadow_mask = Image.new("L", canvas.size, 0)
    shadow_mask.paste(mask, (int(scale*4), int(scale*5)))

    _paint_mask(
        canvas,
        shadow_mask,
        (0, 0, 0),
        75
    )

    _paint_mask(
        canvas,
        mask,
        color,
        rng.randint(195, 245)
    )

    # Светлая кромка.
    if rng.random() < .75:
        highlight = _mix(color, (255, 255, 255), .48)

        thin = _stroke_mask(
            canvas.size,
            points[::3],
            max(1, width//9),
            1
        )

        _paint_mask(canvas, thin, highlight, 135)


def _draw_spray(canvas, rng, color, scale):
    w, h = canvas.size

    cx = rng.randint(int(w*.08), int(w*.92))
    cy = rng.randint(int(h*.08), int(h*.92))

    rx = rng.uniform(.035, .12)*w
    ry = rng.uniform(.018, .075)*h

    spray = Image.new(
        "RGBA",
        canvas.size,
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(spray)

    count = int(450*scale)

    # Мелкие частицы вокруг пятна.
    for _ in range(count):
        angle = rng.uniform(0, math.tau)
        distance = rng.random()**.48

        x = cx+math.cos(angle)*rx*distance
        y = cy+math.sin(angle)*ry*distance

        size = rng.choices(
            [1, 2, 3, 4, 5],
            weights=[40, 28, 18, 10, 4]
        )[0]

        alpha = rng.randint(20, 125)

        draw.ellipse(
            (
                int(x-size),
                int(y-size),
                int(x+size),
                int(y+size)
            ),
            fill=_rgba(color, alpha)
        )

    # Мягкое облако аэрозоля.
    halo = spray.filter(
        ImageFilter.GaussianBlur(max(2, int(scale*7)))
    )

    canvas.alpha_composite(halo)
    canvas.alpha_composite(spray)

    # Несколько более крупных капель в центре.
    draw = ImageDraw.Draw(canvas)

    for _ in range(35):
        x = rng.gauss(cx, rx*.35)
        y = rng.gauss(cy, ry*.35)
        r = rng.uniform(1, 4)*scale

        draw.ellipse(
            (
                int(x-r),
                int(y-r),
                int(x+r),
                int(y+r)
            ),
            fill=_rgba(color, rng.randint(100, 220))
        )


def _draw_splatter(canvas, rng, color, scale):
    w, h = canvas.size

    cx = rng.randint(int(w*.08), int(w*.92))
    cy = rng.randint(int(h*.08), int(h*.92))

    radius = rng.uniform(15, 48)*scale
    draw = ImageDraw.Draw(canvas)

    vertices = []

    for i in range(24):
        angle = math.tau*i/24
        r = radius*rng.uniform(.45, 1.3)

        vertices.append((
            int(cx+math.cos(angle)*r),
            int(cy+math.sin(angle)*r*.75)
        ))

    draw.polygon(
        vertices,
        fill=_rgba(color, rng.randint(145, 225))
    )

    # Лучи и разлетающиеся капли.
    for _ in range(rng.randint(15, 32)):
        angle = rng.uniform(0, math.tau)
        distance = rng.uniform(.7, 3.2)*radius

        x = cx+math.cos(angle)*distance
        y = cy+math.sin(angle)*distance

        length = rng.uniform(3, 22)*scale

        ex = x+math.cos(angle)*length
        ey = y+math.sin(angle)*length

        draw.line(
            (int(x), int(y), int(ex), int(ey)),
            fill=_rgba(color, rng.randint(90, 225)),
            width=max(1, int(rng.uniform(1, 4)*scale))
        )

        r = rng.uniform(1, 4)*scale

        draw.ellipse(
            (
                int(ex-r),
                int(ey-r),
                int(ex+r),
                int(ey+r)
            ),
            fill=_rgba(color, rng.randint(100, 225))
        )

    # Длинные капли вниз.
    for _ in range(rng.randint(2, 7)):
        x = cx+rng.uniform(-radius, radius)
        y = cy+radius*.3
        length = rng.uniform(15, 80)*scale

        draw.line(
            (
                int(x),
                int(y),
                int(x+rng.uniform(-3, 3)*scale),
                int(y+length)
            ),
            fill=_rgba(color, rng.randint(110, 210)),
            width=max(1, int(rng.uniform(2, 5)*scale))
        )


def _draw_dry_brush(canvas, rng, color, scale):
    w, h = canvas.size

    x1 = rng.randint(0, w)
    y1 = rng.randint(0, h)

    x2 = x1+rng.randint(-int(w*.35), int(w*.35))
    y2 = y1+rng.randint(-int(h*.12), int(h*.12))

    dx = x2-x1
    dy = y2-y1

    length = math.hypot(dx, dy) or 1

    nx = -dy/length
    ny = dx/length

    draw = ImageDraw.Draw(canvas)

    fibers = rng.randint(35, 75)

    for _ in range(fibers):
        offset = rng.uniform(-22, 22)*scale

        start_t = rng.uniform(0, .2)
        end_t = rng.uniform(.65, 1)

        sx = x1+dx*start_t+nx*offset
        sy = y1+dy*start_t+ny*offset

        ex = x1+dx*end_t+nx*offset*rng.uniform(.65, 1.2)
        ey = y1+dy*end_t+ny*offset*rng.uniform(.65, 1.2)

        draw.line(
            (int(sx), int(sy), int(ex), int(ey)),
            fill=_rgba(color, rng.randint(35, 155)),
            width=max(1, int(rng.uniform(1, 4)*scale))
        )


def _draw_drips(canvas, rng, color, scale):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)

    for _ in range(rng.randint(3, 7)):
        x = rng.randint(0, w)
        y = rng.randint(0, int(h*.78))

        length = rng.uniform(20, 115)*scale
        width = max(2, int(rng.uniform(2, 8)*scale))

        end_x = x+rng.uniform(-5, 5)*scale
        end_y = y+length

        alpha = rng.randint(120, 220)

        draw.line(
            (x, y, int(end_x), int(end_y)),
            fill=_rgba(color, alpha),
            width=width
        )

        r = max(2, int(width*.7))

        draw.ellipse(
            (
                int(end_x-r),
                int(end_y-r),
                int(end_x+r),
                int(end_y+r)
            ),
            fill=_rgba(color, alpha)
        )


def _draw_roller(canvas, rng, color, scale):
    w, h = canvas.size

    x = rng.randint(int(w*.05), int(w*.65))
    y = rng.randint(int(h*.1), int(h*.85))

    length = rng.uniform(.18, .42)*min(w, h)
    angle = rng.uniform(-.8, .8)

    dx = math.cos(angle)*length
    dy = math.sin(angle)*length

    width = max(5, int(rng.uniform(12, 30)*scale))

    points = [
        (int(x), int(y)),
        (int(x+dx*.5), int(y+dy*.5)),
        (int(x+dx), int(y+dy))
    ]

    mask = _stroke_mask(
        canvas.size,
        points,
        width,
        max(2, width//3)
    )

    # Неровные края валика.
    rough = Image.new("L", canvas.size, 0)
    rough_draw = ImageDraw.Draw(rough)

    rough_draw.bitmap((0, 0), mask)

    for _ in range(100):
        px = rng.randint(max(0, x-int(length)), min(w-1, x+int(length)))
        py = rng.randint(max(0, y-int(length)), min(h-1, y+int(length)))

        if rng.random() < .5:
            rough_draw.ellipse(
                (px-2, py-2, px+2, py+2),
                fill=0
            )

    _paint_mask(
        canvas,
        rough,
        color,
        rng.randint(155, 220)
    )


def draw_paint_and_spray(
    w,
    h,
    rng,
    colors,
    progress=0.5,
    is_anim=False
):
    """
    Slot 1: ART.

    Street art, aerosol, paint splashes,
    calligraphy, dry brush, roller marks and drips.
    Transparent RGBA overlay.
    """

    w = max(1, int(w))
    h = max(1, int(h))

    image = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    palette = []

    for color in colors or []:
        try:
            palette.append(tuple(
                max(0, min(255, int(v)))
                for v in color[:3]
            ))
        except (TypeError, ValueError):
            pass

    if not palette:
        palette = [(245, 245, 245)]

    scale = max(1.0, min(w, h)/900.0)

    effects = [
        "calligraphy",
        "spray",
        "splatter",
        "dry_brush",
        "drips",
        "roller"
    ]

    rng.shuffle(effects)

    # Случайно выбираем несколько разных типов краски.
    count = rng.randint(3, 6)
    effects = effects[:count]

    for index, effect in enumerate(effects):
        color = palette[index % len(palette)]

        if effect == "calligraphy":
            _draw_calligraphy(
                image, rng, color, scale
            )

        elif effect == "spray":
            _draw_spray(
                image, rng, color, scale
            )

        elif effect == "splatter":
            _draw_splatter(
                image, rng, color, scale
            )

        elif effect == "dry_brush":
            _draw_dry_brush(
                image, rng, color, scale
            )

        elif effect == "drips":
            _draw_drips(
                image, rng, color, scale
            )

        elif effect == "roller":
            _draw_roller(
                image, rng, color, scale
            )

    # Плавное появление готовой композиции при анимации.
    reveal = _smooth(progress) if is_anim else 1.0

    if reveal < 1.0:
        alpha = image.getchannel("A")
        alpha = alpha.point(
            lambda a: int(a*reveal)
        )
        image.putalpha(alpha)

    return image
