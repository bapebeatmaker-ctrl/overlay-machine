import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

CATEGORIES = [
    "1. Меловые линии и маркер",
    "2. Разрывы и мятая бумага",
    "3. Газета и журналы (Ксерокс)",
    "4. Плёнка, пыль, царапины и растр",
    "5. Пятна и краска",
    "6. Надписи и буквы (Zine/Grunge)",
    "7. Картон и мятая текстура",
    "8. Глитч и помехи",
    "9. Геометрические фигуры",
    "10. Случайный микс (Stop-Motion)"
]

def erode_img(img, intensity=0.35):
    w, h = img.size
    noise = Image.effect_noise((max(2, w // 2), max(2, h // 2)), 95).resize((w, h), Image.Resampling.NEAREST)
    r, g, b, a = img.split()
    nb, ab = noise.tobytes(), bytearray(a.tobytes())
    tr = int(255 * intensity)
    for i in range(0, len(ab), 3):
        if ab[i] > 0 and nb[i] < tr:
            ab[i] = 0
            if i + 1 < len(ab):
                ab[i + 1] = 0
    return Image.merge("RGBA", (r, g, b, Image.frombytes("L", (w, h), bytes(ab))))

def make_paper(w, h, rng, rgb, alpha=205):
    sw, sh = max(64, w // 6), max(64, h // 6)
    hm = Image.new("L", (sw, sh), 128)
    d = ImageDraw.Draw(hm)
    for _ in range(rng.randint(35, 65)):
        d.polygon([(rng.randint(-20, sw + 20), rng.randint(-20, sh + 20)) for _ in range(3)], fill=rng.randint(40, 220))
    for _ in range(rng.randint(25, 45)):
        x1, y1 = rng.randint(0, sw), rng.randint(0, sh)
        d.line([(x1, y1), (x1 + rng.randint(-sw // 2, sw // 2), y1 + rng.randint(-sh // 2, sh // 2))], fill=rng.randint(180, 255), width=rng.randint(1, 3))
    emb = hm.filter(ImageFilter.GaussianBlur(3.5)).filter(ImageFilter.EMBOSS).resize((w, h), Image.Resampling.BILINEAR)
    shd = ImageChops.blend(emb, Image.effect_noise((w, h), 18), 0.22)
    ch = [Image.eval(shd, lambda p, c=c: max(0, min(255, int(c * (0.45 + p / 195.0))))) for c in rgb]
    return Image.merge("RGBA", (*ch, Image.new("L", (w, h), alpha)))

def draw_film_and_dust(w, h, rng, cols, colors_rgb, progress):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c = rng.choice(cols)
    sub = rng.choice(["film", "dust", "crumbs", "mesh", "dots"])
    if sub == "film":
        for _ in range(rng.randint(1, 3)):
            ly = rng.randint(int(h * 0.05), int(h * 0.95))
            draw.line([(0, ly), (w, ly + rng.randint(-4, 4))], fill=c, width=rng.randint(2, 4))
        for _ in range(rng.randint(18, 35)):
            px, py, r = rng.randint(0, w), rng.randint(0, h), rng.randint(2, max(5, w // 180))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=c)
    elif sub == "dust":
        for _ in range(rng.randint(45, 95)):
            px, py = rng.randint(0, w), rng.randint(0, h)
            if rng.random() > 0.8:
                draw.line([(px, py), (px + rng.randint(-25, 25), py + rng.randint(-25, 25))], fill=c, width=2)
            else:
                r = rng.randint(1, 3)
                draw.ellipse([px - r, py - r, px + r, py + r], fill=c)
    elif sub == "crumbs":
        for _ in range(rng.randint(25, 50)):
            cx, cy, rad = rng.randint(0, w), rng.randint(0, h), rng.randint(max(4, w // 160), max(14, w // 65))
            draw.polygon([(cx + math.cos(a) * rad * rng.uniform(0.3, 1.4), cy + math.sin(a) * rad * rng.uniform(0.3, 1.4)) for a in [0, 1.1, 2.2, 3.4, 4.7, 5.6]], fill=c)
        img = erode_img(img, 0.35)
    elif sub == "mesh":
        step = max(12, w // 65)
        for y in range(0, h, step):
            off = (y // step % 2) * (step // 2)
            for x in range(off, w, step):
                wv = 0.5 + 0.5 * math.sin(x * 0.008 + progress * 6.0) * math.cos(y * 0.008 - progress * 4.0)
                r = max(2, step // 3)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=colors_rgb[0] + (int(60 + 180 * wv),))
    else:
        step = max(28, w // 18)
        for y in range(0, h + step, step):
            for x in range(0, w + step, step):
                if rng.random() > 0.18:
                    r = int(step * rng.uniform(0.28, 0.46))
                    draw.ellipse([x - r, y - r, x + r, y + r], fill=c)
        img = erode_img(img, 0.38)
    return img
