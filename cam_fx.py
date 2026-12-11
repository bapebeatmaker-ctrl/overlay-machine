import random
from PIL import Image, ImageDraw, ImageFont

def _font(sz):
    for name in ["consolab.ttf", "courbd.ttf", "arialbd.ttf"]:
        try: return ImageFont.truetype(name, max(16, sz))
        except Exception: pass
    return ImageFont.load_default()

def draw_cam_screen(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    main_c = (*rng.choice(colors), 235)
    sub_c = (*rng.choice(colors), 185)
    mode = rng.randint(0, 3)  # 0=DSLR/Cinema, 1=Camcorder VHS, 2=Action Cam, 3=Focus Grid
    lw = max(3, min(w, h) // 240)
    mx, my = int(w * 0.06), int(h * 0.05)
    cl = max(36, min(w, h) // 13)
    f_big = _font(max(24, min(w, h) // 26))
    f_sm = _font(max(18, min(w, h) // 36))
    blink = (int(progress * 6) % 2 == 0) if is_anim else True

    # 1. Угловые рамки видоискателя (Corner Brackets)
    for x0, y0, dx, dy in [(mx, my, 1, 1), (w - mx, my, -1, 1), (mx, h - my, 1, -1), (w - mx, h - my, -1, -1)]:
        draw.line([(x0, y0), (x0 + cl * dx, y0)], fill=main_c, width=lw + 1)
        draw.line([(x0, y0), (x0, y0 + cl * dy)], fill=main_c, width=lw + 1)

    # 2. Красная мигающая индикация REC
    rx, ry = mx + int(cl * 0.45), my + int(cl * 0.45)
    rr = max(10, min(w, h) // 65)
    if blink:
        draw.ellipse([rx, ry, rx + rr * 2, ry + rr * 2], fill=(239, 35, 45, 250))
    draw.text((rx + rr * 3, ry - 4), "REC", font=f_big, fill=main_c)

    # 3. Индикатор заряда батареи в правом верхнем углу
    bw, bh = max(54, min(w, h) // 14), max(26, min(w, h) // 28)
    bx, by = w - mx - bw - int(cl * 0.45), ry
    draw.rectangle([bx, by, bx + bw, by + bh], outline=main_c, width=lw)
    draw.rectangle([bx + bw, by + bh // 4, bx + bw + lw * 2, by + bh * 3 // 4], fill=main_c)
    bars = 3 if not is_anim else (3 - int(progress * 2) % 2)
    for b in range(bars):
        pad = lw * 2 + b * ((bw - lw * 3) // 3)
        draw.rectangle([bx + pad, by + lw * 2, bx + pad + (bw - lw * 5) // 3, by + bh - lw * 2], fill=main_c)

    # 4. Центральное перекрестие / рамка автофокуса
    cx, cy = w // 2, h // 2
    if mode in (0, 3):
        cr = max(24, min(w, h) // 22)
        draw.line([(cx - cr, cy), (cx + cr, cy)], fill=sub_c, width=lw)
        draw.line([(cx, cy - cr), (cx, cy + cr)], fill=sub_c, width=lw)
        if mode == 3:
            fx, fy = int(w * 0.22), int(h * 0.16)
            for x0, y0, dx, dy in [(cx - fx, cy - fy, 1, 1), (cx + fx, cy - fy, -1, 1), (cx - fx, cy + fy, 1, -1), (cx + fx, cy + fy, -1, -1)]:
                draw.line([(x0, y0), (x0 + cl // 2 * dx, y0)], fill=sub_c, width=lw)
                draw.line([(x0, y0), (x0, y0 + cl // 2 * dy)], fill=sub_c, width=lw)

    # 5. Нижняя строка параметров съёмки и живой таймкод
    sec = int((progress * 15) if is_anim else rng.randint(1, 58))
    frm = int((progress * 24) % 24) if is_anim else rng.randint(0, 23)
    tc = f"TC 00:01:{sec:02d}:{frm:02d}"
    info = "4K 24FPS  ISO 800  F2.8" if mode in (0, 2) else "SP  STEREO  AUTO-WB"
    draw.text((mx + int(cl * 0.45), h - my - int(cl * 0.75)), tc, font=f_sm, fill=main_c)
    draw.text((mx + int(cl * 0.45), h - my - int(cl * 1.25)), info, font=f_sm, fill=sub_c)
    return img
