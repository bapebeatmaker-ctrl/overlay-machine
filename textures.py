import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

CATEGORIES = [
    "1. Линии и маркеры",
    "2. Бумага, газета и срез картона",
    "3. Плёнка и кадры",
    "4. Пыль",
    "5. Царапины",
    "6. Краска, пятна и аэрозоль",
    "7. Буквы и надписи (EN)",
    "8. Глитч и помехи",
    "9. Случайный микс"
]

def fast_erode(img, intensity=0.32):
    w, h = img.size
    noise = Image.effect_noise((max(4, w // 4), max(4, h // 4)), 90).resize((w, h), Image.Resampling.NEAREST)
    r, g, b, a = img.split()
    thresh = int(255 * intensity)
    mask = noise.point(lambda p: 0 if p < thresh else 255)
    return Image.merge("RGBA", (r, g, b, ImageChops.multiply(a, mask)))

def draw_corrugated_cardboard(w, h, rng, rgb):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    dark_c = (max(0, rgb[0] - 85), max(0, rgb[1] - 75), max(0, rgb[2] - 65), 245)
    mid_c = (rgb[0], rgb[1], rgb[2], 240)
    light_c = (min(255, rgb[0] + 45), min(255, rgb[1] + 40), min(255, rgb[2] + 35), 245)

    band_h = rng.randint(max(120, h // 6), max(260, h // 3))
    y0 = rng.randint(int(h * 0.1), max(int(h * 0.15), h - band_h - 50))
    draw.rectangle([0, y0, w, y0 + band_h], fill=dark_c)

    layers = rng.randint(2, 4)
    step_y = band_h // layers
    freq = rng.uniform(0.025, 0.055)
    amp = step_y * 0.34
    thick = max(6, step_y // 7)

    for l_idx in range(layers):
        ly = y0 + l_idx * step_y
        draw.rectangle([0, ly, w, ly + thick], fill=mid_c)
        draw.line([(0, ly), (w, ly)], fill=light_c, width=2)
        phase = rng.uniform(0, 6.28)
        pts = [(x, ly + step_y * 0.5 + math.sin(x * freq + phase) * amp) for x in range(0, w + 16, 12)]
        draw.line(pts, fill=mid_c, width=thick, joint="curve")
        draw.line([(p[0], p[1] - 2) for p in pts], fill=light_c, width=2, joint="curve")

    draw.rectangle([0, y0 + band_h - thick, w, y0 + band_h], fill=mid_c)
    return fast_erode(img, 0.22)

def draw_crumpled_paper(w, h, rng, rgb):
    sw, sh = max(64, w // 8), max(64, h // 8)
    hm = Image.new("L", (sw, sh), 128)
    d = ImageDraw.Draw(hm)
    for _ in range(rng.randint(30, 50)):
        d.polygon([(rng.randint(-15, sw + 15), rng.randint(-15, sh + 15)) for _ in range(3)], fill=rng.randint(45, 215))
    emb = hm.filter(ImageFilter.GaussianBlur(3.0)).filter(ImageFilter.EMBOSS).resize((w, h), Image.Resampling.BILINEAR)
    shd = ImageChops.blend(emb, Image.effect_noise((w, h), 16), 0.2)
    ch = [Image.eval(shd, lambda p, c=c: max(0, min(255, int(c * (0.45 + p / 195.0))))) for c in rgb]
    return Image.merge("RGBA", (*ch, Image.new("L", (w, h), 205)))

def draw_film_frames(w, h, rng, colors_rgb):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c_main = colors_rgb[0] + (245,)
    hw, hh = max(34, w // 15), max(26, h // 28)
    step = hh * 3
    off = rng.randint(0, step)
    for y in range(-step + off, h + step, step):
        draw.rounded_rectangle([int(w * 0.03), y, int(w * 0.03) + hw, y + hh], radius=7, fill=c_main)
    if rng.random() > 0.4:
        frame_y = rng.randint(int(h * 0.1), int(h * 0.8))
        draw.rectangle([0, frame_y, w, frame_y + max(6, h // 120)], fill=c_main)
    if rng.random() > 0.35:
        lk = Image.new("RGBA", (w // 4, h // 4), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lk, "RGBA")
        lx, ly = rng.randint(0, w // 4), rng.randint(0, h // 4)
        lr = rng.randint(w // 8, w // 4)
        ld.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(255, 140, 60, rng.randint(110, 185)))
        img = Image.alpha_composite(img, lk.filter(ImageFilter.GaussianBlur(16)).resize((w, h), Image.Resampling.BILINEAR))
    return img
