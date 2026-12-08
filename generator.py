import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from textures import fast_erode, draw_corrugated_cardboard, draw_crumpled_paper, draw_film_frames
from img_overlay import render_image_overlay

CATEGORIES = [
    "1. Линии и штрихи", "2. Разрывы и рваная бумага", "3. Газета и журналы",
    "4. Царапины и грязь", "5. Пятна и краска", "6. Надписи и буквы",
    "7. Картон", "8. Глитч и помехи", "9. Геометрические фигуры",
    "10. Случайный микс", "11. Из моей картинки (Без фона)",
]
WORDS = ["OVERDRIVE", "RAW TAPE", "VOLTAGE", "ARCHIVE", "DISTORT", "ANALOG", "SIGNAL", "ШУМ", "АРХИВ", "РАЗРЫВ", "ХАОС", "СБОЙ"]

def _font(size):
    for name in ["arialbd.ttf", "impact.ttf", "arial.ttf"]:
        try: return ImageFont.truetype(name, size=max(10, size))
        except OSError: pass
    return ImageFont.load_default()

def _col(rng, colors):
    return rng.choice(colors) + (255,)

def render_single(w, h, cat, seed, colors_rgb, progress=0.5, is_anim=False):
    rng = random.Random(seed)
    colors = list(colors_rgb) or [(255, 255, 255)]
    phase = (float(progress) % 1.0) * math.tau
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if cat == 0:
        for _ in range(rng.randint(5, 12)):
            c, cx, cy, ang = _col(rng, colors), rng.randint(0, w), rng.randint(0, h), rng.uniform(0, math.tau)
            ln, wd = rng.randint(max(30, w // 10), max(60, w // 2)), rng.randint(2, max(5, w // 60))
            pts = [(int(cx + math.cos(ang) * ln * (i / 5) + math.sin(phase + ang) * w * 0.02),
                    int(cy + math.sin(ang) * ln * (i / 5) + math.sin(i * 1.2 + phase) * ln * 0.08)) for i in range(6)]
            draw.line(pts, fill=c, width=wd)
    elif cat == 1:
        y, th = rng.randint(int(h * 0.2), int(h * 0.8)), rng.randint(max(30, h // 18), max(50, h // 5))
        top = [(x, y + rng.randint(-th // 4, th // 4)) for x in range(-20, w + 30, max(8, w // 65))]
        bot = [(x, y + th + rng.randint(-th // 4, th // 4)) for x in range(-20, w + 30, max(8, w // 65))]
        draw.polygon(top + list(reversed(bot)), fill=_col(rng, colors))
        img = fast_erode(img, 0.12)
    elif cat == 2:
        for _ in range(rng.randint(2, 4)):
            bw, bh = rng.randint(max(100, w // 4), max(120, w // 2)), rng.randint(max(130, h // 7), max(180, h // 3))
            blk = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            bd, c = ImageDraw.Draw(blk, "RGBA"), _col(rng, colors)
            bd.text((10, 10), rng.choice(WORDS), fill=c, font=_font(max(18, bw // 10)))
            for r in range(8):
                yy = 15 + bw // 6 + r * max(8, bh // 25)
                if yy < bh - 10: bd.line([(10, yy), (rng.randint(bw // 3, bw - 10), yy)], fill=c, width=2)
            blk = blk.rotate(rng.uniform(-12, 12), expand=True)
            img.alpha_composite(blk, (rng.randint(-bw // 4, max(0, w - bw // 2)), rng.randint(-bh // 4, max(0, h - bh // 2))))
        img = fast_erode(img, 0.15)
    elif cat == 3:
        for _ in range(rng.randint(70, 140)):
            x, y = rng.randint(0, w), rng.randint(0, h)
            draw.line([(x, y), (x + rng.randint(8, w // 12), y + int(math.sin(phase + x * 0.01) * 5))], fill=_col(rng, colors), width=rng.randint(1, 3))
    elif cat == 4:
        for _ in range(rng.randint(4, 9)):
            cx, cy, rad, c = rng.randint(0, w), rng.randint(0, h), rng.randint(max(20, w // 25), max(40, w // 7)), _col(rng, colors)
            pts = [(int(cx + math.cos(math.radians(a)) * rad * rng.uniform(0.65, 1.3)),
                    int(cy + math.sin(math.radians(a)) * rad * rng.uniform(0.65, 1.3))) for a in range(0, 360, 15)]
            draw.polygon(pts, fill=c)
        img = fast_erode(img, 0.18)
    elif cat == 5:
        for _ in range(rng.randint(3, 7)):
            sz = rng.randint(max(30, w // 12), max(60, w // 5))
            blk = Image.new("RGBA", (w, sz * 2), (0, 0, 0, 0))
            ImageDraw.Draw(blk, "RGBA").text((10, 5), rng.choice(WORDS), fill=_col(rng, colors), font=_font(sz))
            rot = blk.rotate(rng.choice([-90, -12, 0, 12, 90]), expand=True)
            img.alpha_composite(rot, (rng.randint(-rot.width // 3, max(0, w - rot.width // 2)), rng.randint(-rot.height // 3, max(0, h - rot.height // 2))))
    elif cat == 6:
        img = draw_corrugated_cardboard(w, h, rng, rng.choice(colors))
    elif cat == 7:
        for _ in range(rng.randint(12, 28)):
            bw, bh = rng.randint(20, w // 4), rng.randint(4, max(8, h // 20))
            x, y = rng.randint(0, max(1, w - bw)), rng.randint(0, max(1, h - bh))
            draw.rectangle([x, y, x + bw, y + bh], fill=_col(rng, colors))
    elif cat == 8:
        for _ in range(rng.randint(6, 15)):
            cx, cy, sz = rng.randint(0, w), rng.randint(0, h), rng.randint(20, w // 6)
            draw.rectangle([cx, cy, cx + sz, cy + sz], outline=_col(rng, colors), width=3)
    elif cat == 9:
        for idx, c_i in enumerate(rng.sample(range(9), rng.randint(3, 5))):
            img = Image.alpha_composite(img, render_single(w, h, c_i, seed + idx * 137, colors, progress, is_anim))
    elif cat == 10:
        img = render_image_overlay(w, h, seed, progress)
    return img

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
