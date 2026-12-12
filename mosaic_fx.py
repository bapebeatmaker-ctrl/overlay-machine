import math
import random
from PIL import Image, ImageDraw

PAL_BRIGHT = [
    (239, 68, 68), (59, 130, 246), (16, 185, 129),
    (245, 158, 11), (168, 85, 247), (236, 72, 153), (6, 182, 212)
]

def _edge_pts(p0, p1, tab):
    if tab == 0:
        return [p0, p1]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    nx, ny = -dy * tab, dx * tab
    prof = [
        (0.0, 0.0), (0.36, 0.0), (0.40, 0.04), (0.34, 0.14), (0.38, 0.23),
        (0.50, 0.26), (0.62, 0.23), (0.66, 0.14), (0.60, 0.04), (0.64, 0.0), (1.0, 0.0)
    ]
    return [(int(p0[0] + dx * u + nx * v), int(p0[1] + dy * u + ny * v)) for u, v in prof]

def _piece_poly(x0, y0, x1, y1, t_top, t_right, t_bot, t_left):
    pts = _edge_pts((x0, y0), (x1, y0), t_top)[:-1]
    pts += _edge_pts((x1, y0), (x1, y1), t_right)[:-1]
    pts += list(reversed(_edge_pts((x0, y1), (x1, y1), t_bot)))[:-1]
    pts += list(reversed(_edge_pts((x0, y0), (x0, y1), t_left)))[:-1]
    return pts

def _draw_hex(draw, cx, cy, rad, col):
    pts = [
        (int(cx + math.cos(math.radians(60 * i + 30)) * (rad - 2)),
         int(cy + math.sin(math.radians(60 * i + 30)) * (rad - 2)))
        for i in range(6)
    ]
    draw.polygon(pts, fill=col, outline=(25, 28, 34, 210))

def draw_mosaic_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    mode = rng.randint(0, 4)
    cols = list(colors) if colors else [(255, 255, 255)]
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if mode in (0, 1):
        # Сетка классических пазлов с ушками (сборка / разборка в анимации)
        cols_n = rng.randint(4, 7)
        step = max(80, w // cols_n)
        rows_n = h // step + 1
        h_tabs = [[0 if r == 0 or r == rows_n else rng.choice([-1, 1]) for _ in range(cols_n)] for r in range(rows_n + 1)]
        v_tabs = [[0 if c == 0 or c == cols_n else rng.choice([-1, 1]) for c in range(cols_n + 1)] for _ in range(rows_n)]
        outline_only = (mode == 1)
        for r in range(rows_n):
            for c in range(cols_n):
                r_loc = random.Random(rng.randint(1, 99999) + r * 53 + c * 19)
                appear_t = r_loc.uniform(0.0, 0.85)
                if is_anim and progress < appear_t and r_loc.random() < 0.65:
                    continue
                if not is_anim and r_loc.random() < 0.32:
                    continue
                poly = _piece_poly(
                    c * step, r * step, (c + 1) * step, (r + 1) * step,
                    h_tabs[r][c], v_tabs[r][c + 1], h_tabs[r + 1][c], v_tabs[r][c]
                )
                col = r_loc.choice(cols)
                fill_c = (0, 0, 0, 0) if outline_only else (*col, r_loc.randint(150, 235))
                out_c = (*col, 245) if outline_only else (18, 20, 24, 235)
                draw.polygon(poly, fill=fill_c, outline=out_c)
        return img

    elif mode == 2:
        # Одиночные парящие детали классического пазла
        for i in range(rng.randint(8, 16)):
            sz = rng.randint(max(90, min(w, h) // 9), max(170, min(w, h) // 5))
            tile = Image.new("RGBA", (int(sz * 1.6), int(sz * 1.6)), (0, 0, 0, 0))
            off = int(sz * 0.3)
            poly = _piece_poly(
                off, off, off + sz, off + sz,
                rng.choice([-1, 1]), rng.choice([-1, 1]), rng.choice([-1, 1]), rng.choice([-1, 1])
            )
            col = rng.choice(cols)
            ImageDraw.Draw(tile, "RGBA").polygon(poly, fill=(*col, rng.randint(165, 240)), outline=(18, 20, 24, 240))
            ang = rng.uniform(-35, 35) + (math.sin(progress * math.tau + i) * 18 if is_anim else 0)
            rot = tile.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
            cx = rng.randint(0, w) + (int(math.cos(progress * math.tau + i) * 28) if is_anim else 0)
            cy = rng.randint(0, h) + (int(math.sin(progress * math.tau + i) * 28) if is_anim else 0)
            img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))
        return img

    else:
        # Режимы 3 и 4: кафельная плитка (квадраты) и шестиугольники-соты
        is_full_bg = rng.random() > 0.65
        shape = mode - 3  # 0 = квадраты, 1 = соты
        use_rainbow = rng.random() > 0.45
        pal = PAL_BRIGHT if use_rainbow else cols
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
            vis = max(1, int(len(cells) * max(0.15, min(1.0, p * 1.25))))
            for x, y in cells[:vis]:
                col = (*rng.choice(pal), 255)
                if shape == 0:
                    draw.rectangle([x + 2, y + 2, x + sz - 2, y + sz - 2], fill=col, outline=(30, 32, 36, 255), width=2)
                else:
                    _draw_hex(draw, x, y, sz // 2, col)
        else:
            keep = max(4, int(len(cells) * rng.uniform(0.14, 0.36)))
            subset = cells[:keep]
            assemble = min(1.0, p * 1.4)
            for idx, (tx, ty) in enumerate(subset):
                col = (*rng.choice(pal), 238)
                sx = tx + int(math.cos(idx * 2.1) * w * 0.35 * (1.0 - assemble))
                sy = ty + int(math.sin(idx * 1.7) * h * 0.35 * (1.0 - assemble))
                if shape == 0:
                    draw.rectangle([sx + 2, sy + 2, sx + sz - 2, sy + sz - 2], fill=col, outline=(255, 255, 255, 180), width=2)
                else:
                    _draw_hex(draw, sx, sy, sz // 2, col)
        return img

