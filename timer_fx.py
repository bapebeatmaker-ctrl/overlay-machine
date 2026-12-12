import math, random
from PIL import Image, ImageDraw

SEGMENTS = {
    '0': (1,1,1,1,1,1,0), '1': (0,1,1,0,0,0,0), '2': (1,1,0,1,1,0,1),
    '3': (1,1,1,1,0,0,1), '4': (0,1,1,0,0,1,1), '5': (1,0,1,1,0,1,1),
    '6': (1,0,1,1,1,1,1), '7': (1,1,1,0,0,0,0), '8': (1,1,1,1,1,1,1),
    '9': (1,1,1,1,0,1,1)
}

def _draw_straight_lcd_digit(draw, x, y, w, h, ch, col_on, col_off):
    segs = SEGMENTS.get(ch, (0,0,0,0,0,0,0))
    t = max(4, int(min(w, h) * 0.16))
    g = max(2, t // 3)
    hm, y1, x1 = y + h // 2, y + h, x + w
    bars = [
        [(x+g, y), (x1-g, y), (x1-t-g, y+t), (x+t+g, y+t)],
        [(x1, y+g), (x1, hm-g), (x1-t, hm-t//2-g), (x1-t, y+t+g)],
        [(x1, hm+g), (x1, y1-g), (x1-t, y1-t-g), (x1-t, hm+t//2+g)],
        [(x+g, y1), (x1-g, y1), (x1-t-g, y1-t), (x+t+g, y1-t)],
        [(x, hm+g), (x, y1-g), (x+t, y1-t-g), (x+t, hm+t//2+g)],
        [(x, y+g), (x, hm-g), (x+t, hm-t//2-g), (x+t, y+t+g)],
        [(x+g, hm), (x+t+g, hm-t//2), (x1-t-g, hm-t//2), (x1-g, hm), (x1-t-g, hm+t//2), (x+t+g, hm+t//2)]
    ]
    for on, poly in zip(segs, bars):
        draw.polygon(poly, fill=col_on if on else col_off)

def _draw_digital_widget(draw, cx, cy, dw, dh, txt, c_main, c_bg, has_bg, blink_colon=True):
    gap = max(10, dw // 3)
    colon_w = max(8, dw // 4)
    n_digits = sum(1 for ch in txt if ch != ':')
    n_colons = txt.count(':')
    tot_w = n_digits * dw + n_colons * colon_w + (len(txt) - 1) * gap
    sx, sy = int(cx - tot_w // 2), int(cy - dh // 2)

    if has_bg:
        px, py = max(20, dw // 2), max(16, dh // 5)
        draw.rounded_rectangle([sx - px, sy - py, sx + tot_w + px, sy + dh + py],
                               radius=max(14, py), fill=(*c_bg, 245), outline=(*c_main, 245), width=max(3, dw // 11))
    c_on, c_off = (*c_main, 255), (*c_main, 28)
    cur_x = sx
    for ch in txt:
        if ch == ':':
            dc = c_on if blink_colon else c_off
            for dy in (dh // 3, dh * 2 // 3):
                draw.rectangle([cur_x, sy + dy - colon_w // 2, cur_x + colon_w, sy + dy + colon_w // 2], fill=dc)
            cur_x += colon_w + gap
        else:
            _draw_straight_lcd_digit(draw, cur_x, sy, dw, dh, ch, c_on, c_off)
            cur_x += dw + gap

def _draw_analog_widget(draw, cx, cy, rad, val_sec, c_main, c_bg, has_bg):
    lw = max(3, rad // 38)
    if has_bg:
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(*c_bg, 248), outline=(*c_main, 255), width=max(5, rad // 24))
    for i in range(60):
        maj = (i % 5 == 0)
        a = (i / 60.0) * math.tau - math.pi / 2
        r_in = rad * (0.78 if maj else 0.87)
        r_out = rad * (0.91 if has_bg else 0.97)
        draw.line([(int(cx + math.cos(a) * r_in), int(cy + math.sin(a) * r_in)),
                   (int(cx + math.cos(a) * r_out), int(cy + math.sin(a) * r_out))],
                  fill=(*c_main, 250), width=lw if maj else max(1, lw // 2))
    ang = (val_sec / 60.0) * math.tau - math.pi / 2
    draw.line([(int(cx - math.cos(ang) * rad * 0.14), int(cy - math.sin(ang) * rad * 0.14)),
               (int(cx + math.cos(ang) * rad * 0.82), int(cy + math.sin(ang) * rad * 0.82))],
              fill=(*c_main, 255), width=max(5, rad // 22))
    draw.ellipse([cx - max(6, rad // 16), cy - max(6, rad // 16), cx + max(6, rad // 16), cy + max(6, rad // 16)], fill=(*c_main, 255))

def draw_timer_overlay(w, h, rng, colors, progress=0.5, is_anim=False, dur_sec=15.0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cols = list(colors) if colors else [(239, 68, 68), (245, 245, 245), (22, 24, 28)]
    max_t = min(15.0, max(1.0, float(dur_sec)))
    dt = (min(max(float(progress), 0.0), 1.0) * max_t) if is_anim else 0.0

    # 7 разнообразных композиций (от 1 крупного до 4 смешанных таймеров и секундомеров)
    layout = rng.randint(0, 6)
    items = []

    if layout == 0:    # 1 крупный циферблатный (с фоном или прозрачный)
        items.append(("analog", w // 2, h // 2, int(min(w, h) * rng.uniform(0.28, 0.38)), rng.choice([True, False]), rng.choice([True, False])))
    elif layout == 1:  # 1 крупный цифровой ЖК (с плашкой или голые цифры)
        items.append(("digital", w // 2, h // 2, max(42, int(min(w, h) * rng.uniform(0.09, 0.12))), rng.choice([True, False]), rng.choice([True, False])))
    elif layout == 2:  # 1 компактный в углу / сбоку (как виджет на экране)
        cx, cy = rng.choice([int(w * 0.28), int(w * 0.72)]), rng.choice([int(h * 0.18), int(h * 0.82)])
        kind = rng.choice(["analog", "digital"])
        sz = int(min(w, h) * 0.17) if kind == "analog" else max(28, int(min(w, h) * 0.065))
        items.append((kind, cx, cy, sz, rng.choice([True, False]), rng.choice([True, False])))
    elif layout == 3:  # Цифровой вверху/внизу + циферблатный сбоку (как на эталонном скрине)
        items.append(("digital", int(w * rng.uniform(0.28, 0.42)), int(h * 0.13), max(28, int(min(w, h) * 0.062)), rng.choice([True, False]), rng.choice([True, False])))
        items.append(("analog", int(w * rng.uniform(0.65, 0.76)), int(h * 0.50), int(min(w, h) * 0.18), True, True))
        items.append(("digital", int(w * rng.uniform(0.32, 0.48)), int(h * 0.87), max(28, int(min(w, h) * 0.062)), rng.choice([True, False]), rng.choice([True, False])))
    elif layout == 4:  # Два разных по диагонали (таймер + секундомер)
        items.append(("digital", int(w * 0.34), int(h * 0.24), max(32, int(min(w, h) * 0.075)), True, rng.choice([True, False])))
        items.append(("analog", int(w * 0.66), int(h * 0.74), int(min(w, h) * 0.20), False, rng.choice([True, False])))
    elif layout == 5:  # 3-4 таймера и секундомера одновременно в разных зонах
        zones = [
            (int(w * 0.27), int(h * 0.20)), (int(w * 0.73), int(h * 0.26)),
            (int(w * 0.27), int(h * 0.74)), (int(w * 0.73), int(h * 0.80)),
        ]
        rng.shuffle(zones)
        for idx, (zx, zy) in enumerate(zones[:rng.randint(3, 4)]):
            kind = rng.choice(["analog", "digital"])
            sz = int(min(w, h) * rng.uniform(0.13, 0.17)) if kind == "analog" else max(24, int(min(w, h) * rng.uniform(0.05, 0.065)))
            items.append((kind, zx, zy, sz, idx % 2 == 0, rng.choice([True, False])))
    else:              # Два вертикальных по центру (цифры + циферблат)
        items.append(("digital", w // 2, int(h * 0.26), max(36, int(min(w, h) * 0.085)), False, rng.choice([True, False])))
        items.append(("analog", w // 2, int(h * 0.68), int(min(w, h) * 0.22), True, rng.choice([True, False])))

    for kind, cx, cy, sz, is_cd, has_bg in items:
        c_main = rng.choice(cols)
        c_bg_cand = [c for c in cols if c != c_main]
        c_bg = rng.choice(c_bg_cand) if c_bg_cand else ((18, 20, 24) if sum(c_main) > 360 else (244, 244, 240))

        # Каждый виджет стартует со СВОЕГО случайного времени (таймер сверху вниз, секундомер снизу вверх, предел 15с)
        if is_cd:
            start_val = rng.uniform(4.0, 15.0)
            val = max(0.0, start_val - dt)
        else:
            start_val = rng.choice([0.0, 0.0, rng.uniform(0.5, 9.0)])
            val = min(15.0, start_val + dt)

        sec_i = int(val)
        centi_i = int((val - sec_i) * 100)
        txt = f"{sec_i:02d}:{centi_i:02d}"

        if kind == "analog":
            _draw_analog_widget(draw, cx, cy, sz, val, c_main, c_bg, has_bg)
        else:
            _draw_digital_widget(draw, cx, cy, sz, int(sz * 1.75), txt, c_main, c_bg, has_bg, blink_colon=(not is_anim or int(val * 2) % 2 == 0))

    return img

