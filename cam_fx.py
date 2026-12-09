import random
from PIL import Image, ImageDraw, ImageFont

def _font(sz):
    for name in ["consolab.ttf", "arialbd.ttf", "courbd.ttf"]:
        try: return ImageFont.truetype(name, max(12, sz))
        except Exception: pass
    return ImageFont.load_default()

def _draw_brackets(d, x0, y0, x1, y1, ln, lw, col):
    for cx, cy, dx, dy in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(cx, cy), (cx + dx * ln, cy)], fill=col, width=lw)
        d.line([(cx, cy), (cx, cy + dy * ln)], fill=col, width=lw)

def draw_cam_screen(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    is_vert = h > w
    style = rng.randint(0, 2)
    blink_on = (int(progress * 6) % 2 == 0) if is_anim else True

    # Красный REC по умолчанию (плюс редкие белые варианты в рандоме)
    rec_mode = rng.choices(["red_blink", "white_solid", "white_blink"], weights=[0.80, 0.10, 0.10])[0]
    ui_col = (255, 255, 255, 240)
    m = max(32, int(min(w, h) * 0.055))
    lw = max(3, min(w, h) // 240)
    f_big = _font(max(22, min(w, h) // 26))
    f_sm = _font(max(16, min(w, h) // 36))

    # Угловые рамки и центральный прицел автофокуса
    _draw_brackets(d, m, m, w - m, h - m, max(45, min(w, h) // 10), lw, ui_col)
    fw, fh = int(w * (0.28 if is_vert else 0.16)), int(h * (0.14 if is_vert else 0.18))
    _draw_brackets(d, w // 2 - fw, h // 2 - fh, w // 2 + fw, h // 2 + fh, max(24, fw // 3), max(2, lw - 1), ui_col)
    cr = max(12, min(w, h) // 45)
    d.line([(w // 2 - cr, h // 2), (w // 2 + cr, h // 2)], fill=ui_col, width=2)
    d.line([(w // 2, h // 2 - cr), (w // 2, h // 2 + cr)], fill=ui_col, width=2)

    # Индикатор REC
    rx, ry = m + 26, m + 24
    r_dot = max(10, min(w, h) // 55)
    if rec_mode == "red_blink":
        if blink_on:
            d.ellipse([rx - r_dot, ry - r_dot, rx + r_dot, ry + r_dot], fill=(239, 35, 35, 255))
        d.text((rx + r_dot + 12, ry - r_dot - 2), "REC", font=f_big, fill=ui_col)
    elif rec_mode == "white_solid":
        d.ellipse([rx - r_dot, ry - r_dot, rx + r_dot, ry + r_dot], fill=ui_col)
        d.text((rx + r_dot + 12, ry - r_dot - 2), "REC", font=f_big, fill=ui_col)
    else:
        if blink_on:
            d.ellipse([rx - r_dot, ry - r_dot, rx + r_dot, ry + r_dot], fill=ui_col)
            d.text((rx + r_dot + 12, ry - r_dot - 2), "REC", font=f_big, fill=ui_col)

    # Батарея и плашки разрешения справа сверху
    bx1, by0 = w - m - 24, m + 16
    bx0, by1 = bx1 - 68, by0 + 30
    d.rectangle([bx0, by0, bx1, by1], outline=ui_col, width=2)
    d.rectangle([bx1, by0 + 8, bx1 + 6, by1 - 8], fill=ui_col)
    for k in range(4):
        d.rectangle([bx0 + 5 + k * 15, by0 + 5, bx0 + 16 + k * 15, by1 - 5], fill=ui_col)

    res_txt = f"{w}x{h}"
    d.text((rx - 8, ry + r_dot + 14), res_txt, font=f_sm, fill=ui_col)
    badges = ["4K", "HD", "60FPS"] if not is_vert else ["4K", "25FPS"]
    for idx, b_txt in enumerate(badges):
        bx = bx1 - (idx + 1) * 76
        d.rounded_rectangle([bx, by1 + 14, bx + 66, by1 + 44], radius=4, outline=ui_col, width=2)
        d.text((bx + 10, by1 + 17), b_txt, font=f_sm, fill=ui_col)

    # Таймкод снизу и шкала звука dB для горизонтального/профи режима
    sec_tot = progress * 15.0 if is_anim else 1.14
    tc = f"00:00:{int(sec_tot):02d}:{int((sec_tot % 1) * 24):02d}"
    d.text((w // 2 - 80, h - m - 44), tc, font=f_big, fill=ui_col)

    if not is_vert or style == 1:
        d.text((rx - 8, ry + r_dot + 56), "MNL  1/125  OPEN  3dB", font=f_sm, fill=ui_col)
        bar_x0, bar_y = w // 2 - int(w * 0.26), h - m - 88
        bars = 24
        active = int(bars * (0.55 + 0.35 * ((int(progress * 24) * 7) % 10) / 10.0)) if is_anim else 18
        for b in range(bars):
            c_bar = (239, 68, 68, 240) if b > 20 else ((245, 158, 11, 240) if b > 16 else (255, 255, 255, 235))
            if b <= active:
                d.rectangle([bar_x0 + b * 14, bar_y, bar_x0 + b * 14 + 10, bar_y + 10], fill=c_bar)
                d.rectangle([bar_x0 + b * 14, bar_y + 15, bar_x0 + b * 14 + 10, bar_y + 25], fill=c_bar)
    return img
