import math, random
from PIL import Image, ImageDraw, ImageFont

SEGMENTS = {
    '0': (1,1,1,1,1,1,0), '1': (0,1,1,0,0,0,0), '2': (1,1,0,1,1,0,1),
    '3': (1,1,1,1,0,0,1), '4': (0,1,1,0,0,1,1), '5': (1,0,1,1,0,1,1),
    '6': (1,0,1,1,1,1,1), '7': (1,1,1,0,0,0,0), '8': (1,1,1,1,1,1,1),
    '9': (1,1,1,1,0,1,1)
}

def _font(sz):
    for name in ["consolab.ttf", "courbd.ttf", "arialbd.ttf"]:
        try: return ImageFont.truetype(name, max(20, sz))
        except Exception: pass
    return ImageFont.load_default()

def _draw_lcd_digit(draw, x, y, w, h, ch, col_on, col_off, slant=0.12):
    segs = SEGMENTS.get(ch, (0,0,0,0,0,0,0))
    t = max(5, int(min(w, h) * 0.16))
    g = max(2, t // 3)
    hm, y1 = y + h // 2, y + h
    sk = lambda pts: [(int(px + (y1 - py) * slant), int(py)) for px, py in pts]
    bars = [
        [(x+g, y), (x+w-g, y), (x+w-t-g, y+t), (x+t+g, y+t)],
        [(x+w, y+g), (x+w, hm-g), (x+w-t, hm-t//2-g), (x+w-t, y+t+g)],
        [(x+w, hm+g), (x+w, y1-g), (x+w-t, y1-t-g), (x+w-t, hm+t//2+g)],
        [(x+g, y1), (x+w-g, y1), (x+w-t-g, y1-t), (x+t+g, y1-t)],
        [(x, hm+g), (x, y1-g), (x+t, y1-t-g), (x+t, hm+t//2+g)],
        [(x, y+g), (x, hm-g), (x+t, hm-t//2-g), (x+t, y+t+g)],
        [(x+g, hm), (x+t+g, hm-t//2), (x+w-t-g, hm-t//2), (x+w-g, hm), (x+w-t-g, hm+t//2), (x+t+g, hm+t//2)]
    ]
    for on, poly in zip(segs, bars):
        draw.polygon(sk(poly), fill=col_on if on else col_off)

def draw_timer_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c1, c2 = rng.choice(colors), rng.choice(colors)
    has_bg = (rng.random() > 0.45)  # ~50% с фоном, ~50% полностью на прозрачной альфе
    mode = rng.randint(0, 2)        # 0=как на старом скрине (плашки + круглый секундомер), 1=круглый таймер, 2=крупные ЖК-цифры

    sec = int(progress * 15) if is_anim else rng.randint(1, 45)
    ms = int((progress * 99) % 100) if is_anim else rng.randint(10, 89)
    ang = rng.uniform(0, math.tau) + (progress * math.tau * 3.0 if is_anim else 0.0)

    if mode == 0:
        # 1. Композиция как на твоём старом скрине: плашки 00:02.10 + круглый таймер сбоку
        txt = f"00:{sec:02d}.{ms:02d}"
        f = _font(max(32, min(w, h) // 17))
        bb = draw.textbbox((0, 0), txt, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pw, ph = tw + max(56, w // 12), th + max(36, h // 32)
        for bx, by in [(int(w * 0.08), int(h * 0.07)), (int(w * 0.13), int(h * 0.82))]:
            if has_bg:
                draw.rounded_rectangle([bx, by, bx + pw, by + ph], radius=max(16, ph // 4), fill=(*c1, 245))
                draw.text((bx + (pw - tw)//2 - bb[0], by + (ph - th)//2 - bb[1]), txt, font=f, fill=(*c2, 255))
            else:
                draw.text((bx + (pw - tw)//2 - bb[0], by + (ph - th)//2 - bb[1]), txt, font=f, fill=(*c1, 250))

        rad = int(min(w, h) * 0.17)
        cx, cy = int(w * 0.76), h // 2
        if has_bg:
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(*c2, 245), outline=(*c1, 255), width=max(4, rad // 32))
        for i in range(12):
            a = (i / 12.0) * math.tau
            draw.line([(int(cx + math.cos(a)*rad*0.80), int(cy + math.sin(a)*rad*0.80)),
                       (int(cx + math.cos(a)*rad*0.92), int(cy + math.sin(a)*rad*0.92))], fill=(*c1, 245), width=max(2, rad // 55))
        draw.line([(cx, cy), (int(cx + math.cos(ang)*rad*0.72), int(cy + math.sin(ang)*rad*0.72))], fill=(*c1, 255), width=max(5, rad // 24))
        draw.ellipse([cx - rad // 18, cy - rad // 18, cx + rad // 18, cy + rad // 18], fill=(*c1, 255))

    elif mode == 1:
        # 2. Крупный круглый секундомер по центру (с фоном или прозрачный)
        rad = int(min(w, h) * 0.34)
        cx, cy = w // 2, h // 2
        if has_bg:
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(*c2, 245), outline=(*c1, 255), width=max(6, rad // 30))
        for i in range(60):
            maj = (i % 5 == 0)
            a = (i / 60.0) * math.tau
            draw.line([(int(cx + math.cos(a)*rad*(0.80 if maj else 0.88)), int(cy + math.sin(a)*rad*(0.80 if maj else 0.88))),
                       (int(cx + math.cos(a)*rad*0.93), int(cy + math.sin(a)*rad*0.93))], fill=(*c1, 245), width=max(3, rad // 45) if maj else max(1, rad // 90))
        draw.line([(cx, cy), (int(cx + math.cos(ang)*rad*0.76), int(cy + math.sin(ang)*rad*0.76))], fill=(*c1, 255), width=max(6, rad // 22))
        draw.ellipse([cx - rad // 18, cy - rad // 18, cx + rad // 18, cy + rad // 18], fill=(*c1, 255))

    else:
        # 3. Крупные ЖК-цифры 17:45 (в корпусе с фоном или без фона на чистой альфе)
        txt = f"{sec:02d}:{ms:02d}"
        dw, dh = max(42, int(min(w, h) * 0.11)), int(max(42, int(min(w, h) * 0.11)) * 1.75)
        gap, slant = max(14, dw // 3), 0.12
        tot_w = 4 * dw + 3 * gap + dw // 2 + int(dh * slant)
        sx, sy = w // 2 - tot_w // 2, h // 2 - dh // 2
        if has_bg:
            px, py = max(28, dw // 2), max(24, dh // 5)
            draw.rounded_rectangle([sx - px, sy - py, sx + tot_w + px, sy + dh + py], radius=max(18, py), fill=(*c2, 245), outline=(*c1, 245), width=max(4, dw // 10))
        c_on, c_off = (*c1, 255), (*c1, 32)
        cur_x = sx
        for ch in txt:
            if ch == ':':
                rd = max(5, dw // 7)
                dc = c_on if (not is_anim or int(progress * 10) % 2 == 0) else c_off
                for dy in (dh // 3, dh * 2 // 3):
                    pts = [(cur_x, sy+dy-rd), (cur_x+rd*2, sy+dy-rd), (cur_x+rd*2, sy+dy+rd), (cur_x, sy+dy+rd)]
                    draw.polygon([(int(p[0] + (sy + dh - p[1]) * slant), int(p[1])) for p in pts], fill=dc)
                cur_x += rd * 2 + gap
            else:
                _draw_lcd_digit(draw, cur_x, sy, dw, dh, ch, c_on, c_off, slant)
                cur_x += dw + gap
    return img
