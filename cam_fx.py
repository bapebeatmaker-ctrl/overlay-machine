import math, random
from PIL import Image, ImageDraw, ImageFont

def _font(sz):
    for name in ["consolab.ttf", "courbd.ttf", "arialbd.ttf"]:
        try: return ImageFont.truetype(name, max(15, int(sz)))
        except Exception: pass
    return ImageFont.load_default()

def _brackets(draw, x0, y0, x1, y1, cl, col, lw):
    for cx, cy, dx, dy in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        draw.line([(cx, cy), (cx + cl * dx, cy)], fill=col, width=lw)
        draw.line([(cx, cy), (cx, cy + cl * dy)], fill=col, width=lw)

def _battery(draw, bx, by, bw, bh, col, lw, level=3):
    draw.rectangle([bx, by, bx + bw, by + bh], outline=col, width=lw)
    draw.rectangle([bx + bw, by + bh // 4, bx + bw + lw * 2, by + bh * 3 // 4], fill=col)
    for b in range(level):
        pad = lw * 2 + b * ((bw - lw * 3) // 3)
        draw.rectangle([bx + pad, by + lw * 2, bx + pad + (bw - lw * 5) // 3, by + bh - lw * 2], fill=col)

def _rec_dot(draw, rx, ry, rr, f, col, blink, label="REC"):
    if blink:
        draw.ellipse([rx, ry, rx + rr * 2, ry + rr * 2], fill=(239, 35, 45, 250))
    draw.text((rx + rr * 3, ry - max(2, rr // 4)), label, font=f, fill=col)

def draw_cam_screen(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c1 = (*rng.choice(colors), 240)
    c2 = (*rng.choice(colors), 175)
    c3 = (*rng.choice(colors), 115)
    preset = rng.randint(0, 9)  # 10 разных пресетов камер
    grid_type = rng.randint(0, 3)  # 0=нет, 1=трети 3x3, 2=крест+круг, 3=диагонали
    lw = max(2, min(w, h) // 250)
    mx, my = int(w * 0.055), int(h * 0.048)
    cl = max(32, min(w, h) // 13)
    cx, cy = w // 2, h // 2
    f_lg = _font(min(w, h) // 22)
    f_md = _font(min(w, h) // 28)
    f_sm = _font(min(w, h) // 38)
    blink = (int(progress * 6) % 2 == 0) if is_anim else True
    sec = int((progress * 15) if is_anim else rng.randint(1, 58))
    frm = int((progress * 24) % 24) if is_anim else rng.randint(0, 23)
    bat_lvl = 3 if not is_anim else (3 - int(progress * 2) % 2)
    bw, bh = max(50, min(w, h) // 14), max(24, min(w, h) // 28)

    # Опциональная композиционная сетка (кроме тепловизора)
    if preset != 5:
        if grid_type == 1:
            for k in (1, 2):
                draw.line([(w * k // 3, my), (w * k // 3, h - my)], fill=c3, width=max(1, lw // 2))
                draw.line([(mx, h * k // 3), (w - mx, h * k // 3)], fill=c3, width=max(1, lw // 2))
        elif grid_type == 2:
            cr = max(22, min(w, h) // 20)
            draw.line([(cx - cr, cy), (cx + cr, cy)], fill=c2, width=lw)
            draw.line([(cx, cy - cr), (cx, cy + cr)], fill=c2, width=lw)
            draw.ellipse([cx - cr * 2, cy - cr * 2, cx + cr * 2, cy + cr * 2], outline=c3, width=max(1, lw // 2))
        elif grid_type == 3:
            draw.line([(mx, my), (w - mx, h - my)], fill=c3, width=max(1, lw // 2))
            draw.line([(w - mx, my), (mx, h - my)], fill=c3, width=max(1, lw // 2))
    if preset == 0:    # 1. Cinema ARRI / RED
        _brackets(draw, mx, my, w - mx, h - my, cl, c1, lw + 1)
        _rec_dot(draw, mx + cl // 2, my + cl // 2, max(10, min(w, h) // 65), f_md, c1, blink)
        _battery(draw, w - mx - bw - cl // 2, my + cl // 2, bw, bh, c1, lw, bat_lvl)
        draw.text((cx - int(w * 0.14), my + cl // 2), f"TC 01:14:{sec:02d}:{frm:02d}", font=f_md, fill=c1)
        draw.text((mx + cl // 2, h - my - cl), "RAW 4.6K   24.00 FPS   SHUTTER 180°   EI 800", font=f_sm, fill=c2)

    elif preset == 1:  # 2. Retro VHS Camcorder 90s
        _rec_dot(draw, mx, my, max(11, min(w, h) // 60), f_lg, c1, blink, "PLAY ▶" if rng.random() > 0.5 else "REC")
        draw.text((w - mx - int(w * 0.22), my), "SP   HI-FI", font=f_md, fill=c1)
        date_str = f"{rng.choice(['JAN','MAY','OCT','DEC'])}.{rng.randint(10,28)}.{rng.randint(1994,2002)}"
        draw.text((mx, h - my - int(h * 0.08)), f"0:04:{sec:02d}", font=f_lg, fill=c1)
        draw.text((mx, h - my - int(h * 0.04)), date_str, font=f_md, fill=c2)

    elif preset == 2:  # 3. DSLR / Mirrorless
        _brackets(draw, mx, my, w - mx, h - my, cl, c1, lw)
        _rec_dot(draw, mx + cl // 2, my + cl // 2, max(9, min(w, h) // 70), f_md, c1, blink)
        _battery(draw, w - mx - bw - cl // 2, my + cl // 2, bw, bh, c1, lw, bat_lvl)
        _brackets(draw, cx - int(w * 0.14), cy - int(h * 0.09), cx + int(w * 0.14), cy + int(h * 0.09), cl // 2, c2, lw)
        draw.text((mx + cl // 2, h - my - cl), "1/50   F1.8   ISO 800   AWB   -2..1..0..1..+2", font=f_sm, fill=c1)

    elif preset == 3:  # 4. FPV Drone / Action Cam
        _brackets(draw, mx, my, w - mx, h - my, cl, c1, lw)
        tilt = math.sin(progress * math.tau * 2) * 0.22 if is_anim else rng.uniform(-0.18, 0.18)
        hl = int(min(w, h) * 0.22)
        dx, dy = int(math.cos(tilt) * hl), int(math.sin(tilt) * hl)
        draw.line([(cx - dx, cy - dy), (cx - dx // 4, cy - dy // 4)], fill=c1, width=lw + 1)
        draw.line([(cx + dx // 4, cy + dy // 4), (cx + dx, cy + dy)], fill=c1, width=lw + 1)
        draw.text((mx + cl // 2, my + cl // 2), f"ALT {120 + sec}M   SPD 68KM/H", font=f_sm, fill=c1)
        draw.text((w - mx - int(w * 0.28), my + cl // 2), "16.4V   GPS 14", font=f_sm, fill=c1)
        draw.text((mx + cl // 2, h - my - cl), f"4K 120FPS   GYRO ON   00:{sec:02d}", font=f_sm, fill=c2)

    elif preset == 4:  # 5. CCTV / Security Camera
        draw.rectangle([mx, my, w - mx, h - my], outline=c2, width=lw)
        _rec_dot(draw, mx + 18, my + 16, max(9, min(w, h) // 70), f_md, c1, blink, f"CAM-0{rng.randint(1,8)} LIVE")
        bx0, by0 = int(w * 0.28), int(h * 0.26)
        _brackets(draw, bx0, by0, w - bx0, h - by0, cl // 2, c1, lw)
        draw.text((bx0 + 8, by0 - 26), "MOTION DETECT", font=f_sm, fill=c1)
        draw.text((mx + 18, h - my - 42), f"2026-12-11  20:44:{sec:02d}.{frm:02d}", font=f_sm, fill=c1)

    elif preset == 5:  # 6. Thermal / Night Vision Scope
        rad = int(min(w, h) * 0.42)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=c1, width=lw + 2)
        draw.line([(cx - rad, cy), (cx + rad, cy)], fill=c2, width=lw)
        draw.line([(cx, cy - rad), (cx, cy + rad)], fill=c2, width=lw)
        for k in range(-4, 5):
            if k == 0: continue
            off = k * (rad // 5)
            draw.line([(cx + off, cy - 10), (cx + off, cy + 10)], fill=c1, width=lw)
            draw.line([(cx - 10, cy + off), (cx + 10, cy + off)], fill=c1, width=lw)
        draw.text((cx - int(w * 0.14), my + 16), f"HDG {270 + sec}° NW   IR-HOT", font=f_sm, fill=c1)

    elif preset == 6:  # 7. Smartphone Pro Video
        _rec_dot(draw, cx - int(w * 0.08), my + 16, max(8, min(w, h) // 75), f_md, c1, blink, f"00:{sec:02d}")
        draw.text((mx + 16, my + 16), "4K · 60", font=f_sm, fill=c1)
        draw.text((cx - int(w * 0.14), h - my - int(h * 0.11)), "0.5x     [ 1x ]     3x", font=f_md, fill=c1)
        rr = max(28, min(w, h) // 18)
        draw.ellipse([cx - rr, h - my - rr * 2, cx + rr, h - my], outline=c1, width=lw + 1)
        draw.ellipse([cx - rr + 8, h - my - rr * 2 + 8, cx + rr - 8, h - my - 8], fill=(239, 35, 45, 240))

    elif preset == 7:  # 8. Broadcast TV Studio (Safe Zone + Audio VU)
        sx, sy = int(w * 0.09), int(h * 0.08)
        draw.rectangle([mx, my, w - mx, h - my], outline=c2, width=lw)
        draw.rectangle([sx, sy, w - sx, h - sy], outline=c3, width=max(1, lw // 2))
        _rec_dot(draw, sx + 14, sy + 14, max(9, min(w, h) // 70), f_md, c1, blink, "ON AIR")
        for ch_i, lbl in enumerate(("L", "R")):
            vx = w - sx - 36 + ch_i * 16
            bars_n = rng.randint(5, 11) if not is_anim else (6 + int(abs(math.sin(progress * math.tau * 4 + ch_i)) * 6))
            for b in range(12):
                by = h - sy - 20 - b * 12
                draw.rectangle([vx, by, vx + 10, by + 8], fill=c1 if b < bars_n else c3)
            draw.text((vx, h - sy - 14), lbl, font=f_sm, fill=c1)

    elif preset == 8:  # 9. Super 8 / Vintage Film Gate
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([mx, my, w - mx, h - my], radius=max(48, min(w, h) // 8), fill=255)
        draw.rounded_rectangle([mx, my, w - mx, h - my], radius=max(48, min(w, h) // 8), outline=c1, width=lw + 2)
        _rec_dot(draw, mx + 36, my + 28, max(9, min(w, h) // 70), f_md, c1, blink, "18 FPS")
        draw.text((w - mx - int(w * 0.22), h - my - 48), f"KODAK  FT {30 + sec}", font=f_sm, fill=c2)

    else:              # 10. Minimalist Rangefinder
        _brackets(draw, int(w * 0.14), int(h * 0.14), int(w * 0.86), int(h * 0.86), cl, c1, lw + 1)
        _rec_dot(draw, int(w * 0.16), int(h * 0.16), max(9, min(w, h) // 70), f_md, c1, blink)
        draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], outline=c1, width=lw)
        draw.text((int(w * 0.16), int(h * 0.86) - 34), f"M   1/125   F2.0   {sec:02d}:{frm:02d}", font=f_sm, fill=c2)

    return img
