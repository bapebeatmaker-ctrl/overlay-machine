import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def fast_erode(img, amount=0.15):
    arr = np.array(img, dtype=np.uint8)
    if arr.shape[2] < 4:
        return img
    rng = np.random.default_rng(42)
    arr[:, :, 3] = np.where(rng.random(arr.shape[:2]) < amount, (arr[:, :, 3] * 0.25).astype(np.uint8), arr[:, :, 3])
    return Image.fromarray(arr, "RGBA")

def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    step_seed = int(rng.randint(1, 99999) + int(progress * 8.5) * 7919)
    r = random.Random(step_seed)
    np_rng = np.random.default_rng(step_seed)
    gw, gh = max(48, w // 12), max(48, h // 12)
    ridge_img = Image.fromarray((np_rng.uniform(0.25, 0.85, (gh, gw)) * 255).astype(np.uint8), "L")
    rd = ImageDraw.Draw(ridge_img)
    for _ in range(r.randint(28, 52)):
        pts = [(r.randint(-10, gw + 10), r.randint(-10, gh + 10)) for _ in range(r.randint(3, 5))]
        rd.line(pts, fill=r.randint(215, 255), width=1)
        rd.line([(x + 1, y + 1) for x, y in pts], fill=r.randint(45, 115), width=1)
    h_arr = np.array(ridge_img.resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(1.4)), dtype=np.float32) / 255.0
    gy, gx = np.gradient(h_arr)
    shade = np.clip(0.86 + gx * 4.8 + gy * 3.6 + (h_arr - 0.5) * 0.38 + np_rng.normal(0.0, 0.025, (h, w)), 0.35, 1.18)
    rgb = np.clip(np.array(color_rgb, dtype=np.float32)[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
    return Image.fromarray(np.concatenate([rgb, np.full((h, w, 1), 255, dtype=np.uint8)], axis=2), "RGBA")

def _make_cardboard_sheet(w, h, rng, base_rgb):
    variant = rng.randint(0, 11)
    np_rng = np.random.default_rng(rng.randint(1, 999999))
    c_main = np.array(base_rgb if sum(base_rgb) < 680 else (182, 138, 92), dtype=np.float32)
    c_dark, c_light = c_main * 0.22, np.clip(c_main * 1.24 + 18, 0, 255)
    sheet = Image.new("RGBA", (w, h), (*c_main.astype(np.uint8), 255))
    draw = ImageDraw.Draw(sheet, "RGBA")
    if variant < 5:
        vert = variant in (1, 3)
        span, length, step = (w if vert else h), (h if vert else w), rng.randint(16, 38)
        amp, freq = step * rng.uniform(0.32, 0.44), rng.uniform(0.04, 0.11)
        for pos in range(0, span, step):
            pts = [((int(pos + step * 0.5 + math.sin(t * freq + pos * 0.3) * amp), t) if vert else (t, int(pos + step * 0.5 + math.sin(t * freq + pos * 0.3) * amp))) for t in range(0, length + 8, 6)]
            draw.rectangle(([pos, 0, pos + step - 2, length] if vert else [0, pos, length, pos + step - 2]), fill=(*c_dark.astype(np.uint8), 255))
            draw.line(pts, fill=(*c_light.astype(np.uint8), 255), width=max(2, step // 6))
    elif variant < 8:
        vert, rib = (variant == 6), rng.randint(8, 18)
        for p in range(0, (w if vert else h), rib):
            draw.rectangle(([p, 0, p + rib // 2, h] if vert else [0, p, w, p + rib // 2]), fill=(*c_light.astype(np.uint8), 255))
            draw.rectangle(([p + rib // 2, 0, p + rib, h] if vert else [0, p + rib // 2, w, p + rib]), fill=(*(c_main * 0.62).astype(np.uint8), 255))
    else:
        for p in range(0, h, 14): draw.line([(0, p), (w, p)], fill=(*(c_main * 0.78).astype(np.uint8), 255), width=3)
        for _ in range(rng.randint(6, 14)):
            pts = [(rng.randint(0, w), rng.randint(0, h)) for _ in range(4)]
            draw.line(pts, fill=(*(c_main * 0.45).astype(np.uint8), 255), width=4)
            draw.line([(x + 2, y + 2) for x, y in pts], fill=(*c_light.astype(np.uint8), 255), width=2)
    arr = np.array(sheet, dtype=np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + np_rng.normal(0.0, 14.0, (h, w, 1)), 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def draw_corrugated_cardboard(w, h, rng, base_rgb):
    sheet = _make_cardboard_sheet(w, h, rng, base_rgb)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    st = rng.randint(0, 5)
    if st == 0:
        y1, y2, th = rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(max(90, h // 7), max(160, h // 4))
        md.polygon([(-20, y1), (w + 20, y2), (w + 20, y2 + th), (-20, y1 + th)], fill=255)
    elif st == 1:
        c, cw, ch = rng.randint(0, 3), int(w * rng.uniform(0.45, 0.85)), int(h * rng.uniform(0.3, 0.55))
        polys = [[(0, 0), (cw, 0), (int(cw * 0.6), int(ch * 0.6)), (0, ch)], [(w, 0), (w - cw, 0), (w - int(cw * 0.6), int(ch * 0.6)), (w, ch)],
                 [(0, h), (cw, h), (int(cw * 0.6), h - int(ch * 0.6)), (0, h - ch)], [(w, h), (w - cw, h), (w - int(cw * 0.6), h - int(ch * 0.6)), (w, h - ch)]]
        md.polygon(polys[c], fill=255)
    elif st == 2:
        x0, vw = rng.choice([0, w - int(w * 0.32)]), int(w * 0.32)
        md.polygon([(x0 + rng.randint(-8, 8), y) for y in range(0, h + 20, 24)] + list(reversed([(x0 + vw + rng.randint(-8, 8), y) for y in range(0, h + 20, 24)])), fill=255)
    elif st == 3:
        for _ in range(rng.randint(2, 3)):
            cx, cy, rw, rh = rng.randint(int(w * 0.15), int(w * 0.85)), rng.randint(int(h * 0.15), int(h * 0.85)), rng.randint(w // 4, w // 2), rng.randint(h // 8, h // 4)
            md.polygon([(cx - rw, cy - rh), (cx + rw, cy - rh + 12), (cx + rw - 10, cy + rh), (cx - rw, cy + rh)], fill=255)
    elif st == 4:
        bw, bh = int(w * 0.12), int(h * 0.09)
        md.rectangle([0, 0, w, h], fill=255); md.rectangle([bw, bh, w - bw, h - bh], fill=0)
    else:
        y, th = rng.randint(int(h * 0.15), int(h * 0.72)), rng.randint(max(80, h // 8), max(150, h // 4))
        md.polygon([(x, y + rng.randint(-10, 10)) for x in range(0, w + 20, 20)] + list(reversed([(x, y + th + rng.randint(-10, 10)) for x in range(0, w + 20, 20)])), fill=255)
    sheet.putalpha(mask)
    return fast_erode(sheet, 0.08)

def draw_film_frames(w, h, rng, base_rgb, progress=0.0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    mode = rng.randint(0, 5)
    f_rng = random.Random(rng.randint(1, 99999) + int(progress * 12) * 313)
    jx, jy = f_rng.randint(-4, 4), f_rng.randint(-5, 5)
    dark, hole = (14, 15, 18, 245), ((245, 245, 242, 235) if mode in (0, 1, 5) else (0, 0, 0, 0))
    if mode in (0, 1):
        bw, step = max(36, int(w * 0.11)), max(54, h // 14)
        draw.rectangle([0, 0, bw, h], fill=dark); draw.rectangle([w - bw, 0, w, h], fill=dark)
        sh, hw, hh = int((progress * h * 2.5) % step), int(bw * 0.46), int(step * 0.48)
        for y in range(-step + sh, h + step, step):
            draw.rounded_rectangle([bw // 2 - hw // 2 + jx, y + jy, bw // 2 + hw // 2 + jx, y + hh + jy], radius=6, fill=hole)
            if mode == 1: draw.rounded_rectangle([w - bw // 2 - hw // 2 + jx, y + jy, w - bw // 2 + hw // 2 + jx, y + hh + jy], radius=6, fill=hole)
        if f_rng.random() > 0.35:
            gy = int((progress * h * 1.8) % h) if f_rng.random() > 0.5 else f_rng.choice([int(h * 0.03), int(h * 0.94)])
            draw.rectangle([0, gy, w, gy + max(18, h // 32)], fill=dark)
    elif mode in (2, 4):
        bh, step = max(44, int(h * 0.09)), max(56, w // 9)
        bar_c = (165, 168, 174, 245) if mode == 4 else dark
        h_c = (18, 18, 20, 255) if mode == 4 else (240, 238, 230, 220)
        draw.rectangle([0, 0, w, bh], fill=bar_c); draw.rectangle([0, h - bh, w, h], fill=bar_c)
        sh = int((progress * w * 2.2) % step) if mode == 2 else 0
        for x in range(-step + sh, w + step, step):
            draw.rounded_rectangle([x + jx, bh // 4, x + int(step * 0.52) + jx, bh * 3 // 4], radius=6, fill=h_c)
            draw.rounded_rectangle([x + jx, h - bh * 3 // 4, x + int(step * 0.52) + jx, h - bh // 4], radius=6, fill=h_c)
        if mode == 2: draw.line([(w // 2 + jx * 3, bh), (w // 2 + jx * 3, h - bh)], fill=(30, 30, 30, 170), width=2)
    elif mode == 3:
        bw, bh, mask = int(w * 0.07), int(h * 0.06), Image.new("L", (w, h), 255)
        ImageDraw.Draw(mask).rounded_rectangle([bw + jx, bh + jy, w - bw + jx, h - bh + jy], radius=max(40, w // 9), fill=0)
        img = Image.new("RGBA", (w, h), (10, 10, 12, 248)); img.putalpha(mask.filter(ImageFilter.GaussianBlur(3.5)))
        draw = ImageDraw.Draw(img, "RGBA")
    else:
        bw, step = max(65, int(w * 0.18)), max(90, h // 8)
        draw.rectangle([w - bw, 0, w, h], fill=dark); sh = int((progress * h * 4.0) % step)
        for y in range(-step + sh, h + step, step):
            draw.rounded_rectangle([w - int(bw * 0.72), y, w - int(bw * 0.22), y + int(step * 0.52)], radius=10, fill=(245, 245, 245, 215))
        for k, ch in enumerate("KODAK 400TX"): draw.text((18 + jx, 80 + k * 34 + sh // 2), ch, fill=(240, 240, 240, 190))
    for _ in range(f_rng.randint(6, 15)):
        px, py = f_rng.randint(0, w), f_rng.randint(0, h)
        if f_rng.random() > 0.65:
            r = f_rng.randint(6, 22)
            draw.arc([px - r, py - r, px + r, py + r], start=f_rng.randint(0, 180), end=f_rng.randint(190, 350), fill=(255, 250, 220, 185), width=2)
        else:
            draw.ellipse([px, py, px + f_rng.randint(2, 4), py + f_rng.randint(2, 4)], fill=(255, 255, 255, 180))
    return img
