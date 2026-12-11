import math, random
from PIL import Image, ImageDraw

SEGMENTS = {
    '0': (1,1,1,1,1,1,0), '1': (0,1,1,0,0,0,0), '2': (1,1,0,1,1,0,1),
    '3': (1,1,1,1,0,0,1), '4': (0,1,1,0,0,1,1), '5': (1,0,1,1,0,1,1),
    '6': (1,0,1,1,1,1,1), '7': (1,1,1,0,0,0,0), '8': (1,1,1,1,1,1,1),
    '9': (1,1,1,1,0,1,1)
}

def _skew(pts, y0, h, slant=0.16):
    return [(int(px + (y0 + h - py) * slant), int(py)) for px, py in pts]

def _draw_lcd_digit(draw, x, y, w, h, ch, col_on, col_off):
    segs = SEGMENTS.get(ch, (0,0,0,0,0,0,0))
    t = max(4, int(min(w, h) * 0.14))
    g = max(2, t // 3)
    hm = h // 2
    bars = [
        [(x+g, y), (x+w-g, y), (x+w-t-g, y+t), (x+t+g, y+t)],
        [(x+w, y+g), (x+w, hm-g), (x+w-t, hm-t//2-g), (x+w-t, y+t+g)],
        [(x+w, hm+g), (x+w, y+h-g), (x+w-t, y+h-t-g), (x+w-t, hm+t//2+g)],
        [(x+g, y+h), (x+w-g, y+h), (x+w-t-g, y+h-t), (x+t+g, y+h-t)],
        [(x, hm+g), (x, y+h-g), (x+t, y+h-t-g), (x+t, hm+t//2+g)],
        [(x, y+g), (x, hm-g), (x+t, hm-t//2-g), (x+t, y+t+g)],
        [(x+g, hm), (x+t+g, hm-t//2), (x+w-t-g, hm-t//2), (x+w-g, hm), (x+w-t-g, hm+t//2), (x+t+g, hm+t//2)]
    ]
    for on, poly in zip(segs, bars):
        draw.polygon(_skew(poly, y, h), fill=col_on if on else col_off)

def draw_timer_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    rgb = rng.choice(colors)
    c1, c2, c_off = (*rgb, 248), (*rng.choice(colors), 215), (*rgb, 28)
    mode = rng.randint(0, 3)
    cx, cy = w // 2, h // 2

    if mode in (0, 1):
        rad = int(min(w, h) * 0.36)
        lw = max(3, rad // 45)
        if mode == 1:
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=c1, width=lw * 2)
            draw.ellipse([cx - int(rad * 0.92), cy - int(rad * 0.92), cx + int(rad * 0.92), cy + int(rad * 0.92)], outline=c2, width=max(1, lw // 2))
        for i in range(60 if mode == 1 else 12):
            step_n = 60 if mode == 1 else 12
            is_maj = (i % (step_n // 12) == 0)
            a = (i / step_n) * math.tau
            r_in = rad * (0.80 if is_maj else 0.87)
            r_out = rad * (0.91 if mode == 1 else 0.98)
            draw.line([(int(cx + math.cos(a)*r_in), int(cy + math.sin(a)*r_in)),
                       (int(cx + math.cos(a)*r_out), int(cy + math.sin(a)*r_out))], fill=c1 if is_maj else c2, width=lw if is_maj else max(1, lw // 2))
        base_a = rng.uniform(0, math.tau)
        sec_a = base_a + (progress * math.tau * 3.0 if is_anim else 0.0)
        min_a = base_a * 0.3 + (progress * math.tau * 0.25 if is_anim else 0.0)
        hr_a = base_a * 0.1 + (progress * math.tau * 0.03 if is_anim else 0.0)
        draw.line([(cx, cy), (int(cx + math.cos(hr_a)*rad*0.50), int(cy + math.sin(hr_a)*rad*0.50))], fill=c1, width=max(6, rad // 20))
        draw.line([(cx, cy), (int(cx + math.cos(min_a)*rad*0.76), int(cy + math.sin(min_a)*rad*0.76))], fill=c1, width=max(4, rad // 30))
        draw.line([(int(cx - math.cos(sec_a)*rad*0.18), int(cy - math.sin(sec_a)*rad*0.18)),
                   (int(cx + math.cos(sec_a)*rad*0.88), int(cy + math.sin(sec_a)*rad*0.88))], fill=c2, width=max(2, rad // 55))
        draw.ellipse([cx - rad // 22, cy - rad // 22, cx + rad // 22, cy + rad // 22], fill=c1)
    else:
        total_sec = int(progress * 15) if is_anim else rng.randint(5, 45)
        val_sec = max(0, 15 - total_sec) if mode == 3 else total_sec
        ms = int((progress * 99) % 100) if is_anim else rng.randint(10, 89)
        txt = f"{val_sec:02d}:{ms:02d}"
        dw = max(36, int(min(w, h) * 0.10))
        dh = int(dw * 1.75)
        gap = max(12, dw // 3)
        tot_w = 4 * dw + 3 * gap + dw // 2
        sx, sy = cx - tot_w // 2, cy - dh // 2
        if rng.random() > 0.6:
            pad = max(16, dw // 2)
            draw.rounded_rectangle([sx - pad, sy - pad, sx + tot_w + pad + int(dh * 0.16), sy + dh + pad], radius=12, outline=c2, width=max(2, dw // 14))
        cur_x = sx
        for ch in txt:
            if ch == ':':
                r_dot = max(4, dw // 8)
                dot_c = c1 if (not is_anim or int(progress * 10) % 2 == 0) else c_off
                for dy in (dh // 3, dh * 2 // 3):
                    draw.polygon(_skew([(cur_x, sy+dy-r_dot), (cur_x+r_dot*2, sy+dy-r_dot), (cur_x+r_dot*2, sy+dy+r_dot), (cur_x, sy+dy+r_dot)], sy, dh), fill=dot_c)
                cur_x += r_dot * 2 + gap
            else:
                _draw_lcd_digit(draw, cur_x, sy, dw, dh, ch, c1, c_off)
                cur_x += dw + gap
    return img
