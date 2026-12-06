import random
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from textures import CATEGORIES, erode_img, make_paper, draw_film_and_dust

def render_single(w, h, cat_index, seed, colors_rgb, progress=0.5, is_anim=False):
    st_seed = seed + (int(progress * 20) * 97 if is_anim else 0)
    rng = random.Random(st_seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cols = [c + (255,) for c in colors_rgb]

    if cat_index == 9:
        for i, sc in enumerate(rng.sample([0, 1, 2, 3, 5, 7], 3)):
            img = Image.alpha_composite(img, render_single(w, h, sc, st_seed + (i + 1) * 41, colors_rgb, progress, False))
        return img

    if cat_index == 0:
        c = rng.choice(cols)
        for _ in range(rng.randint(2, 5)):
            pts, cx, cy, ang = [], rng.randint(0, w), rng.randint(0, h), rng.uniform(0, math.pi * 2)
            for _ in range(rng.randint(6, 14)):
                pts.append((cx, cy))
                ang += rng.uniform(-0.85, 0.85)
                dist = rng.randint(int(w * 0.08), int(w * 0.25))
                cx, cy = cx + int(math.cos(ang) * dist), cy + int(math.sin(ang) * dist)
            br = max(14, w // 32)
            for idx_p in range(len(pts) - 1):
                x1, y1, x2, y2 = *pts[idx_p], *pts[idx_p + 1]
                steps = max(10, int(math.hypot(x2 - x1, y2 - y1) / 4))
                for s in range(steps):
                    px, py = int(x1 + (x2 - x1) * (s / steps)), int(y1 + (y2 - y1) * (s / steps))
                    for _ in range(18):
                        ox, oy, sz = int(rng.gauss(0, br * 0.45)), int(rng.gauss(0, br * 0.45)), rng.randint(1, max(3, w // 260))
                        draw.rectangle([px + ox, py + oy, px + ox + sz, py + oy + sz], fill=c)
        for _ in range(160):
            sx, sy = rng.randint(0, w), rng.randint(0, h)
            draw.rectangle([sx, sy, sx + rng.randint(1, 3), sy + rng.randint(1, 3)], fill=c)

    elif cat_index == 1:
        for li in range(rng.randint(2, 3)):
            ptex = make_paper(w, h, rng, colors_rgb[li % len(colors_rgb)], 250)
            mask = Image.new("L", (w, h), 0)
            ey = int(h * rng.uniform(0.2, 0.8))
            pts = [(0, ey)] + [(x, ey + rng.randint(-60, 60)) for x in range(0, w + 40, 20)] + [(w, h), (0, h)]
            ImageDraw.Draw(mask).polygon(pts, fill=255)
            ptex.putalpha(mask)
            img = Image.alpha_composite(img, ptex)
            draw.line(pts[:-2], fill=(245, 245, 245, 245), width=max(8, w // 75))

    elif cat_index == 2:
        pool = ["APPROVES MOTION", "SPECIAL REPORT", "NEW YORK", "OFFICE", "ARCHIVE 1998", "DAILY NEWS", "MARKET", "EDITION"]
        try:
            fb = ImageFont.truetype("arialbd.ttf", size=max(48, w // 9))
        except Exception:
            fb = ImageFont.load_default()
        for _ in range(rng.randint(6, 12)):
            c = rng.choice(cols)
            bx, by = rng.randint(-int(w * 0.1), int(w * 0.65)), rng.randint(-int(h * 0.1), int(h * 0.75))
            bw, bh = rng.randint(int(w * 0.35), int(w * 0.75)), rng.randint(int(h * 0.15), int(h * 0.4))
            blk = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            bd = ImageDraw.Draw(blk, "RGBA")
            bd.rectangle([0, 0, bw, bh], outline=c, width=4)
            bd.text((12, 10), rng.choice(pool), fill=c, font=fb)
            for ry in range(max(65, bh // 3), bh - 12, 16):
                bd.line([(12, ry), (bw - 12, ry)], fill=c, width=5)
            img.alpha_composite(blk.rotate(rng.choice([-15, -8, 0, 6, 14, 90]), expand=True), (max(0, bx), max(0, by)))
        img = erode_img(img, 0.34)

    elif cat_index == 3:
        img = draw_film_and_dust(w, h, rng, cols, colors_rgb, progress)

    elif cat_index == 4:
        for _ in range(rng.randint(8, 16)):
            c, cx, cy, br = rng.choice(cols), rng.randint(0, w), rng.randint(0, h), rng.randint(int(w * 0.06), int(w * 0.22))
            draw.polygon([(cx + math.cos(math.radians(a)) * br * rng.uniform(0.5, 1.4), cy + math.sin(math.radians(a)) * br * rng.uniform(0.5, 1.4)) for a in range(0, 360, 18)], fill=c)
        img = erode_img(img, 0.3)

    elif cat_index == 5:
        phrases = ["GRUNGE", "STOP", "CREATIVITY", "NO SIGNAL", "RAW", "BREAK", "STREET", "URBAN", "2026", "XEROX"]
        for _ in range(rng.randint(6, 12)):
            c, fsize = rng.choice(cols), rng.randint(max(65, w // 8), max(140, w // 4))
            try:
                font = ImageFont.truetype("arialbd.ttf", size=fsize)
            except Exception:
                font = ImageFont.load_default()
            txt = rng.choice(phrases) if rng.random() > 0.35 else rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
            tb = Image.new("RGBA", (w, fsize * 2), (0, 0, 0, 0))
            td = ImageDraw.Draw(tb, "RGBA")
            if rng.random() > 0.55:
                td.rectangle([10, 10, min(w - 20, len(txt) * int(fsize * 0.65) + 30), int(fsize * 1.3)], fill=c)
                td.text((20, 12), txt, fill=(0, 0, 0, 0), font=font)
            else:
                td.text((20, 12), txt, fill=c, font=font)
            img.alpha_composite(tb.rotate(rng.choice([-90, -18, -8, 0, 7, 16, 90]), expand=True), (rng.randint(-int(w * 0.2), int(w * 0.55)), rng.randint(-int(h * 0.1), int(h * 0.78))))
        img = erode_img(img, 0.36)

    elif cat_index == 6:
        img = make_paper(w, h, rng, colors_rgb[0], alpha=195)

    elif cat_index == 7:
        for _ in range(rng.randint(20, 45)):
            c, gy, gh = rng.choice(cols), rng.randint(0, h), rng.randint(max(8, h // 90), max(35, h // 22))
            draw.rectangle([rng.randint(-100, w // 2), gy, rng.randint(w // 2, w + 100), gy + gh], fill=c)
        img = erode_img(img, 0.4)

    elif cat_index == 8:
        for _ in range(rng.randint(5, 12)):
            c, gx, gy, sz = rng.choice(cols), rng.randint(0, int(w * 0.75)), rng.randint(0, int(h * 0.8)), rng.randint(int(w * 0.15), int(w * 0.45))
            if rng.random() > 0.5:
                draw.ellipse([gx, gy, gx + sz, gy + sz], outline=c, width=max(14, w // 35))
            else:
                draw.rectangle([gx, gy, gx + sz, gy + sz], outline=c, width=max(14, w // 35))
        img = erode_img(img, 0.32)

    if is_anim and cat_index not in [3, 6] and rng.random() > 0.65:
        img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(1.5, 4.0)))
    return img

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat_i in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat_i, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
