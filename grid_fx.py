import random
import numpy as np
from PIL import Image, ImageDraw

def _add_grain(img, rng):
    arr = np.array(img, dtype=np.int16)
    mask = arr[:, :, 3] > 0
    if np.any(mask):
        np_rng = np.random.default_rng(rng.randint(1, 99999))
        noise = np_rng.integers(-16, 17, size=(arr.shape[0], arr.shape[1], 1), dtype=np.int16)
        arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def draw_grid_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    mode = rng.randint(0, 9)  # 0..3 = линейные сетки, 4..9 = перфорированные решётки со скринов
    rgb = rng.choice(colors)
    c1, c2 = (*rgb, 242), (*rng.choice(colors), 170)
    lw = max(2, min(w, h) // 320)

    if mode <= 3:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img, "RGBA")
        if mode == 0:
            step = max(48, min(w, h) // rng.randint(10, 18))
            sx = int((progress * step * 2.0) % step) if is_anim else 0
            sy = int((progress * step * 1.5) % step) if is_anim else 0
            for x in range(-step + sx, w + step, step): draw.line([(x, 0), (x, h)], fill=c1, width=lw)
            for y in range(-step + sy, h + step, step): draw.line([(0, y), (w, y)], fill=c1, width=lw)
        elif mode == 1:
            cw, ch = max(72, w // rng.randint(6, 10)), max(48, h // rng.randint(10, 16))
            sx = int((progress * cw) % cw) if is_anim else 0
            for x in range(-cw + sx, w + cw, cw): draw.line([(x, 0), (x, h)], fill=c1, width=lw + 1)
            for y in range(0, h + ch, ch): draw.line([(0, y), (w, y)], fill=c1, width=lw + 1)
            for ix, x in enumerate(range(-cw + sx, w, cw)):
                for iy, y in enumerate(range(0, h, ch)):
                    if random.Random(rng.randint(1, 99999) + ix*31 + iy*53 + (int(progress*6) if is_anim else 0)).random() < 0.14:
                        draw.rectangle([x + lw*2, y + lw*2, x + cw - lw*2, y + ch - lw*2], fill=c2)
        elif mode == 2:
            step = max(84, min(w, h) // rng.randint(7, 11))
            cr, sy = max(8, step // 8), int((progress * step * 1.5) % step) if is_anim else 0
            for x in range(step // 2, w, step): draw.line([(x, 0), (x, h)], fill=c2, width=max(1, lw))
            for y in range(-step + sy, h + step, step):
                draw.line([(0, y), (w, y)], fill=c2, width=max(1, lw))
                for x in range(step // 2, w, step):
                    draw.line([(x - cr, y), (x + cr, y)], fill=c1, width=lw + 1)
                    draw.line([(x, y - cr), (x, y + cr)], fill=c1, width=lw + 1)
        else:
            step = max(64, min(w, h) // rng.randint(9, 15))
            sh = int((progress * step * 2.0) % step) if is_anim else 0
            for k in range(-h - step + sh, w + h + step, step):
                draw.line([(k, 0), (k - h, h)], fill=c1, width=lw)
                draw.line([(k, 0), (k + h, h)], fill=c1, width=lw)
        return img

    # Режимы 4..9: перфорированные листы с зернистостью и фаской
    img = Image.new("RGBA", (w, h), (*rgb, 248))
    mask = Image.new("L", (w, h), 255)
    md = ImageDraw.Draw(mask)
    bevel = ImageDraw.Draw(img, "RGBA")
    hi = tuple(min(255, v + 55) for v in rgb)
    sh_c = tuple(max(0, v - 65) for v in rgb)

    if mode == 4:
        # Перфорация скруглёнными квадратами с фаской (скрины 2 и 5)
        step = max(90, min(w, h) // rng.randint(6, 9))
        pad = int(step * rng.uniform(0.16, 0.24))
        rad = max(8, step // 7)
        sy = int((progress * step * 1.5) % step) if is_anim else 0
        for y in range(-step + sy, h + step, step):
            for x in range(0, w + step, step):
                box = [x + pad, y + pad, x + step - pad, y + step - pad]
                md.rounded_rectangle(box, radius=rad, fill=0)
                bevel.rounded_rectangle([box[0]-2, box[1]-2, box[2]+2, box[3]+2], radius=rad+1, outline=(*sh_c, 210), width=2)
                bevel.rounded_rectangle([box[0]-1, box[1]-1, box[2]+1, box[3]+1], radius=rad, outline=(*hi, 160), width=1)
    elif mode == 5:
        # Плотная круглая перфорация (скрины 3 и 9)
        step = max(46, min(w, h) // rng.randint(12, 20))
        r = int(step * rng.uniform(0.26, 0.36))
        sx = int((progress * step * 1.5) % step) if is_anim else 0
        for row, y in enumerate(range(0, h + step, step)):
            off = (step // 2) if (row % 2 and rng.random() > 0.4) else 0
            for x in range(-step + sx + off, w + step, step):
                md.ellipse([x - r, y - r, x + r, y + r], fill=0)
                bevel.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], outline=(*sh_c, 190), width=2)
    elif mode == 6:
        # Двойная круглая перфорация: крупные окна + мелкие отверстия в узлах (скрин 8)
        step = max(96, min(w, h) // rng.randint(6, 9))
        r1, r2 = int(step * 0.30), int(step * 0.11)
        sy = int((progress * step) % step) if is_anim else 0
        for y in range(-step + sy, h + step, step):
            for x in range(0, w + step, step):
                md.ellipse([x - r1, y - r1, x + r1, y + r1], fill=0)
                bevel.ellipse([x - r1 - 2, y - r1 - 2, x + r1 + 2, y + r1 + 2], outline=(*sh_c, 200), width=2)
                nx, ny = x + step // 2, y + step // 2
                md.ellipse([nx - r2, ny - r2, nx + r2, ny + r2], fill=0)
    elif mode == 7:
        # Вертикальные овальные вентиляционные прорези рядами (скрин 4)
        cw = max(44, w // rng.randint(14, 20))
        ch = max(140, h // rng.randint(4, 6))
        sx = int((progress * cw * 2) % cw) if is_anim else 0
        for y in range(0, h + ch, ch):
            for x in range(-cw + sx, w + cw, cw):
                box = [x + cw // 4, y + int(ch * 0.14), x + cw * 3 // 4, y + int(ch * 0.86)]
                md.rounded_rectangle(box, radius=cw // 4, fill=0)
                bevel.rounded_rectangle([box[0]-2, box[1]-2, box[2]+2, box[3]+2], radius=cw // 4, outline=(*sh_c, 210), width=2)
    elif mode == 8:
        # Горизонтальные полосы чередующиеся с рядами квадратных окон (скрины 1 и 7)
        bh = max(72, h // rng.randint(9, 13))
        sx = int((progress * bh * 2) % bh) if is_anim else 0
        for row, y in enumerate(range(0, h + bh, bh)):
            bevel.line([(0, y), (w, y)], fill=(*sh_c, 230), width=3)
            if row % 2 == 1:
                sq = int(bh * 0.44)
                for x in range(-bh + sx, w + bh, bh):
                    cx, cy = x + bh // 2, y + bh // 2
                    md.rectangle([cx - sq // 2, cy - sq // 2, cx + sq // 2, cy + sq // 2], fill=0)
                    bevel.rectangle([cx - sq//2 - 1, cy - sq//2 - 1, cx + sq//2 + 1, cy + sq//2 + 1], outline=(*sh_c, 200), width=2)
    else:
        # Квадратные вырезы на пересечении тёмных полос (скрин 6)
        step = max(110, min(w, h) // rng.randint(5, 8))
        sq = int(step * 0.48)
        bw = max(8, step // 9)
        sx = int((progress * step) % step) if is_anim else 0
        for x in range(-step + sx, w + step, step):
            bevel.rectangle([x - bw // 2, 0, x + bw // 2, h], fill=(*sh_c, 210))
        for y in range(0, h + step, step):
            bevel.rectangle([0, y - bw // 2, w, y + bw // 2], fill=(*sh_c, 210))
            for x in range(-step + sx, w + step, step):
                md.rectangle([x - sq // 2, y - sq // 2, x + sq // 2, y + sq // 2], fill=0)
                bevel.rectangle([x - sq//2 - 1, y - sq//2 - 1, x + sq//2 + 1, y + sq//2 + 1], outline=(*sh_c, 220), width=2)

    img.putalpha(mask)
    return _add_grain(img, rng)
