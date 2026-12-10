
import random
import math
from PIL import Image, ImageDraw, ImageFont


KATAKANA = list(
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿ"
    "ﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉ"
    "ﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓ"
    "ﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ@#$%&*+="
)

FORMULAS = [
    "x² + y² = r²",
    "√(a² + b²)",
    "E = mc²",
    "Δx / Δt",
    "∫ f(x) dx",
    "sin(α) + cos(β)",
    "lim x → 0",
    "π ≈ 3.14159",
    "f'(x) = 2x",
    "∞ ≠ 0",
    "01010101",
    "SYSTEM ONLINE",
    "ACCESS GRANTED",
    "DATA STREAM",
]


def _font(size):
    size = max(18, int(size))

    fonts = [
        "msgothic.ttc",
        "YuGothM.ttc",
        "consolab.ttf",
        "arialbd.ttf",
        "courbd.ttf",
    ]

    for name in fonts:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass

    return ImageFont.load_default()


def _color(colors, index=0):
    if not colors:
        return (0, 255, 100)

    c = colors[index % len(colors)]
    return tuple(max(0, min(255, int(v))) for v in c[:3])


def _bright(color, amount=150):
    return tuple(min(255, int(v + (255 - v) * amount / 255)) for v in color)


def _draw_rain(draw, w, h, rng, colors, progress, is_anim):
    cell = max(34, min(w, h) // 25)
    font = _font(int(cell * 1.05))

    columns = w // cell + 2
    rows = h // cell + 2

    for col in range(columns):
        seed = rng.randint(0, 999999)
        local = random.Random(seed + col * 7919)

        x = col * cell
        speed = local.uniform(0.55, 1.5)
        tail = local.randint(max(5, rows // 4), max(8, rows))
        start = local.uniform(-rows, rows * 1.5)

        movement = progress * rows * 2.2 * speed if is_anim else 0
        head = (start + movement) % (rows + tail)

        base = _color(colors, col)
        bright = _bright(base)

        for row in range(rows):
            distance = (head - row) % (rows + tail)

            if distance >= tail:
                continue

            char_rng = random.Random(seed + row * 137 + col * 31)

            if is_anim:
                char_rng.seed(seed + row * 137 + col * 31 + int(progress * 18))

            char = char_rng.choice(KATAKANA)

            if distance < 1.2:
                fill = (*bright, 255)
            else:
                alpha = int(240 * (1 - distance / tail) ** 1.3)
                fill = (*base, max(25, alpha))

            y = int(row * cell)
            draw.text((x, y), char, font=font, fill=fill)


def _draw_formulas(draw, w, h, rng, colors, progress, is_anim):
    step_x = max(210, w // 4)
    step_y = max(72, h // 16)

    font = _font(max(25, int(step_y * 0.62)))

    for row, y in enumerate(range(20, h, step_y)):
        direction = 1 if row % 2 == 0 else -1

        movement = (
            progress * step_x * 1.5 * direction
            if is_anim else 0
        )

        for col, x in enumerate(range(-step_x, w + step_x, step_x)):
            local = random.Random(row * 7919 + col * 1543 + 827)

            formula = local.choice(FORMULAS)
            color = _color(colors, row + col)

            offset = int(movement) % step_x
            pos_x = x + offset

            alpha = local.randint(150, 235)

            draw.text(
                (pos_x, y),
                formula,
                font=font,
                fill=(*color, alpha),
            )


def _draw_code_field(draw, w, h, rng, colors, progress, is_anim):
    cell = max(42, min(w, h) // 20)
    font = _font(int(cell * 0.95))

    tick = int(progress * 12) if is_anim else 0

    for row, y in enumerate(range(0, h, cell)):
        for col, x in enumerate(range(0, w, cell)):
            local = random.Random(
                row * 10007 + col * 7919 + tick * 313
            )

            if local.random() > 0.20:
                continue

            char = local.choice(KATAKANA)
            color = _color(colors, row + col)

            alpha = local.randint(100, 230)

            draw.text(
                (x, y),
                char,
                font=font,
                fill=(*color, alpha),
            )


def draw_matrix_overlay(
    w,
    h,
    rng,
    colors,
    progress=0.5,
    is_anim=False
):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    progress = max(0.0, min(1.0, float(progress)))

    # Один режим на всю композицию.
    mode = rng.randint(0, 2)

    # Сохраняем исходную случайную композицию.
    seed = rng.randint(0, 99999999)
    local_rng = random.Random(seed)

    if mode == 0:
        _draw_rain(
            draw, w, h, local_rng,
            colors, progress, is_anim
        )

    elif mode == 1:
        _draw_formulas(
            draw, w, h, local_rng,
            colors, progress, is_anim
        )

    else:
        _draw_code_field(
            draw, w, h, local_rng,
            colors, progress, is_anim
        )

    return img
