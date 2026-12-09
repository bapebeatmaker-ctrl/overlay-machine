import math, random
from PIL import Image, ImageDraw

def draw_wood_overlay(w, h, rng, progress=0.5, is_anim=False):
    step_seed = int(rng.randint(1, 99999) + (int(progress * 8.0) * 6151 if is_anim else 0))
    r = random.Random(step_seed)
    species = r.randint(0, 4)

    if species == 0:
        # 1. Сосновая крупночешуйчатая кора (красно-бурые пластины с глубокими тенями)
        sheet = Image.new("RGBA", (w, h), (96, 56, 38, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for _ in range(r.randint(28, 55)):
            px, py = r.randint(0, w), r.randint(0, h)
            pw, ph = r.randint(max(36, w // 14), max(95, w // 6)), r.randint(max(70, h // 10), max(180, h // 5))
            pts = [(px + r.randint(-12, 12), py), (px + pw + r.randint(-12, 12), py + 15),
                   (px + pw + r.randint(-12, 12), py + ph), (px + r.randint(-12, 12), py + ph - 15)]
            sd.polygon([(x + 6, y + 6) for x, y in pts], fill=(42, 22, 14, 240))
            sd.polygon(pts, fill=r.choice([(148, 88, 58, 255), (168, 104, 68, 255), (126, 72, 48, 255)]), outline=(62, 34, 22, 255))
    elif species == 1:
        # 2. Берёзовая береста (светлая кора с крупными чёрными трещинами и чечевичками)
        sheet = Image.new("RGBA", (w, h), (226, 222, 214, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for _ in range(r.randint(40, 80)):
            bx, by = r.randint(0, w), r.randint(0, h)
            bw, bh = r.randint(max(45, w // 12), max(140, w // 5)), r.randint(6, 18)
            sd.polygon([(bx, by + bh // 2), (bx + bw // 3, by), (bx + bw, by + bh // 2), (bx + bw // 2, by + bh)], fill=(28, 26, 24, 245))
    elif species == 2:
        # 3. Старый дуб с жёлто-оранжевым лишайником и глубокими бороздами
        sheet = Image.new("RGBA", (w, h), (88, 82, 74, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for x in range(0, w, max(28, w // 18)):
            pts = [(x + r.randint(-14, 14), y) for y in range(0, h + 40, max(45, h // 12))]
            sd.line(pts, fill=(32, 28, 24, 255), width=r.randint(6, 14))
            sd.line([(px + 5, py) for px, py in pts], fill=(128, 120, 108, 230), width=r.randint(3, 7))
        for _ in range(r.randint(12, 26)):
            lx, ly, lr = r.randint(0, w), r.randint(0, h), r.randint(max(24, w // 22), max(65, w // 10))
            sd.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=r.choice([(226, 174, 24, 235), (235, 134, 22, 230)]))
    elif species == 3:
        # 4. Лесной ствол с бархатным зелёным мхом
        sheet = Image.new("RGBA", (w, h), (76, 68, 58, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for _ in range(r.randint(14, 28)):
            mx, my, mr = r.randint(0, w), r.randint(0, h), r.randint(max(35, w // 15), max(110, w // 6))
            sd.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=r.choice([(52, 118, 34, 240), (74, 148, 42, 235), (38, 92, 26, 245)]))
    else:
        # 5. Тёплая древесина с крупными волокнами и сучком
        sheet = Image.new("RGBA", (w, h), (176, 138, 96, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        kx, ky = r.randint(int(w * 0.25), int(w * 0.75)), r.randint(int(h * 0.25), int(h * 0.75))
        for kr in range(max(180, max(w, h) // 3), 12, -16):
            sd.ellipse([kx - kr, ky - int(kr * 1.45), kx + kr, ky + int(kr * 1.45)], outline=(112, 78, 46, 220), width=5)
        sd.ellipse([kx - 18, ky - 28, kx + 18, ky + 28], fill=(48, 30, 18, 255))

    mask, st = Image.new("L", (w, h), 0), r.randint(0, 3)
    md = ImageDraw.Draw(mask)
    if st == 0:
        c, cw, ch = r.randint(0, 3), int(w * 0.68), int(h * 0.45)
        polys = [[(0, 0), (cw, 0), (int(cw * 0.55), int(ch * 0.65)), (0, ch)], [(w, 0), (w - cw, 0), (w - int(cw * 0.55), int(ch * 0.65)), (w, ch)],
                 [(0, h), (cw, h), (int(cw * 0.55), h - int(ch * 0.65)), (0, h - ch)], [(w, h), (w - cw, h), (w - int(cw * 0.55), h - int(ch * 0.65)), (w, h - ch)]]
        md.polygon(polys[c], fill=255)
    elif st == 1:
        y1, y2, th = r.randint(int(h * 0.1), int(h * 0.65)), r.randint(int(h * 0.1), int(h * 0.65)), r.randint(max(115, h // 6), max(210, h // 3))
        md.polygon([(-20, y1), (w + 20, y2), (w + 20, y2 + th), (-20, y1 + th)], fill=255)
    elif st == 2:
        bw, bh = int(w * 0.13), int(h * 0.10); md.rectangle([0, 0, w, h], fill=255); md.rectangle([bw, bh, w - bw, h - bh], fill=0)
    else:
        x0, vw = r.choice([0, w - int(w * 0.35)]), int(w * 0.35)
        md.polygon([(x0 + r.randint(-12, 12), y) for y in range(0, h + 30, 35)] + list(reversed([(x0 + vw + r.randint(-12, 12), y) for y in range(0, h + 30, 35)])), fill=255)
    sheet.putalpha(mask)
    return sheet
