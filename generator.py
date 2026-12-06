import random
import math
from PIL import Image, ImageDraw, ImageFont

CATEGORIES = [
    "1. Линии и штрихи",
    "2. Разрывы и рваная бумага",
    "3. Газета и журналы",
    "4. Царапины и грязь",
    "5. Пятна и краска",
    "6. Надписи и буквы",
    "7. Картон",
    "8. Глитч и помехи",
    "9. Геометрические фигуры",
    "10. Случайный микс"
]


def render_single(w, h, cat_index, seed, colors_rgb, progress=0.5, is_anim=False):
    rng = random.Random(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if cat_index == 9:
        for i, sc in enumerate(rng.sample(range(9), 3)):
            layer = render_single(w, h, sc, seed + (i + 1) * 31, colors_rgb, progress, is_anim)
            img = Image.alpha_composite(img, layer)
        return img

    fade = 1.0
    if is_anim:
        if progress < 0.15:
            fade = progress / 0.15
        elif progress > 0.85:
            fade = (1.0 - progress) / 0.15
        fade = max(0.05, min(1.0, fade))

    colors = [c + (int(rng.randint(180, 255) * fade),) for c in colors_rgb]
    sx = int(math.sin(progress * math.pi * 2) * (w * 0.04)) if is_anim else 0
    sy = int(math.cos(progress * math.pi * 2) * (h * 0.04)) if is_anim else 0
    df = (1.0 + 0.08 * math.sin(progress * math.pi * 4)) if is_anim else 1.0

    if cat_index == 0:
        for _ in range(rng.randint(18, 38)):
            x1, y1 = rng.randint(0, w) + sx, rng.randint(0, h) + sy
            ln = int(rng.randint(int(w * 0.12), int(w * 0.55)) * df)
            ang = rng.uniform(0, math.pi * 2) + (progress * 0.6 if is_anim else 0)
            draw.line([(x1, y1), (x1 + int(math.cos(ang) * ln), y1 + int(math.sin(ang) * ln))],
                      fill=rng.choice(colors), width=rng.randint(2, max(4, w // 130)))

    elif cat_index == 1:
        ey = int(h * rng.uniform(0.25, 0.75)) + sy
        pts = [(0, ey)] + [(x, ey + int(rng.randint(-38, 38) * df)) for x in range(0, w + 40, 28)] + [(w, h), (0, h)]
        draw.polygon(pts, fill=colors[0])
        draw.line(pts[:-2], fill=(245, 245, 245, int(240 * fade)), width=max(6, w // 95))

    elif cat_index == 2:
        for _ in range(rng.randint(3, 6)):
            bx, by = rng.randint(int(w * 0.05), int(w * 0.48)) + sx, rng.randint(int(h * 0.05), int(h * 0.58)) + sy
            bw, bh = int(rng.randint(int(w * 0.3), int(w * 0.48)) * df), int(rng.randint(int(h * 0.15), int(h * 0.32)) * df)
            draw.rectangle([bx, by, bx + bw, by + bh], fill=(235, 230, 215, int(235 * fade)), outline=colors[0], width=4)
            for row in range(by + 20, by + bh - 15, 18):
                draw.line([(bx + 15, row), (bx + bw - 15, row)], fill=(40, 40, 40, int(200 * fade)), width=6)

    elif cat_index == 3:
        for _ in range(rng.randint(90, 190)):
            px = (rng.randint(0, w) + int(progress * w * 0.35)) % w
            py = (rng.randint(0, h) + int(progress * h * 0.25)) % h
            r = rng.randint(1, max(3, w // 240))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=rng.choice(colors))
        for _ in range(rng.randint(10, 22)):
            x1, y1 = rng.randint(0, w), rng.randint(0, h)
            draw.line([(x1, y1), (x1 + rng.randint(-130, 130), y1 + rng.randint(-260, 260))], fill=colors[0], width=2)

    elif cat_index == 4:
        for _ in range(rng.randint(6, 14)):
            cx, cy = rng.randint(int(w * 0.1), int(w * 0.9)) + sx, rng.randint(int(h * 0.1), int(h * 0.9)) + sy
            br = int(rng.randint(int(w * 0.04), int(w * 0.14)) * df)
            poly = [(cx + math.cos(math.radians(a)) * br * rng.uniform(0.6, 1.35),
                     cy + math.sin(math.radians(a)) * br * rng.uniform(0.6, 1.35)) for a in range(0, 360, 20)]
            draw.polygon(poly, fill=rng.choice(colors))

    elif cat_index == 5:
        words = ["REC //", "RAW", "SCENE 01", "NO SIGNAL", "DRAFT", "2026", "CUT", "EDIT", "FRAME"]
        try:
            font = ImageFont.truetype("arialbd.ttf", size=max(32, int((w // 14) * df)))
        except Exception:
            font = ImageFont.load_default()
        for _ in range(rng.randint(4, 9)):
            draw.text((rng.randint(int(w * 0.05), int(w * 0.62)) + sx, rng.randint(int(h * 0.05), int(h * 0.85)) + sy),
                      rng.choice(words), fill=rng.choice(colors), font=font)

    elif cat_index == 6:
        bx, by = int(w * 0.1) + sx, int(h * 0.15) + sy
        bw, bh = int(w * 0.8 * df), int(h * 0.7 * df)
        draw.rectangle([bx, by, bx + bw, by + bh], fill=(185, 145, 95, int(225 * fade)),
                       outline=(120, 85, 45, int(255 * fade)), width=8)
        for yl in range(by + 15, by + bh - 15, 24):
            draw.line([(bx + 10, yl), (bx + bw - 10, yl)], fill=(150, 110, 65, int(120 * fade)), width=4)

    elif cat_index == 7:
        for _ in range(rng.randint(18, 38)):
            gx = (rng.randint(0, w) + int(math.sin(progress * 25) * 40)) % w
            gy = (rng.randint(0, h) + int(progress * h)) % h
            draw.rectangle([gx, gy, gx + rng.randint(int(w * 0.1), int(w * 0.7)), gy + rng.randint(4, max(12, h // 55))],
                           fill=rng.choice(colors))

    elif cat_index == 8:
        for _ in range(rng.randint(7, 16)):
            gx, gy = rng.randint(int(w * 0.1), int(w * 0.8)) + sx, rng.randint(int(h * 0.1), int(h * 0.8)) + sy
            sz = int(rng.randint(int(w * 0.06), int(w * 0.22)) * df)
            sh = rng.choice(["rect", "circle", "tri"])
            c = rng.choice(colors)
            if sh == "rect":
                draw.rectangle([gx, gy, gx + sz, gy + sz], outline=c, width=6)
            elif sh == "circle":
                draw.ellipse([gx, gy, gx + sz, gy + sz], outline=c, width=6)
            else:
                draw.polygon([(gx, gy + sz), (gx + sz // 2, gy), (gx + sz, gy + sz)], outline=c, width=6)

    return img


def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat_i in enumerate(cat_indices):
        layer = render_single(w, h, cat_i, seed + idx * 53, colors_rgb, progress, is_anim)
        base = Image.alpha_composite(base, layer)
    return base
