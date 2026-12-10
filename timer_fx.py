
import math
import random
from PIL import Image, ImageDraw, ImageFont


def _font(size):
    for name in [
        "consolab.ttf",
        "courbd.ttf",
        "arialbd.ttf",
        "impact.ttf",
    ]:
        try:
            return ImageFont.truetype(name, max(12, int(size)))
        except Exception:
            pass
    return ImageFont.load_default()


def _color(colors, index=0):
    try:
        c = colors[index % len(colors)]
        return tuple(max(0, min(255, int(v))) for v in c[:3])
    except Exception:
        return (235, 235, 235)


def _contrast(color):
    if sum(color) < 390:
        return (255, 255, 255)
    return (18, 20, 24)


def _mix(a, b, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(
        int(a[i] * (1.0 - amount) + b[i] * amount)
        for i in range(3)
    )


def _timer_text(seconds):
    seconds = max(0.0, seconds)
    minutes = int(seconds) // 60
    secs = int(seconds) % 60
    hundredths = int((seconds - int(seconds)) * 100)
    return f"{minutes:02d}:{secs:02d}.{hundredths:02d}"


def _draw_digital(img, cx, cy, width, height,
                  value, accent, text_color, warning):

    d = ImageDraw.Draw(img, "RGBA")

    x0 = int(cx - width / 2)
    y0 = int(cy - height / 2)
    x1 = x0 + width
    y1 = y0 + height

    radius = max(8, height // 5)

    d.rounded_rectangle(
        (x0 + 5, y0 + 7, x1 + 5, y1 + 7),
        radius=radius,
        fill=(0, 0, 0, 100)
    )

    d.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=radius,
        fill=(*accent, 225),
        outline=(255, 255, 255, 210),
        width=max(2, height // 35)
    )

    inner = max(4, height // 12)

    d.rounded_rectangle(
        (x0 + inner, y0 + inner, x1 - inner, y1 - inner),
        radius=max(4, radius - inner),
        outline=(255, 255, 255, 65),
        width=2
    )

    font = _font(height * 0.48)
    txt = _timer_text(value)

    box = d.textbbox((0, 0), txt, font=font)
    tw = box[2] - box[0]
    th = box[3] - box[1]

    while tw > width * 0.88 and height > 30:
        font = _font(height * 0.40)
        box = d.textbbox((0, 0), txt, font=font)
        tw = box[2] - box[0]
        th = box[3] - box[1]
        break

    tx = cx - tw / 2
    ty = cy - th / 2 - box[1]

    d.text(
        (int(tx + 2), int(ty + 3)),
        txt,
        font=font,
        fill=(0, 0, 0, 100)
    )

    d.text(
        (int(tx), int(ty)),
        txt,
        font=font,
        fill=(*text_color, 255)
    )

    if warning:
        d.rounded_rectangle(
            (x0, y1 + 7, x1, y1 + 12),
            radius=3,
            fill=(255, 65, 45, 230)
        )


def _draw_analog(img, cx, cy, radius,
                 value, total, accent, hand_color, warning):

    d = ImageDraw.Draw(img, "RGBA")

    d.ellipse(
        (cx - radius + 5, cy - radius + 8,
         cx + radius + 5, cy + radius + 8),
        fill=(0, 0, 0, 85)
    )

    d.ellipse(
        (cx - radius, cy - radius,
         cx + radius, cy + radius),
        fill=(*accent, 225),
        outline=(255, 255, 255, 230),
        width=max(3, radius // 20)
    )

    inner = int(radius * 0.88)

    d.ellipse(
        (cx - inner, cy - inner,
         cx + inner, cy + inner),
        outline=(255, 255, 255, 70),
        width=2
    )

    for k in range(60):
        angle = math.radians(k * 6 - 90)

        if k % 5 == 0:
            r0 = radius * 0.72
            r1 = radius * 0.88
            width = max(2, radius // 35)
        else:
            r0 = radius * 0.80
            r1 = radius * 0.86
            width = max(1, radius // 65)

        p0 = (
            int(cx + math.cos(angle) * r0),
            int(cy + math.sin(angle) * r0)
        )
        p1 = (
            int(cx + math.cos(angle) * r1),
            int(cy + math.sin(angle) * r1)
        )

        d.line(
            (p0, p1),
            fill=(255, 255, 255, 220),
            width=width
        )

    fraction = max(0.0, min(1.0, value / max(0.01, total)))

    start_angle = -90
    end_angle = start_angle + fraction * 360

    d.arc(
        (cx - radius * 0.62, cy - radius * 0.62,
         cx + radius * 0.62, cy + radius * 0.62),
        start=start_angle,
        end=end_angle,
        fill=(255, 255, 255, 220),
        width=max(3, radius // 16)
    )

    angle = math.radians(end_angle)

    hand_end = (
        int(cx + math.cos(angle) * radius * 0.67),
        int(cy + math.sin(angle) * radius * 0.67)
    )

    d.line(
        (cx, cy, hand_end[0], hand_end[1]),
        fill=(*hand_color, 255),
        width=max(4, radius // 18)
    )

    d.ellipse(
        (cx - radius * 0.08, cy - radius * 0.08,
         cx + radius * 0.08, cy + radius * 0.08),
        fill=(255, 255, 255, 255)
    )

    if warning:
        d.arc(
            (cx - radius - 5, cy - radius - 5,
             cx + radius + 5, cy + radius + 5),
            start=-90,
            end=270,
            fill=(255, 65, 45, 220),
            width=max(3, radius // 18)
        )


def _draw_progress_bar(img, cx, cy, width, height,
                       fraction, accent, warning):

    d = ImageDraw.Draw(img, "RGBA")

    x0 = int(cx - width / 2)
    y0 = int(cy - height / 2)
    x1 = x0 + width
    y1 = y0 + height

    d.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=height // 2,
        fill=(20, 20, 20, 190),
        outline=(255, 255, 255, 180),
        width=2
    )

    fill_width = int((width - 8) * fraction)

    if fill_width > 0:
        fill_color = (255, 65, 45) if warning else accent

        d.rounded_rectangle(
            (x0 + 4, y0 + 4,
             x0 + 4 + fill_width, y1 - 4),
            radius=max(2, height // 2),
            fill=(*fill_color, 255)
        )


def draw_timer_overlay(w, h, rng, colors,
                       progress=0.5, is_anim=False):

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    if w < 1 or h < 1:
        return img

    p = max(0.0, min(1.0, float(progress))) if is_anim else 0.42

    total = float(rng.choice([5, 10, 15, 30, 45, 60]))

    # Один и тот же выбранный тип и расположение
    # сохраняются при одинаковом начальном seed.
    count = rng.choice([1, 1, 1, 2, 3])

    if count == 1:
        positions = [(0.5, 0.5)]
    elif count == 2:
        positions = [(0.30, 0.38), (0.70, 0.64)]
    else:
        positions = [
            (0.50, 0.22),
            (0.30, 0.52),
            (0.70, 0.78)
        ]

    for i in range(count):
        cx = int(w * positions[i][0])
        cy = int(h * positions[i][1])

        accent = _color(colors, i)
        text_color = _contrast(accent)

        style = rng.choice(["digital", "analog", "bar"])

        # Чередование прямого и обратного отсчёта.
        countdown = (i % 2 == 1) if count > 1 else (rng.random() > 0.5)

        elapsed = p * total
        remaining = max(0.0, total - elapsed)

        if countdown:
            value = remaining
            fraction = remaining / total
        else:
            value = elapsed
            fraction = elapsed / total

        warning = countdown and remaining <= total * 0.20

        if style == "digital":
            box_w = int(w * (0.66 if count == 1 else 0.43))
            box_h = max(48, int(box_w * 0.30))

            _draw_digital(
                img,
                cx,
                cy,
                box_w,
                box_h,
                value,
                accent,
                text_color,
                warning
            )

        elif style == "analog":
            radius = int(min(w, h) * (0.22 if count == 1 else 0.14))

            _draw_analog(
                img,
                cx,
                cy,
                radius,
                value,
                total,
                accent,
                text_color,
                warning
            )

        else:
            bar_w = int(w * (0.70 if count == 1 else 0.42))
            bar_h = max(12, int(h * 0.018))

            _draw_progress_bar(
                img,
                cx,
                cy,
                bar_w,
                bar_h,
                fraction,
                accent,
                warning
            )

            font = _font(max(18, int(bar_h * 2.2)))
            d = ImageDraw.Draw(img, "RGBA")
            txt = _timer_text(value)

            bb = d.textbbox((0, 0), txt, font=font)
            tw = bb[2] - bb[0]

            d.text(
                (cx - tw // 2, cy - bar_h * 2.5),
                txt,
                font=font,
                fill=(*text_color, 255)
            )

    return img
