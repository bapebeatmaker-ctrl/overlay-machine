
import math
from PIL import Image, ImageDraw, ImageFont


def _font(size):
    for name in (
        "consolab.ttf",
        "arialbd.ttf",
        "courbd.ttf",
        "impact.ttf"
    ):
        try:
            return ImageFont.truetype(name, max(10, int(size)))
        except Exception:
            pass
    return ImageFont.load_default()


def _color(colors):
    try:
        c = colors[0]
        return tuple(
            max(0, min(255, int(v))) for v in c[:3]
        )
    except Exception:
        return (235, 240, 235)


def _corner(d, x, y, sx, sy, length, color, width):
    d.line(
        (x, y, x + sx * length, y),
        fill=color,
        width=width
    )
    d.line(
        (x, y, x, y + sy * length),
        fill=color,
        width=width
    )


def _brackets(d, x0, y0, x1, y1, length, color, width):
    _corner(d, x0, y0, 1, 1, length, color, width)
    _corner(d, x1, y0, -1, 1, length, color, width)
    _corner(d, x0, y1, 1, -1, length, color, width)
    _corner(d, x1, y1, -1, -1, length, color, width)


def _text(d, xy, value, font, color, shadow=True):
    x, y = xy

    if shadow:
        d.text(
            (x + 1, y + 2),
            value,
            font=font,
            fill=(0, 0, 0, 170)
        )

    d.text(
        (x, y),
        value,
        font=font,
        fill=color
    )


def _rec(d, x, y, font, blink):
    if not blink:
        return

    d.ellipse(
        (x, y, x + 17, y + 17),
        fill=(255, 35, 30, 255)
    )

    d.ellipse(
        (x + 4, y + 4, x + 13, y + 13),
        fill=(255, 115, 105, 255)
    )

    _text(
        d,
        (x + 25, y - 4),
        "REC",
        font,
        (255, 255, 255, 250)
    )


def _battery(d, x, y, width, height, level):
    white = (245, 248, 245, 240)

    d.rounded_rectangle(
        (x, y, x + width, y + height),
        radius=3,
        outline=white,
        width=2
    )

    d.rectangle(
        (x + width, y + height // 3,
         x + width + 5, y + height * 2 // 3),
        fill=white
    )

    inner = max(0, int((width - 8) * level))

    if inner:
        fill = (
            (255, 65, 45, 245)
            if level < 0.18
            else (245, 248, 245, 240)
        )

        d.rectangle(
            (x + 4, y + 4,
             x + 4 + inner, y + height - 4),
            fill=fill
        )


def _focus(d, w, h, color, pulse):
    cx = w // 2
    cy = h // 2

    fw = int(w * 0.105 * pulse)
    fh = int(h * 0.065 * pulse)

    length = max(12, min(w, h) // 22)
    width = max(2, min(w, h) // 450)

    _brackets(
        d,
        cx - fw, cy - fh,
        cx + fw, cy + fh,
        length,
        color,
        width
    )

    radius = max(8, min(w, h) // 65)

    d.line(
        (cx - radius, cy, cx + radius, cy),
        fill=color,
        width=2
    )

    d.line(
        (cx, cy - radius, cx, cy + radius),
        fill=color,
        width=2
    )

    d.ellipse(
        (cx - 3, cy - 3, cx + 3, cy + 3),
        outline=color,
        width=1
    )


def _audio_meter(d, w, h, progress):
    count = 30
    spacing = max(5, int(w * 0.008))
    bar_width = max(3, spacing - 2)

    total = count * spacing
    start = w // 2 - total // 2
    base_y = int(h * 0.88)

    for i in range(count):
        wave = (
            math.sin(i * 0.58 + progress * 18) * 0.5 + 0.5
        )

        wave2 = (
            math.sin(i * 0.21 + progress * 11) * 0.5 + 0.5
        )

        height = int(5 + (wave * 0.65 + wave2 * 0.35) * h * 0.012)

        if i >= 25:
            color = (255, 55, 45, 230)
        elif i >= 21:
            color = (255, 180, 45, 230)
        else:
            color = (245, 248, 245, 220)

        x = start + i * spacing

        d.rounded_rectangle(
            (x, base_y - height, x + bar_width, base_y),
            radius=2,
            fill=color
        )


def _timecode(d, w, h, progress, font):
    seconds = max(0.0, progress * 60.0)
    minutes = int(seconds) // 60
    secs = int(seconds) % 60
    frames = int((seconds % 1) * 24)

    value = f"{minutes:02d}:{secs:02d}:{frames:02d}"

    box = d.textbbox((0, 0), value, font=font)
    width = box[2] - box[0]

    _text(
        d,
        (w // 2 - width // 2, int(h * 0.925)),
        value,
        font,
        (255, 255, 255, 245)
    )


def _exposure_scale(d, x, y, height, progress):
    color = (245, 245, 240, 220)

    d.line(
        (x, y, x, y + height),
        fill=color,
        width=2
    )

    for i in range(9):
        yy = y + int(height * i / 8)
        length = 13 if i % 2 == 0 else 7

        d.line(
            (x - length, yy, x, yy),
            fill=color,
            width=1
        )

    marker_y = y + int(height * (0.5 + 0.22 * math.sin(progress * 6)))
    d.polygon(
        [
            (x + 3, marker_y),
            (x + 12, marker_y - 5),
            (x + 12, marker_y + 5)
        ],
        fill=(255, 190, 45, 245)
    )


def _settings(d, x, y, font):
    lines = [
        "MNL",
        "1/125",
        "F2.8",
        "ISO 400"
    ]

    current_x = x

    for value in lines:
        _text(
            d,
            (current_x, y),
            value,
            font,
            (255, 255, 255, 225)
        )

        box = d.textbbox((0, 0), value, font=font)
        current_x += box[2] - box[0] + 15


def _badges(d, w, x, y, font, vertical):
    labels = ["4K", "25FPS"] if vertical else ["4K", "HD", "60FPS"]

    box_w = max(38, int(w * 0.052))
    box_h = max(20, int(w * 0.023))
    gap = max(5, int(w * 0.008))

    for i, label in enumerate(labels):
        bx = x - (len(labels) - i) * (box_w + gap)

        d.rounded_rectangle(
            (bx, y, bx + box_w, y + box_h),
            radius=3,
            outline=(255, 255, 255, 220),
            width=2
        )

        _text(
            d,
            (bx + 5, y + 2),
            label,
            font,
            (255, 255, 255, 245),
            shadow=False
        )


def _grid(d, w, h):
    color = (255, 255, 255, 48)

    for i in (1, 2):
        x = int(w * i / 3)
        y = int(h * i / 3)

        d.line(
            (x, int(h * 0.12), x, int(h * 0.88)),
            fill=color,
            width=1
        )

        d.line(
            (int(w * 0.08), y, int(w * 0.92), y),
            fill=color,
            width=1
        )


def draw_cam_screen(w, h, rng, colors,
                    progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    if w < 1 or h < 1:
        return img

    d = ImageDraw.Draw(img, "RGBA")

    vertical = h > w
    p = max(0.0, min(1.0, float(progress))) if is_anim else 0.5

    ui = (*_color(colors), 235)

    margin = max(18, int(min(w, h) * 0.055))
    line_width = max(2, min(w, h) // 350)

    big_font = _font(max(18, min(w, h) // 26))
    small_font = _font(max(10, min(w, h) // 52))

    # Сетка кадрирования.
    _grid(d, w, h)

    # Угловые метки видоискателя.
    _brackets(
        d,
        margin,
        margin,
        w - margin,
        h - margin,
        max(18, min(w, h) // 12),
        ui,
        line_width
    )

    # Внутренние метки безопасной зоны.
    inner = int(margin * 1.5)

    _brackets(
        d,
        inner,
        inner,
        w - inner,
        h - inner,
        max(10, min(w, h) // 35),
        (255, 255, 255, 115),
        1
    )

    # Автофокус.
    pulse = (
        1.0 + math.sin(p * math.tau) * 0.035
        if is_anim else 1.0
    )

    _focus(d, w, h, ui, pulse)

    # REC.
    blink = (
        int(p * 12) % 2 == 0
        if is_anim else True
    )

    rec_x = margin + 5
    rec_y = margin + 5

    _rec(
        d,
        rec_x,
        rec_y,
        big_font,
        blink
    )

    # Разрешение.
    _text(
        d,
        (margin + 5, rec_y + 31),
        f"{w} x {h}",
        small_font,
        (255, 255, 255, 230)
    )

    # Технические параметры.
    _settings(
        d,
        margin + 5,
        margin + 66,
        small_font
    )

    # Батарея.
    battery_x = w - margin - 75
    battery_y = margin + 7

    battery_level = (
        0.72 + 0.08 * math.sin(p * math.tau)
        if is_anim else 0.78
    )

    _battery(
        d,
        battery_x,
        battery_y,
        62,
        25,
        battery_level
    )

    _badges(
        d,
        w,
        battery_x + 62,
        battery_y + 38,
        small_font,
        vertical
    )

    # Экспозиция.
    _exposure_scale(
        d,
        w - margin - 8,
        int(h * 0.36),
        int(h * 0.25),
        p
    )

    # Таймкод и аудиометр.
    _timecode(d, w, h, p, big_font)
    _audio_meter(d, w, h, p)

    # Дополнительная нижняя информационная строка.
    footer = "STBY" if not blink else "CAM 01"

    _text(
        d,
        (margin + 5, int(h * 0.925)),
        footer,
        small_font,
        (255, 255, 255, 220)
    )

    if not vertical:
        d.line(
            (margin, h - margin - 65,
             w - margin, h - margin - 65),
            fill=(255, 255, 255, 85),
            width=1
        )

    return img
