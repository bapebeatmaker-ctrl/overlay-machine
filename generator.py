import random
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from textures import CATEGORIES, fast_erode, draw_corrugated_cardboard, draw_crumpled_paper, draw_film_frames

WORDS_EN = ["OVERDRIVE", "RAW TAPE", "VOLTAGE", "ARCHIVE", "DISTORT", "ANALOG", "SYSTEM", "FREQUENCY", "CONCRETE", "NOISE"]
FONTS_LIST = ["impact.ttf", "arialbd.ttf", "courbd.ttf", "georgiab.ttf", "trebucbd.ttf"]

def render_single(w, h, cat_index, seed, colors_rgb, progress=0.5, is_anim=False):
    st_seed = seed + (int(progress * 16) * 97 if is_anim else 0)
    rng = random.Random(st_seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cols = [c + (255,) for c in colors_rgb]

    if cat_index == 8:
        for i, sc in enumerate(rng.sample(range(8), 3)):
            img = Image.alpha_composite(img, render_single(w, h, sc, st_seed + (i + 1) * 41, colors_rgb, progress, False))
        return img

    if cat_index == 0:
        c = rng.choice(cols)
        for _ in range(rng.randint(4, 9)):
            pts, cx, cy, ang = [], rng.randint(0, w), rng.randint(0, h), rng.uniform(0, math.pi * 2)
            for _ in range(rng.randint(3, 7)):
                pts.append((cx, cy))
                ang += rng.uniform(-0.85, 0.85)
                dist = rng.randint(int(w * 0.08), int(w * 0.28))
                cx, cy = cx + int(math.cos(ang) * dist), cy + int(math.sin(ang) * dist)
            draw.line(pts, fill=c, width=rng.randint(max(10, w // 48), max(24, w // 22)), joint="curve")
        img = fast_erode(img, 0.34)

    elif cat_index == 1:
        mode = rng.choice(["cardboard", "paper", "news"])
        if mode == "cardboard":
            img = draw_corrugated_cardboard(w, h, rng, colors_rgb[0])
        elif mode == "paper":
            img = draw_crumpled_paper(w, h, rng, colors_rgb[0])
        else:
            try:
                fb = ImageFont.truetype("georgiab.ttf", size=max(42, w // 10))
            except Exception:
                fb = ImageFont.load_default()
            for _ in range(rng.randint(5, 9)):
                c = rng.choice(cols)
                bx, by = rng.randint(0, int(w * 0.55)), rng.randint(0, int(h * 0.7))
                bw, bh = rng.randint(int(w * 0.35), int(w * 0.7)), rng.randint(int(h * 0.14), int(h * 0.32))
                blk = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
                bd = ImageDraw.Draw(blk, "RGBA")
                bd.rectangle([0, 0, bw, bh], outline=c, width=4)
                bd.text((12, 10), rng.choice(WORDS_EN), fill=c, font=fb)
                for ry in range(max(60, bh // 3), bh - 12, 16):
                    bd.line([(12, ry), (bw - 12, ry)], fill=c, width=4)
                img.alpha_composite(blk.rotate(rng.choice([-12, 0, 8, 90]), expand=True), (bx, by))
            img = fast_erode(img, 0.32)

    elif cat_index == 2:
        img = draw_film_frames(w, h, rng, colors_rgb)

    elif cat_index == 3:
        c = rng.choice(cols)
        for _ in range(rng.randint(55, 110)):
            px, py = rng.randint(0, w), rng.randint(0, h)
            if rng.random() > 0.82:
                draw.line([(px, py), (px + rng.randint(-22, 22), py + rng.randint(-22, 22))], fill=c, width=2)
            else:
                r = rng.randint(1, max(4, w // 220))
                draw.ellipse([px - r, py - r, px + r, py + r], fill=c)

    elif cat_index == 4:
        c = rng.choice(cols)
        for _ in range(rng.randint(4, 12)):
            if rng.random() > 0.45:
                vx = rng.randint(0, w)
                draw.line([(vx, 0), (vx + rng.randint(-8, 8), h)], fill=c, width=rng.randint(1, 3))
            else:
                hy = rng.randint(0, h)
                draw.line([(0, hy), (w, hy + rng.randint(-6, 6))], fill=c, width=rng.randint(1, 3))
        for _ in range(rng.randint(8, 18)):
            x1, y1 = rng.randint(0, w), rng.randint(0, h)
            draw.line([(x1, y1), (x1 + rng.randint(-60, 60), y1 + rng.randint(-140, 140))], fill=c, width=2)

    elif cat_index == 5:
        for _ in range(rng.randint(5, 10)):
            c = rng.choice(cols)
            cx, cy = rng.randint(int(w * 0.1), int(w * 0.9)), rng.randint(int(h * 0.1), int(h * 0.9))
            br = rng.randint(int(w * 0.05), int(w * 0.18))
            poly = [(cx + math.cos(math.radians(a)) * br * rng.uniform(0.5, 1.35),
                     cy + math.sin(math.radians(a)) * br * rng.uniform(0.5, 1.35)) for a in range(0, 360, 20)]
            draw.polygon(poly, fill=c)
            for _ in range(rng.randint(45, 95)):
                ang = rng.uniform(0, 6.28)
                dist = rng.uniform(br * 0.7, br * 2.4)
                sx, sy = int(cx + math.cos(ang) * dist), int(cy + math.sin(ang) * dist)
                sr = rng.randint(1, max(4, w // 180))
                draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=c)
        img = fast_erode(img, 0.25)

    elif cat_index == 6:
        for _ in range(rng.randint(4, 8)):
            c = rng.choice(cols)
            fsize = rng.randint(max(55, w // 10), max(130, w // 5))
            font_name = rng.choice(FONTS_LIST)
            try:
                font = ImageFont.truetype(font_name, size=fsize)
            except Exception:
                font = ImageFont.load_default()
            txt = rng.choice(WORDS_EN)
            tb = Image.new("RGBA", (w, fsize * 2), (0, 0, 0, 0))
            td = ImageDraw.Draw(tb, "RGBA")
            if rng.random() > 0.55:
                td.rectangle([10, 10, min(w - 20, len(txt) * int(fsize * 0.62) + 30), int(fsize * 1.3)], fill=c)
                td.text((20, 12), txt, fill=(0, 0, 0, 0), font=font)
            else:
                td.text((20, 12), txt, fill=c, font=font)
            rot = tb.rotate(rng.choice([-90, -14, 0, 12, 90]), expand=True)
            img.alpha_composite(rot, (rng.randint(-int(w * 0.15), int(w * 0.5)), rng.randint(-int(h * 0.05), int(h * 0.78))))
        img = fast_erode(img, 0.34)

    elif cat_index == 7:
        g_type = rng.choice(["rgb_lines", "blocks", "scan_bars"])
        rgb_palette = [(255, 40, 80, 230), (40, 255, 140, 230), (60, 120, 255, 230), cols[0]]
        if g_type == "rgb_lines":
            for _ in range(rng.randint(35, 80)):
                lx = rng.randint(0, w)
                draw.line([(lx, 0), (lx, h)], fill=rng.choice(rgb_palette), width=rng.randint(1, max(4, w // 220)))
        elif g_type == "blocks":
            for _ in range(rng.randint(18, 40)):
                bx, by = rng.randint(0, w), rng.randint(0, h)
                bw, bh = rng.randint(int(w * 0.08), int(w * 0.45)), rng.randint(max(8, h // 90), max(40, h // 22))
                draw.rectangle([bx, by, bx + bw, by + bh], fill=rng.choice(rgb_palette))
        else:
            for _ in range(rng.randint(6, 15)):
                sy = rng.randint(0, h)
                sh = rng.randint(max(12, h // 60), max(55, h // 16))
                draw.rectangle([0, sy, w, sy + sh], fill=rng.choice(rgb_palette))
            img = fast_erode(img, 0.38)

    if is_anim and cat_index not in [2, 3, 4] and rng.random() > 0.68:
        img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(1.5, 3.5)))
    return img

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat_i in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat_i, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
