
import math
import random
from PIL import Image, ImageDraw, ImageFont


def _font(size):
    for name in [
        "consolab.ttf",
        "arialbd.ttf",
        "courbd.ttf",
        "impact.ttf"
    ]:
        try:
            return ImageFont.truetype(name, max(12, int(size)))
        except Exception:
            pass

    return ImageFont.load_default()


def _get_ui_color(colors):
    try:
        if colors:
            c = colors[0]
            return tuple(
                max(0, min(255, int(v)))
                for v in c[:3]
            ) + (240,)
    except Exception:
        pass

    return (255, 255, 255, 240)


def _draw_corner(d, x, y, dx, dy, length, color, width):
    d.line(
        (x, y, x + dx * length, y),
        fill=color,
        width=width
    )
    d.line(
        (x, y, x, y + dy * length),
        fill=color,
        width=width
    )


def _draw_brackets(d, x0, y0, x1, y1,
                   length, width, color):

    _draw_corner(d, x0, y0, 1, 1, length, color, width)
    _draw_corner(d, x1, y0, -1, 1, length, color, width)
    _draw_corner(d, x0, y1, 1, -1, length, color, width)
    _draw_corner(d, x1, y1, -1, -1, length, color, width)


def _draw_rec(d, x, y, font, blink, color):
    radius = 12

    if blink:
        d.ellipse(
            (x - radius, y - radius,
             x + radius, y + radius),
            fill=(245, 35, 35, 255)
        )

        d.text(
            (x + 23, y - 19),
            "REC",
            font=font,
            fill=(255, 255, 255, 245)
        )


def _draw_battery(d, x, y, width, height, level):
    white = (255, 255, 255, 235)

    d.rectangle(
        (x, y, x + width, y + height),
        outline=white,
        width=2
    )

    d.rectangle(
        (x + width, y + height // 3,
         x + width + 6, y + height * 2 // 3),
        fill=white
    )

    inner_width = max(0, int((width - 8) * level))

    if inner_width:
        d.rectangle(
            (x + 4, y + 4,
             x + 4 + inner_width, y + height - 4),
            fill=white
        )


def _draw_focus(d, w, h, color, scale):
    cx = w // 2
    cy = h // 2

    fw = int(w * 0.13 * scale)
    fh = int(h * 0.075 * scale)

    length = max(18, min(fw, fh) // 2)
    width = max(2, min(w, h) // 400)

    _draw_brackets(
        d,
        cx - fw,
        cy - fh,
        cx + fw,
        cy + fh,
        length,
        width,
        color
    )

    radius = max(10, min(w, h) // 55)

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


def _draw_audio_meter(d, w, h, progress):
    center = w // 2
    y = int(h * 0.88)

    bar_count = 28
    spacing = max(7, int(w * 0.009))
    bar_width = max(4, spacing - 3)

    total_width = bar_count * spacing
    start_x = center - total_width // 2

    movement = int(progress * 24)

    for i in range(bar_count):
        wave = (
            math.sin((i + movement) * 0.65) * 0.5 + 0.5
        )

        height = int(5 + wave * 15)

        if i > 23:
            color = (245, 45, 45, 230)
        elif i > 18:
            color = (255, 170, 35, 230)
        else:
            color = (255, 255, 255, 225)

        x = start_x + i * spacing

        d.rounded_rectangle(
            (x, y - height, x + bar_width, y),
            radius=2,
            fill=color
        )


def _draw_timecode(d, w, h, progress, font):
    seconds = max(0.0, progress * 60.0)
    minutes = int(seconds) // 60
    secs = int(seconds) % 60
    frames = int((seconds % 1) * 24)

    txt = f"{minutes:02d}:{secs:02d}:{frames:02d}"

    box = d.textbbox((0, 0), txt, font=font)
    text_width = box[2] - box[0]

    d.text(
        (w // 2 - text_width // 2, int(h * 0.925)),
        txt,
        font=font,
        fill=(255, 255, 255, 245)
    )


def _draw_camera_settings(d, x, y, font):
    text = "MNL  1/125  F2.8  ISO 400"

    d.text(
        (x, y),
        text,
        font=font,
        fill=(255, 255, 255, 225)
    )


def _draw_resolution_badges(d, w, x, y, font, vertical):
    labels = ["4K", "25FPS"] if vertical else ["4K", "HD", "60FPS"]

    box_width = max(52, int(w * 0.055))
    box_height = max(24, int(w * 0.026))
    gap = max(8, int(w * 0.012))

    for i, label in enumerate(labels):
        bx = x - (len(labels) - i) * (box_width + gap)

        d.rounded_rectangle(
            (bx, y, bx + box_width, y + box_height),
            radius=4,
            outline=(255, 255, 255, 225),
            width=2
        )

        d.text(
            (bx + 7, y + 3),
            label,
            font=font,
            fill=(255, 255, 255, 240)
        )


def draw_cam_screen(w, h, rng, colors,
                    progress=0.5, is_anim=False):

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

    ui_color = _get_ui_color(colors)

    margin = max(24, int(min(w, h) * 0.055))
    line_width = max(2, min(w, h) // 300)

    big_font = _font(max(22, min(w, h) // 25))
    small_font = _font(max(13, min(w, h) // 48))

    # Основные угловые метки камеры.
    _draw_brackets(
        d,
        margin,
        margin,
        w - margin,
        h - margin,
        max(30, min(w, h) // 11),
        line_width,
        ui_color
    )

    # Центральная зона автофокуса.
    _draw_focus(
        d,
        w,
        h,
        ui_color,
        1.0 + math.sin(p * math.pi * 2) * 0.025
        if is_anim else 1.0
    )

    # Индикатор REC — красный, мигающий.
    blink = (
        int(p * 12) % 2 == 0
        if is_anim else True
    )

    rec_x = margin + 22
    rec_y = margin + 25

    _draw_rec(
        d,
        rec_x,
        rec_y,
        big_font,
        blink,
        ui_color
    )

    # Разрешение и технические данные.
    d.text(
        (margin + 8, rec_y + 29),
        f"{w} x {h}",
        font=small_font,
        fill=ui_color
    )

    battery_x = w - margin - 78
    battery_y = margin + 10

    battery_level = (
        0.72 + 0.08 * math.sin(p * math.pi * 2)
        if is_anim else 0.82
    )

    _draw_battery(
        d,
        battery_x,
        battery_y,
        65,
        27,
        battery_level
    )

    _draw_resolution_badges(
        d,
        w,
        battery_x + 65,
        battery_y + 40,
        small_font,
        vertical
    )

    # Настройки камеры.
    _draw_camera_settings(
        d,
        margin + 8,
        margin + 75,
        small_font
    )

    # Таймкод.
    _draw_timecode(
        d,
        w,
        h,
        p,
        big_font
    )

    # Индикатор уровня звука.
    _draw_audio_meter(
        d,
        w,
        h,
        p
    )

    # Дополнительная рамка автоэкспозиции.
    if not vertical:
        d.line(
            (margin, h - margin - 65,
             w - margin, h - margin - 65),
            fill=(255, 255, 255, 85),
            width=1
        )

    return img
