import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from textures import fast_erode, draw_corrugated_cardboard, draw_crumpled_paper, draw_film_frames
from img_overlay import render_image_overlay

CATEGORIES = [
    "1. Линии и маркеры",
    "2. Картон (12 фактур и разные формы)",
    "3. Мятая бумага (Stop-Motion Фон)",
    "4. Плёнка и кадры",
    "5. Пыль и царапины",
    "6. Краска, пятна и аэрозоль",
    "7. Буквы и надписи",
    "8. Глитч и помехи",
    "9. Случайный микс",
    "10. Из моей картинки (Без фона)",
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
        # Прозрачный оверлей картона (12 фактур и разные формы)
        img = draw_corrugated_cardboard(w, h, rng, rng.choice(colors))
    elif cat == 2:
        # Непрозрачный полноэкранный Stop-Motion фон мятой бумаги
        img = draw_crumpled_paper(w, h, rng, rng.choice(colors), progress)
    elif cat == 3:
        img = draw_film_frames(w, h, rng, rng.choice(colors), progress)
    elif cat == 4:
        for _ in range(rng.randint(55, 110)):
            x, y = rng.randint(0, w), rng.randint(0, h)
            if rng.random() > 0.45:
                draw.line([(x, y), (x + rng.randint(12, w // 8), y + rng.randint(-15, 15))], fill=_col(rng, colors), width=rng.randint(1, 3))
            else:
                r = rng.randint(1, 3)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=_col(rng, colors))
    elif cat == 5:
        for _ in range(rng.randint(4, 9)):
            cx, cy, rad, c = rng.randint(0, w), rng.randint(0, h), rng.randint(max(20, w // 25), max(40, w // 7)), _col(rng, colors)
            pts = [(int(cx + math.cos(math.radians(a)) * rad * rng.uniform(0.65, 1.3)),
                    int(cy + math.sin(math.radians(a)) * rad * rng.uniform(0.65, 1.3))) for a in range(0, 360, 15)]
            draw.polygon(pts, fill=c)
        img = fast_erode(img, 0.18)
    elif cat == 6:
        for _ in range(rng.randint(3, 7)):
            sz = rng.randint(max(30, w // 12), max(60, w // 5))
            blk = Image.new("RGBA", (w, sz * 2), (0, 0, 0, 0))
            ImageDraw.Draw(blk, "RGBA").text((10, 5), rng.choice(WORDS), fill=_col(rng, colors), font=_font(sz))
            rot = blk.rotate(rng.choice([-90, -12, 0, 12, 90]), expand=True)
            img.alpha_composite(rot, (rng.randint(-rot.width // 3, max(0, w - rot.width // 2)), rng.randint(-rot.height // 3, max(0, h - rot.height // 2))))
    elif cat == 7:
        for _ in range(rng.randint(12, 28)):
            bw, bh = rng.randint(20, w // 4), rng.randint(4, max(8, h // 20))
            x, y = rng.randint(0, max(1, w - bw)), rng.randint(0, max(1, h - bh))
            draw.rectangle([x, y, x + bw, y + bh], fill=_col(rng, colors))
    elif cat == 8:
        for idx, c_i in enumerate(rng.sample([0, 1, 3, 4, 5, 6, 7], rng.randint(3, 4))):
            img = Image.alpha_composite(img, render_single(w, h, c_i, seed + idx * 137, colors, progress, is_anim))
    elif cat == 9:
        img = render_image_overlay(w, h, seed, progress)
    return img

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
