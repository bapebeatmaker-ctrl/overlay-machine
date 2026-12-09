import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def _gen_path(w, h, rng, curved=True, steps=45):
    x0, y0 = rng.randint(int(w * 0.08), int(w * 0.35)), rng.randint(int(h * 0.14), int(h * 0.86))
    x1, y1 = rng.randint(int(w * 0.65), int(w * 0.92)), rng.randint(int(h * 0.14), int(h * 0.86))
    if rng.random() > 0.5: x0, x1 = x1, x0
    cx, cy = (x0 + x1) * 0.5 + rng.randint(-w // 5, w // 5), (y0 + y1) * 0.5 + rng.randint(-h // 5, h // 5)
    pts = []
    for i in range(steps):
        t = i / max(1, steps - 1)
        px = ((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1) if curved else (x0 + (x1 - x0) * t)
        py = ((1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1) if curved else (y0 + (y1 - y0) * t)
        pts.append((px, py))
    return pts

def _bristle_stroke(draw, pts, width, col_rgb, rng):
    if len(pts) < 2: return
    for _ in range(int(width * 0.65)):
        off = rng.uniform(-width * 0.5, width * 0.5)
        s0, s1 = rng.randint(0, max(0, len(pts) // 6)), rng.randint(max(1, len(pts) * 5 // 6), len(pts))
        sub = pts[s0:s1]
        if len(sub) < 2: continue
        shifted = []
        for i in range(len(sub)):
            p_prev, p_next = sub[max(0, i - 1)], sub[min(len(sub) - 1, i + 1)]
            dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            ln = max(1.0, math.hypot(dx, dy))
            shifted.append((int(sub[i][0] - dy / ln * off), int(sub[i][1] + dx / ln * off)))
        draw.line(shifted, fill=(*col_rgb, rng.randint(180, 255)), width=rng.randint(2, max(3, int(width * 0.11))))

def _roller_stroke(draw, pts, width, col_rgb, rng):
    for i in range(len(pts)):
        x, y = pts[i]
        hw = width * 0.5
        draw.rectangle([x - hw, y - hw * 0.35, x + hw, y + hw * 0.35], fill=(*col_rgb, 215))
        for _ in range(8):
            ox, oy = rng.uniform(-hw, hw), rng.uniform(-hw * 0.35, hw * 0.35)
            draw.rectangle([x + ox - 3, y + oy - 3, x + ox + 3, y + oy + 3], fill=(*col_rgb, rng.randint(90, 255)))

def draw_paint_and_spray(w, h, rng, colors, progress=0.5, is_anim=False):
    mode = rng.randint(0, 8)
    col_rgb = rng.choice(colors)
    col = col_rgb + (255,)
    p = progress if is_anim else 0.94
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if mode == 0:
        cnt = rng.randint(4, 6); cur = max(2, int(cnt * 45 * max(0.08, p)))
        yc, sy, lp = rng.randint(int(h * 0.15), int(h * 0.32)), max(26, h // (cnt + 4)), (rng.randint(int(w * 0.1), int(w * 0.3)), int(h * 0.2))
        for s in range(cnt):
            if s * 45 >= cur: break
            ly = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ld = ImageDraw.Draw(ly, "RGBA")
            nx = rng.randint(int(w * 0.68), int(w * 0.92)) if s % 2 == 0 else rng.randint(int(w * 0.08), int(w * 0.32))
            ny = yc + rng.randint(-12, 16); mw = rng.randint(max(18, min(w, h) // 32), max(34, min(w, h) // 18))
            fr = min(1.0, (cur - s * 45) / 45.0)
            ld.line([lp, (lp[0] + (nx - lp[0]) * fr, lp[1] + (ny - lp[1]) * fr)], fill=(*col_rgb, 185), width=mw)
            img = Image.alpha_composite(img, ly); lp, yc = (nx, ny), yc + sy
    elif mode == 1:
        for s in range(rng.randint(2, 4)):
            pts = _gen_path(w, h, rng, curved=True, steps=50)
            sub = pts[:max(2, int(len(pts) * max(0.1, p)))]
            mw = rng.randint(max(20, min(w, h) // 28), max(42, min(w, h) // 15))
            for x, y in sub:
                draw.polygon([(x - mw * 0.5, y - mw * 0.2), (x + mw * 0.5, y + mw * 0.2), (x + mw * 0.4, y + mw * 0.45), (x - mw * 0.6, y + mw * 0.05)], fill=(*col_rgb, 210))
    elif mode == 2:
        pts = _gen_path(w, h, rng, curved=rng.random() > 0.4, steps=55)
        _bristle_stroke(draw, pts[:max(3, int(len(pts) * max(0.12, p)))], int(min(w, h) * rng.uniform(0.13, 0.23)), col_rgb, rng)
    elif mode == 3:
        pts = _gen_path(w, h, rng, curved=False, steps=50)
        _roller_stroke(draw, pts[:max(3, int(len(pts) * max(0.12, p)))], int(min(w, h) * rng.uniform(0.14, 0.24)), col_rgb, rng)
    elif mode == 4:
        cnt = rng.randint(3, 5); cur = max(2, int(cnt * 45 * max(0.1, p)))
        for s in range(cnt):
            if s * 45 >= cur: break
            pts = _gen_path(w, h, rng, curved=True, steps=45)
            _bristle_stroke(draw, pts[:min(45, cur - s * 45)], int(min(w, h) * rng.uniform(0.09, 0.16)), col_rgb, rng)
    elif mode == 5:
        for _ in range(rng.randint(2, 3)):
            pts = _gen_path(w, h, rng, curved=True, steps=45)
            rad = rng.randint(max(14, min(w, h) // 35), max(28, min(w, h) // 18))
            for x0, y0 in pts[:max(2, int(len(pts) * max(0.12, p)))]:
                draw.ellipse([x0 - rad * 0.55, y0 - rad * 0.55, x0 + rad * 0.55, y0 + rad * 0.55], fill=(*col_rgb, 175))
                for _ in range(24):
                    a, d = rng.uniform(0, math.tau), abs(rng.gauss(0, rad * 0.9))
                    draw.ellipse([x0 + math.cos(a) * d - 1, y0 + math.sin(a) * d - 1, x0 + math.cos(a) * d + 1, y0 + math.sin(a) * d + 1], fill=(*col_rgb, rng.randint(110, 245)))
        img = img.filter(ImageFilter.GaussianBlur(max(2, min(w, h) // 250)))
    elif mode == 6:
        cx, cy, rx, ry = w // 2 + rng.randint(-w // 6, w // 6), h // 2 + rng.randint(-h // 6, h // 6), int(w * 0.28 * max(0.3, p)), int(h * 0.12 * max(0.3, p))
        mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=245)
        m_arr = np.array(mask.filter(ImageFilter.GaussianBlur(max(20, w // 20))), dtype=np.float32)
        m_arr = np.clip(m_arr + np.where(m_arr > 6, np.random.default_rng(rng.randint(1, 99999)).normal(0.0, 32.0, (h, w)), 0), 0, 255).astype(np.uint8)
        img = Image.new("RGBA", (w, h), col); img.putalpha(Image.fromarray(m_arr, "L")); draw = ImageDraw.Draw(img, "RGBA")
        for _ in range(rng.randint(4, 8)):
            dx, dl, dw = cx + rng.randint(-rx // 2, rx // 2), int(rng.randint(h // 8, h // 3) * max(0.2, p)), rng.randint(3, 8)
            draw.line([(dx, cy + ry // 2), (dx, cy + ry // 2 + dl)], fill=col, width=dw)
            draw.ellipse([dx - dw, cy + ry // 2 + dl - dw, dx + dw, cy + ry // 2 + dl + dw], fill=col)
    elif mode == 7:
        for _ in range(rng.randint(2, 3)):
            cx, cy, rad = rng.randint(int(w * 0.2), int(w * 0.8)), rng.randint(int(h * 0.15), int(h * 0.55)), rng.randint(max(25, w // 18), max(45, w // 9))
            for _ in range(8):
                ox, oy, r = rng.gauss(0, rad * 0.45), rng.gauss(0, rad * 0.45), int(rad * rng.uniform(0.3, 0.85))
                draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=col)
            for _ in range(3):
                dx, dl, dw = cx + rng.randint(-rad, rad), int(rng.randint(h // 6, int(h * 0.45)) * max(0.2, p)), rng.randint(4, 11)
                draw.line([(dx, cy), (dx, cy + dl)], fill=col, width=dw); draw.ellipse([dx - dw, cy + dl - dw, dx + dw, cy + dl + dw], fill=col)
    else:
        x0, y0, x1, y1, dots = rng.randint(int(w * 0.1), int(w * 0.35)), rng.randint(int(h * 0.25), int(h * 0.75)), rng.randint(int(w * 0.65), int(w * 0.9)), rng.randint(int(h * 0.25), int(h * 0.75)), rng.randint(12, 20)
        for i in range(max(2, int(dots * max(0.2, p)))):
            t = i / max(1, dots - 1)
            bx, by = x0 + (x1 - x0) * t + rng.gauss(0, w * 0.025), y0 + (y1 - y0) * t - math.sin(t * math.pi) * (h * 0.08)
            r = int(max(4, min(w, h) * 0.05 * (1.0 - abs(t - 0.5) * 1.4) * rng.uniform(0.6, 1.35)))
            draw.ellipse([bx - r, by - r, bx + r, by + r], fill=col)
    return img
