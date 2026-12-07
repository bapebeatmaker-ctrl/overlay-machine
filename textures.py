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
    mask = noise.point(lambda p: 0 if p < int(255 * intensity) else 255)
    return Image.merge("RGBA", (r, g, b, ImageChops.multiply(a, mask)))

def draw_corrugated_cardboard(w, h, rng, rgb):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    dark_c = (max(0, rgb[0] - 85), max(0, rgb[1] - 75), max(0, rgb[2] - 65), 245)
    mid_c, light_c = rgb + (240,), (min(255, rgb[0] + 45), min(255, rgb[1] + 40), min(255, rgb[2] + 35), 245)
    band_h = rng.randint(max(120, h // 6), max(260, h // 3))
    y0 = rng.randint(int(h * 0.1), max(int(h * 0.15), h - band_h - 50))
    draw.rectangle([0, y0, w, y0 + band_h], fill=dark_c)
    layers = rng.randint(2, 4)
    step_y, freq, thick = band_h // layers, rng.uniform(0.025, 0.055), max(6, (band_h // layers) // 7)
    for l_idx in range(layers):
        ly, phase = y0 + l_idx * step_y, rng.uniform(0, 6.28)
        draw.rectangle([0, ly, w, ly + thick], fill=mid_c)
        pts = [(x, ly + step_y * 0.5 + math.sin(x * freq + phase) * step_y * 0.34) for x in range(0, w + 16, 12)]
        draw.line(pts, fill=mid_c, width=thick, joint="curve")
        draw.line([(p[0], p[1] - 2) for p in pts], fill=light_c, width=2, joint="curve")
    draw.rectangle([0, y0 + band_h - thick, w, y0 + band_h], fill=mid_c)
    return fast_erode(img, 0.22)

def draw_crumpled_paper(w, h, rng, rgb):
    sw, sh = max(180, w // 3), max(180, h // 3)
    hm = Image.new("L", (sw, sh), 135)
    d = ImageDraw.Draw(hm)
    for _ in range(rng.randint(75, 130)):
        cx, cy, rad, n = rng.randint(-20, sw + 20), rng.randint(-20, sh + 20), rng.randint(sw // 10, sw // 3), rng.randint(4, 6)
        pts = [(cx + int(math.cos(6.28 * k / n + rng.uniform(-0.3, 0.3)) * rad * rng.uniform(0.5, 1.3)),
                cy + int(math.sin(6.28 * k / n + rng.uniform(-0.3, 0.3)) * rad * rng.uniform(0.5, 1.3))) for k in range(n)]
        shd = rng.randint(70, 210)
        d.polygon(pts, fill=shd, outline=min(255, shd + 45))
    for _ in range(rng.randint(90, 160)):
        x1, y1, ang, ln = rng.randint(0, sw), rng.randint(0, sh), rng.uniform(0, 6.28), rng.randint(15, sw // 3)
        x2, y2 = x1 + int(math.cos(ang) * ln), y1 + int(math.sin(ang) * ln)
        d.line([(x1, y1), (x2, y2)], fill=rng.randint(215, 255), width=1)
        d.line([(x1 + 1, y1 + 1), (x2 + 1, y2 + 1)], fill=rng.randint(40, 95), width=1)
    hm = hm.filter(ImageFilter.GaussianBlur(0.8))
    mix = ImageChops.blend(hm, hm.filter(ImageFilter.EMBOSS), 0.55).resize((w, h), Image.Resampling.BICUBIC)
    final_l = ImageChops.blend(mix, Image.effect_noise((w, h), 14), 0.16)
    ch = [Image.eval(final_l, lambda p, c=c: max(0, min(255, int(c * (0.58 + p / 260.0))))) for c in rgb]
    return Image.merge("RGBA", (*ch, Image.new("L", (w, h), 225)))

def draw_film_frames(w, h, rng, colors_rgb):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c_main = colors_rgb[0] + (245,)
    hw, hh = max(34, w // 15), max(26, h // 28)
    step = hh * 3
    for y in range(-step + rng.randint(0, step), h + step, step):
        draw.rounded_rectangle([int(w * 0.03), y, int(w * 0.03) + hw, y + hh], radius=7, fill=c_main)
    if rng.random() > 0.4:
        fy = rng.randint(int(h * 0.1), int(h * 0.8))
        draw.rectangle([0, fy, w, fy + max(6, h // 120)], fill=c_main)
    if rng.random() > 0.35:
        lk = Image.new("RGBA", (w // 4, h // 4), (0, 0, 0, 0))
        lx, ly, lr = rng.randint(0, w // 4), rng.randint(0, h // 4), rng.randint(w // 8, w // 4)
        ImageDraw.Draw(lk, "RGBA").ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(255, 140, 60, rng.randint(110, 185)))
        img = Image.alpha_composite(img, lk.filter(ImageFilter.GaussianBlur(16)).resize((w, h), Image.Resampling.BILINEAR))
    return img
