import math
import random
from PIL import Image, ImageDraw

PAL_BRIGHT = [(239, 68, 68), (59, 130, 246), (16, 185, 129), (245, 158, 11), (168, 85, 247), (236, 72, 153), (6, 182, 212)]

def _draw_puzzle_piece(draw, x, y, sz, col, seed):
    r = random.Random(seed)
    pad = max(2, sz // 18)
    draw.rectangle([x + pad, y + pad, x + sz - pad, y + sz - pad], fill=col, outline=(20, 22, 26, 220), width=2)
    tab = max(6, sz // 5)
    if r.random() > 0.4:
        draw.ellipse([x + sz // 2 - tab, y - tab // 2, x + sz // 2 + tab, y + tab + pad], fill=col)
    if r.random() > 0.4:
        draw.ellipse([x + sz - pad - tab // 2, y + sz // 2 - tab, x + sz + tab, y + sz // 2 + tab], fill=col)

def _draw_hex(draw, cx, cy, rad, col):
    pts = [(int(cx + math.cos(math.radians(60 * i + 30)) * (rad - 2)),
            int(cy + math.sin(math.radians(60 * i + 30)) * (rad - 2))) for i in range(6)]
    draw.polygon(pts, fill=col, outline=(25, 28, 34, 210))

def draw_mosaic_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    # Чёткое разделение: 0 = прозрачный оверлей со сборкой кусочков, 1 = сплошной цветной фон (как бумага)
    is_full_bg = rng.random() > 0.65
    shape = rng.randint(0, 2)  # 0 = кафельная плитка/квадраты, 1 = шестиугольники-соты, 2 = пазлы
    use_rainbow = rng.random() > 0.45
    pal = PAL_BRIGHT if use_rainbow else list(colors)
    sz = rng.choice([max(44, min(w, h) // 14), max(72, min(w, h) // 9), max(110, min(w, h) // 6)])

    cells = []
    if shape == 1:
        dx, dy = int(sz * 0.88), int(sz * 0.76)
        for row, y in enumerate(range(0, h + dy, dy)):
            ox = (dx // 2) if (row % 2 == 1) else 0
            for x in range(-dx + ox, w + dx, dx):
                cells.append((x, y))
    else:
        for y in range(0, h, sz):
            for x in range(0, w, sz):
                cells.append((x, y))

    rng.shuffle(cells)
    p = progress if is_anim else 0.75

    if is_full_bg:
        # Сплошная цветная плитка / мозаика / пазл на весь экран (в анимации собирается по кусочкам)
        vis = max(1, int(len(cells) * max(0.15, min(1.0, p * 1.25))))
        for idx, (x, y) in enumerate(cells[:vis]):
            col = (*rng.choice(pal), 255)
            if shape == 0:
                draw.rectangle([x + 2, y + 2, x + sz - 2, y + sz - 2], fill=col, outline=(30, 32, 36, 255), width=2)
            elif shape == 1:
                _draw_hex(draw, x, y, sz // 2, col)
            else:
                _draw_puzzle_piece(draw, x, y, sz, col, idx * 37)
    else:
        # Прозрачный оверлей: отдельные кластеры/кусочки в углах и по экрану, прилетающие на места
        keep = max(4, int(len(cells) * rng.uniform(0.14, 0.36)))
        subset = cells[:keep]
        assemble = min(1.0, p * 1.4)
        for idx, (tx, ty) in enumerate(subset):
            col = (*rng.choice(pal), 238)
            sx = tx + int(math.cos(idx * 2.1) * w * 0.35 * (1.0 - assemble))
            sy = ty + int(math.sin(idx * 1.7) * h * 0.35 * (1.0 - assemble))
            if shape == 0:
                draw.rectangle([sx + 2, sy + 2, sx + sz - 2, sy + sz - 2], fill=col, outline=(255, 255, 255, 180), width=2)
            elif shape == 1:
                _draw_hex(draw, sx, sy, sz // 2, col)
            else:
                _draw_puzzle_piece(draw, sx, sy, sz, col, idx * 41)
    return img
