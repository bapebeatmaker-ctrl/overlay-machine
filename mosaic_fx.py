import math, random
import numpy as np
from PIL import Image, ImageDraw

def _edge_pts(p0, p1, tab):
    if tab == 0: return [p0, p1]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    nx, ny = -dy * tab, dx * tab
    prof = [(0.0, 0.0), (0.36, 0.0), (0.40, 0.04), (0.34, 0.14), (0.38, 0.23),
            (0.50, 0.26), (0.62, 0.23), (0.66, 0.14), (0.60, 0.04), (0.64, 0.0), (1.0, 0.0)]
    return [(int(p0[0] + dx * u + nx * v), int(p0[1] + dy * u + ny * v)) for u, v in prof]

def _piece_poly(x0, y0, x1, y1, t_top, t_right, t_bot, t_left):
    pts = _edge_pts((x0, y0), (x1, y0), t_top)[:-1]
    pts += _edge_pts((x1, y0), (x1, y1), t_right)[:-1]
    pts += list(reversed(_edge_pts((x0, y1), (x1, y1), t_bot)))[:-1]
    pts += list(reversed(_edge_pts((x0, y0), (x0, y1), t_left)))[:-1]
    return pts

def draw_mosaic_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    mode = rng.randint(0, 2)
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
                if is_anim and progress < appear_t and r_loc.random() < 0.65: continue
                if not is_anim and r_loc.random() < 0.32: continue
                poly = _piece_poly(c * step, r * step, (c + 1) * step, (r + 1) * step,
                                   h_tabs[r][c], v_tabs[r][c + 1], h_tabs[r + 1][c], v_tabs[r][c])
                col = r_loc.choice(cols)
                fill_c = (0, 0, 0, 0) if outline_only else (*col, r_loc.randint(150, 235))
                out_c = (*col, 245) if outline_only else (18, 20, 24, 235)
                draw.polygon(poly, fill=fill_c, outline=out_c)
        return img
    else:
        # Одиночные парящие детали пазла
        for i in range(rng.randint(8, 16)):
            sz = rng.randint(max(90, min(w, h) // 9), max(170, min(w, h) // 5))
            tile = Image.new("RGBA", (int(sz * 1.6), int(sz * 1.6)), (0, 0, 0, 0))
            off = int(sz * 0.3)
            poly = _piece_poly(off, off, off + sz, off + sz, rng.choice([-1, 1]), rng.choice([-1, 1]), rng.choice([-1, 1]), rng.choice([-1, 1]))
            col = rng.choice(cols)
            ImageDraw.Draw(tile, "RGBA").polygon(poly, fill=(*col, rng.randint(165, 240)), outline=(18, 20, 24, 240))
            ang = rng.uniform(-35, 35) + (math.sin(progress * math.tau + i) * 18 if is_anim else 0)
            rot = tile.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
            cx = rng.randint(0, w) + (int(math.cos(progress * math.tau + i) * 28) if is_anim else 0)
            cy = rng.randint(0, h) + (int(math.sin(progress * math.tau + i) * 28) if is_anim else 0)
            img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))
        return img
