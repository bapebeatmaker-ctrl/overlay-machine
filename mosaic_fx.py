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

def _draw_gear(draw, cx, cy, r_out, teeth, ang, col, lw):
    r_in = r_out * 0.80
    pts = []
    for i in range(teeth * 2):
        a0 = ang + (i / (teeth * 2)) * math.tau
        a1 = ang + ((i + 0.65) / (teeth * 2)) * math.tau
        rad = r_out if i % 2 == 0 else r_in
        pts.append((int(cx + math.cos(a0) * rad), int(cy + math.sin(a0) * rad)))
        pts.append((int(cx + math.cos(a1) * rad), int(cy + math.sin(a1) * rad)))
    draw.polygon(pts, outline=(18, 20, 24, 240), fill=col)
    r_hole = int(r_in * 0.42)
    draw.ellipse([int(cx - r_hole), int(cy - r_hole), int(cx + r_hole), int(cy + r_hole)], fill=(0, 0, 0, 0), outline=(18, 20, 24, 240), width=lw)
    for k in range(4):
        sa = ang + k * (math.pi / 2)
        draw.line([(int(cx - math.cos(sa) * r_in * 0.85), int(cy - math.sin(sa) * r_in * 0.85)),
                   (int(cx + math.cos(sa) * r_in * 0.85), int(cy + math.sin(sa) * r_in * 0.85))], fill=(18, 20, 24, 220), width=lw)
def draw_mosaic_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    mode = rng.randint(0, 5)
    cols = list(colors) if colors else [(255, 255, 255)]
    tick = int(progress * 10) if is_anim else 0
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if mode in (0, 1):
        # 1-2. Классические пазлы с ушками (сетка и контуры)
        cols_n = rng.randint(4, 7)
        step = max(80, w // cols_n)
        rows_n = h // step + 1
        h_tabs = [[0 if r == 0 or r == rows_n else rng.choice([-1, 1]) for _ in range(cols_n)] for r in range(rows_n + 1)]
        v_tabs = [[0 if c == 0 or c == cols_n else rng.choice([-1, 1]) for c in range(cols_n + 1)] for _ in range(rows_n)]
        for r in range(rows_n):
            for c in range(cols_n):
                r_loc = random.Random(rng.randint(1, 99999) + r * 53 + c * 19)
                if is_anim and progress < r_loc.uniform(0.0, 0.85) and r_loc.random() < 0.65: continue
                if not is_anim and r_loc.random() < 0.32: continue
                poly = _piece_poly(c * step, r * step, (c + 1) * step, (r + 1) * step, h_tabs[r][c], v_tabs[r][c + 1], h_tabs[r + 1][c], v_tabs[r][c])
                col = r_loc.choice(cols)
                draw.polygon(poly, fill=(0, 0, 0, 0) if mode == 1 else (*col, r_loc.randint(150, 235)), outline=(*col, 245) if mode == 1 else (18, 20, 24, 235))
        return img

    elif mode == 2:
        # 3. Одиночные парящие детали пазла
        for i in range(rng.randint(8, 16)):
            sz = rng.randint(max(90, min(w, h) // 9), max(170, min(w, h) // 5))
            tile = Image.new("RGBA", (int(sz * 1.6), int(sz * 1.6)), (0, 0, 0, 0))
            off = int(sz * 0.3)
            poly = _piece_poly(off, off, off + sz, off + sz, rng.choice([-1, 1]), rng.choice([-1, 1]), rng.choice([-1, 1]), rng.choice([-1, 1]))
            ImageDraw.Draw(tile, "RGBA").polygon(poly, fill=(*rng.choice(cols), rng.randint(165, 240)), outline=(18, 20, 24, 240))
            rot = tile.rotate(rng.uniform(-35, 35) + (math.sin(progress * math.tau + i) * 18 if is_anim else 0), expand=True, resample=Image.Resampling.BICUBIC)
            cx = rng.randint(0, w) + (int(math.cos(progress * math.tau + i) * 28) if is_anim else 0)
            cy = rng.randint(0, h) + (int(math.sin(progress * math.tau + i) * 28) if is_anim else 0)
            img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))
        return img

    elif mode == 3:
        # 4. Витражная мозаика Вороного
        gw, gh = max(140, w // 4), max(140, h // 4)
        n_pts = rng.randint(36, 68)
        px, py = np.array([rng.uniform(0, gw) for _ in range(n_pts)], np.float32), np.array([rng.uniform(0, gh) for _ in range(n_pts)], np.float32)
        c_idx = (np.array([rng.randint(0, len(cols) - 1) for _ in range(n_pts)], np.int32) + tick) % len(cols)
        alpha_v = np.array([rng.choice([0, 145, 210, 245]) for _ in range(n_pts)], np.uint8)
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        dist = (xx[:, :, None] - px[None, None, :]) ** 2 + (yy[:, :, None] - py[None, None, :]) ** 2
        order = np.argpartition(dist, 1, axis=2)
        nearest, second = order[:, :, 0], order[:, :, 1]
        border = (np.sqrt(np.take_along_axis(dist, second[:, :, None], 2)[:, :, 0]) - np.sqrt(np.take_along_axis(dist, nearest[:, :, None], 2)[:, :, 0])) < 1.35
        rgb, a = np.array(cols, np.uint8)[c_idx[nearest]], alpha_v[nearest].copy()
        rgb[border], a[border] =, 240
        return Image.fromarray(np.concatenate([rgb, a[:, :, None]], 2), "RGBA").resize((w, h), Image.Resampling.NEAREST)

    elif mode == 4:
        # 5. Керамическая плитка / пиксельные тайлы с пробелами
        tile = max(42, min(w, h) // rng.randint(12, 20))
        gap = max(4, tile // 9)
        for y in range(0, h, tile):
            for x in range(0, w, tile):
                r_loc = random.Random(rng.randint(1, 99999) + x * 19 + y * 37 + tick)
                if r_loc.random() < 0.36: continue
                draw.rounded_rectangle([x + gap, y + gap, x + tile - gap, y + tile - gap], radius=max(4, tile // 7), fill=(*r_loc.choice(cols), r_loc.randint(160, 245)), outline=(18, 20, 24, 210), width=2)
        return img

    else:
        # 6. Крутящиеся шестерёнки (часовой механизм)
        lw = max(3, min(w, h) // 220)
        for i in range(rng.randint(7, 14)):
            rad = rng.randint(max(45, min(w, h) // 13), max(130, min(w, h) // 5))
            teeth = max(8, rad // 9)
            cx, cy = rng.randint(int(w * 0.08), int(w * 0.92)), rng.randint(int(h * 0.08), int(h * 0.92))
            dir_s = 1 if i % 2 == 0 else -1
            ang = rng.uniform(0, math.tau) + (progress * math.tau * 1.5 * dir_s if is_anim else 0)
            _draw_gear(draw, cx, cy, rad, teeth, ang, (*rng.choice(cols), rng.randint(175, 245)), lw)
        return img
