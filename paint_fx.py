import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def _stroke_pts(w, h, rng, steps=28):
    x0, y0 = rng.randint(int(w * 0.05), int(w * 0.35)), rng.randint(int(h * 0.1), int(h * 0.9))
    x1, y1 = rng.randint(int(w * 0.65), int(w * 0.95)), rng.randint(int(h * 0.1), int(h * 0.9))
    if rng.random() > 0.5: x0, x1 = x1, x0
    cx, cy = (x0 + x1) * 0.5 + rng.randint(-w // 4, w // 4), (y0 + y1) * 0.5 + rng.randint(-h // 4, h // 4)
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1) for t in [i / max(1, steps - 1) for i in range(steps)]]

def _dry_brush(draw, pts, width, col, rng):
    if len(pts) < 2: return
    for _ in range(int(width * 0.85)):
        off = rng.uniform(-width * 0.52, width * 0.52)
        s0, s1 = rng.randint(0, len(pts) // 4), rng.randint(max(2, len(pts) * 3 // 4), len(pts))
        sub = pts[s0:s1]
        if len(sub) < 2: continue
        sh = []
        for i in range(len(sub)):
            dx = sub[min(len(sub) - 1, i + 1)][0] - sub[max(0, i - 1)][0]
            dy = sub[min(len(sub) - 1, i + 1)][1] - sub[max(0, i - 1)][1]
            ln = max(1.0, math.hypot(dx, dy))
            sh.append((int(sub[i][0] - dy / ln * off), int(sub[i][1] + dx / ln * off)))
        draw.line(sh, fill=(*col, rng.randint(150, 255)), width=rng.randint(1, max(3, int(width * 0.08))))

def draw_paint_and_spray(w, h, rng, colors, progress=0.5, is_anim=False):
    mode = rng.randint(0, 6)
    col = rng.choice(colors)
    fast_p = min(1.0, (progress * 3.8) % 1.15) if is_anim else 1.0
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if mode == 0:
        strokes = rng.randint(4, 7)
        tot = strokes * 24
        cur = max(3, int(tot * (min(1.0, progress * 2.2) if is_anim else 1.0)))
        for s in range(strokes):
            if s * 24 >= cur: break
            pts = _stroke_pts(w, h, rng, 24)[:min(24, cur - s * 24)]
            mw = rng.randint(max(22, min(w, h) // 24), max(48, min(w, h) // 13))
            ly = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ld = ImageDraw.Draw(ly, "RGBA")
            for x, y in pts: ld.polygon([(x - mw * 0.55, y - mw * 0.18), (x + mw * 0.55, y + mw * 0.18), (x + mw * 0.42, y + mw * 0.45), (x - mw * 0.68, y + mw * 0.08)], fill=(*col, 195))
            img = Image.alpha_composite(img, ly); draw = ImageDraw.Draw(img, "RGBA")
    elif mode in (1, 2):
        cnt = 1 if mode == 1 else rng.randint(2, 4)
        for s in range(cnt):
            sp = min(1.0, max(0.0, (progress * 2.6 - s * 0.35))) if is_anim else 1.0
            if sp <= 0.05: continue
            pts = _stroke_pts(w, h, rng, 32)
            _dry_brush(draw, pts[:max(3, int(len(pts) * sp))], int(min(w, h) * rng.uniform(0.14, 0.25)), col, rng)
    elif mode == 3:
        pts = _stroke_pts(w, h, rng, 30)[:max(3, int(30 * fast_p))]
        rw = int(min(w, h) * rng.uniform(0.16, 0.28))
        for x, y in pts:
            draw.rectangle([x - rw * 0.5, y - rw * 0.22, x + rw * 0.5, y + rw * 0.22], fill=(*col, 225))
            for _ in range(14): draw.rectangle([x + rng.uniform(-rw*0.52, rw*0.52), y + rng.uniform(-rw*0.25, rw*0.25), x + rng.uniform(-rw*0.52, rw*0.52) + 4, y + rng.uniform(-rw*0.25, rw*0.25) + 4], fill=(*col, rng.randint(80, 255)))
    elif mode == 4:
        pts = _stroke_pts(w, h, rng, 28)[:max(3, int(28 * fast_p))]
        rad = rng.randint(max(18, min(w, h) // 28), max(38, min(w, h) // 14))
        for x0, y0 in pts:
            draw.ellipse([x0 - rad * 0.5, y0 - rad * 0.5, x0 + rad * 0.5, y0 + rad * 0.5], fill=(*col, 165))
            for _ in range(32):
                a, d = rng.uniform(0, math.tau), abs(rng.gauss(0, rad * 0.95))
                draw.ellipse([x0 + math.cos(a)*d - 1, y0 + math.sin(a)*d - 1, x0 + math.cos(a)*d + 2, y0 + math.sin(a)*d + 2], fill=(*col, rng.randint(120, 250)))
        img = img.filter(ImageFilter.GaussianBlur(max(2, min(w, h) // 280)))
    else:
        for _ in range(rng.randint(2, 4)):
            cx, cy, rad = rng.randint(int(w * 0.15), int(w * 0.85)), rng.randint(int(h * 0.12), int(h * 0.5)), rng.randint(max(28, w // 16), max(55, w // 8))
            for _ in range(10):
                ox, oy, r = rng.gauss(0, rad * 0.45), rng.gauss(0, rad * 0.45), int(rad * rng.uniform(0.3, 0.85))
                draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=(*col, 248))
            for _ in range(rng.randint(3, 6)):
                dx, dl, dw = cx + rng.randint(-rad, rad), int(rng.randint(h // 5, int(h * 0.55)) * (min(1.0, progress * 1.8) if is_anim else 1.0)), rng.randint(4, 12)
                draw.line([(dx, cy), (dx, cy + dl)], fill=(*col, 248), width=dw); draw.ellipse([dx - dw, cy + dl - dw, dx + dw, cy + dl + dw], fill=(*col, 248))
    return img

