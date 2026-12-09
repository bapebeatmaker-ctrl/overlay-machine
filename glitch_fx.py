import math, random
import numpy as np
from PIL import Image, ImageDraw

def draw_glitch_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    mode = rng.randint(0, 3)
    p = progress if is_anim else 0.37
    frame_id = int(p * 72) if is_anim else 11
    f_rng = random.Random(rng.randint(1, 99999) + frame_id * 1013)
    c1, c2 = rng.choice(colors), rng.choice(colors)

    if mode == 0:
        # 1. Непрерывная бегущая полоса VHS-трекинга + RGB-разрывы строк на каждом кадре
        band_y = int(((p * 2.4) % 1.0) * h)
        bh = max(36, h // 7)
        for dy in range(-bh, bh, 4):
            y = (band_y + dy) % h
            shift = int(math.sin(dy * 0.18 + p * 45.0) * (w * 0.14) + f_rng.randint(-18, 18))
            alpha = int(235 * (1.0 - abs(dy) / bh))
            draw.rectangle([max(0, shift), y, min(w, w + shift), y + 2], fill=(255, 45, 75, alpha))
            draw.rectangle([max(0, -shift), y + 1, min(w, w - shift), y + 3], fill=(45, 235, 255, alpha))
        for _ in range(f_rng.randint(14, 28)):
            sy = f_rng.randint(0, h)
            sh = f_rng.randint(2, max(4, h // 90))
            sx = f_rng.randint(0, int(w * 0.7))
            sw = f_rng.randint(int(w * 0.15), int(w * 0.65))
            draw.rectangle([sx, sy, sx + sw, sy + sh], fill=(*f_rng.choice(colors), f_rng.randint(150, 250)))
    elif mode == 1:
        # 2. Живой поток битых VRAM-блоков и пиксельной гребёнки (24 FPS без слайд-шоу)
        cols, rows = max(8, w // 64), max(12, h // 64)
        cw, ch = w // cols, h // rows
        for _ in range(f_rng.randint(18, 42)):
            gx, gy = f_rng.randint(0, cols - 1), f_rng.randint(0, rows - 1)
            bw = cw * f_rng.randint(1, 3)
            bh = ch * f_rng.randint(1, 2)
            x0, y0 = gx * cw, gy * ch
            col = f_rng.choice(colors)
            draw.rectangle([x0, y0, x0 + bw, y0 + bh], fill=(*col, f_rng.randint(140, 245)))
            for sy in range(y0, min(h, y0 + bh), 4):
                draw.line([(x0, sy), (min(w, x0 + bw), sy)], fill=(255, 255, 255, 190), width=1)
    elif mode == 2:
        # 3. Высокочастотный ТВ-снег и срыв строчной синхронизации
        np_rng = np.random.default_rng(rng.randint(1, 99999) + frame_id * 733)
        arr = np.zeros((h // 2, w // 2, 4), dtype=np.uint8)
        mask = np_rng.random((h // 2, w // 2)) > 0.72
        arr[mask, :3] = np.array(c1, dtype=np.uint8)
        arr[mask, 3] = np_rng.integers(110, 245, size=np.count_nonzero(mask), dtype=np.uint8)
        img = Image.fromarray(arr, "RGBA").resize((w, h), Image.Resampling.NEAREST)
        draw = ImageDraw.Draw(img, "RGBA")
        for _ in range(f_rng.randint(8, 18)):
            y = f_rng.randint(0, h)
            draw.line([(0, y), (w, y)], fill=(*c2, f_rng.randint(160, 255)), width=f_rng.randint(2, 6))
    else:
        # 4. Цифровые RGB-смещения и горизонтальная нарезка кадра (Slice Glitch)
        slices = f_rng.randint(16, 32)
        for _ in range(slices):
            y = f_rng.randint(0, h)
            sh = f_rng.randint(4, max(8, h // 32))
            off = f_rng.randint(-w // 5, w // 5)
            draw.rectangle([max(0, off), y, min(w, w + off), y + sh], fill=(255, 30, 80, 175))
            draw.rectangle([max(0, -off), y + 2, min(w, w - off), y + sh + 2], fill=(0, 240, 255, 175))
            draw.rectangle([max(0, off // 2), y, min(w, w + off // 2), y + sh], fill=(*c1, 210))
    return img
