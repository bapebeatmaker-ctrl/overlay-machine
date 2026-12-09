import math
import random
from PIL import Image, ImageDraw, ImageFont

def _font(sz):
    for name in ["consolab.ttf", "courbd.ttf", "arialbd.ttf", "impact.ttf"]:
        try: return ImageFont.truetype(name, max(14, sz))
        except Exception: pass
    return ImageFont.load_default()

def _draw_digital(img, cx, cy, w_box, h_box, sec_val, col_bg, col_txt):
    d = ImageDraw.Draw(img, "RGBA")
    x0, y0 = int(cx - w_box // 2), int(cy - h_box // 2)
    d.rounded_rectangle([x0, y0, x0 + w_box, y0 + h_box], radius=max(8, h_box // 5), fill=(*col_bg, 228), outline=(255, 255, 255, 200), width=3)
    whole = int(max(0.0, sec_val))
    hundredths = int((max(0.0, sec_val) - whole) * 100)
    txt = f"{whole // 60:02d}:{whole % 60:02d}.{hundredths:02d}"
    f = _font(int(h_box * 0.56))
    bb = d.textbbox((0, 0), txt, font=f)
    d.text((cx - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - 4), txt, font=f, fill=(*col_txt, 255))

def _draw_analog(img, cx, cy, rad, sec_val, total_sec, col_bg, col_hand):
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(*col_bg, 220), outline=(255, 255, 255, 235), width=max(3, rad // 22))
    for k in range(12):
        a = math.radians(k * 30 - 90)
        r0, r1 = rad * 0.78, rad * 0.92
        d.line([(int(cx + math.cos(a) * r0), int(cy + math.sin(a) * r0)), (int(cx + math.cos(a) * r1), int(cy + math.sin(a) * r1))], fill=(255, 255, 255, 230), width=3)
    ang = math.radians((sec_val / max(1.0, total_sec)) * 360.0 - 90.0)
    d.line([(cx, cy), (int(cx + math.cos(ang) * rad * 0.76), int(cy + math.sin(ang) * rad * 0.76))], fill=(*col_hand, 255), width=max(4, rad // 18))
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(255, 255, 255, 255))

def draw_timer_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    total_sec = float(rng.choice([3, 5, 10, 15]))
    p = max(0.0, min(1.0, progress if is_anim else 0.42))
    elapsed = p * total_sec
    remain = max(0.0, total_sec - elapsed)

    # Рандом: 1 крупный прибор или 2–3 разных (один набирает вперёд, другой отсчитывает назад)
    count = rng.choice([1, 1, 2, 3])
    spots = [(w // 2, h // 2)] if count == 1 else [
        (int(w * 0.32), int(h * 0.24)), (int(w * 0.68), int(h * 0.52)), (int(w * 0.36), int(h * 0.78))
    ]
    for i in range(count):
        cx, cy = spots[i]
        countdown = (i % 2 == 1) if count > 1 else (rng.random() > 0.5)
        cur_val = remain if countdown else elapsed
        is_analog = (rng.random() > 0.55)
        c1 = rng.choice(colors)
        c2 = (255, 255, 255) if sum(c1) < 420 else (18, 20, 24)
        if is_analog:
            rad = int(min(w, h) * (0.24 if count == 1 else 0.15))
            _draw_analog(img, cx, cy, rad, cur_val, total_sec, c1, c2)
        else:
            bw = int(w * (0.64 if count == 1 else 0.46))
            bh = int(bw * 0.30)
            _draw_digital(img, cx, cy, bw, bh, cur_val, c1, c2)
    return img
