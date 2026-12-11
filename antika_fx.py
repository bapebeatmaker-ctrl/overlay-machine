import math, random
from PIL import Image, ImageDraw

def _curl(draw, cx, cy, r0, turns, dir_sign, col, w0):
    pts = []
    steps = int(turns * 36)
    for i in range(steps + 1):
        t = i / max(1, steps)
        ang = t * turns * math.tau * dir_sign
        rad = r0 * (1.0 - t * 0.78)
        pts.append((int(cx + math.cos(ang) * rad), int(cy + math.sin(ang) * rad)))
    if len(pts) > 1:
        draw.line(pts, fill=col, width=max(2, w0))

def _rosette(draw, cx, cy, rad, petals, col, lw):
    for i in range(petals):
        a = (i / petals) * math.tau
        px, py = cx + math.cos(a) * rad * 0.55, cy + math.sin(a) * rad * 0.55
        r_p = int(rad * 0.42)
        draw.ellipse([int(px - r_p), int(py - r_p), int(px + r_p), int(py + r_p)], outline=col, width=lw)
    draw.ellipse([int(cx - rad * 0.25), int(cy - rad * 0.25), int(cx + rad * 0.25), int(cy + rad * 0.25)], fill=col)

def draw_antika_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c1 = (*rng.choice(colors), 240)
    c2 = (*rng.choice(colors), 215)
    mode = rng.randint(0, 3)
    lw = max(3, min(w, h) // 220)
    pulse = (1.0 + 0.04 * math.sin(progress * math.tau * 2)) if is_anim else 1.0
    rot_sh = (progress * math.tau) if is_anim else 0.0

    if mode == 0:
        # 1. Античная рамка с угловыми виньетками и двойным контуром
        m1, m2 = int(w * 0.07), int(h * 0.06)
        draw.rectangle([m1, m2, w - m1, h - m2], outline=c1, width=lw * 2)
        draw.rectangle([m1 + lw * 5, m2 + lw * 5, w - m1 - lw * 5, h - m2 - lw * 5], outline=c2, width=lw)
        cr = int(min(w, h) * 0.09 * pulse)
        for sx, sy, d1, d2 in [(m1, m2, 1, -1), (w - m1, m2, -1, 1), (m1, h - m2, -1, 1), (w - m1, h - m2, 1, -1)]:
            _curl(draw, sx + (cr if sx < w // 2 else -cr), sy + (cr if sy < h // 2 else -cr), cr, 1.6, d1, c1, lw + 1)
            _rosette(draw, sx, sy, int(cr * 0.48), 6, c2, lw)
    elif mode == 1:
        # 2. Центральная мандала / античная розетка с вращением
        cx, cy = w // 2, h // 2
        max_r = int(min(w, h) * 0.36 * pulse)
        for ring_i, f in enumerate([1.0, 0.72, 0.45]):
            rad = int(max_r * f)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=c1 if ring_i % 2 == 0 else c2, width=lw + 1)
            petals = 12 - ring_i * 2
            for i in range(petals):
                a = (i / petals) * math.tau + rot_sh * (1 if ring_i % 2 == 0 else -1)
                x1, y1 = cx + math.cos(a) * (rad * 0.78), cy + math.sin(a) * (rad * 0.78)
                x2, y2 = cx + math.cos(a) * (rad * 1.06), cy + math.sin(a) * (rad * 1.06)
                draw.line([(int(x1), int(y1)), (int(x2), int(y2))], fill=c1, width=lw + 1)
        _rosette(draw, cx, cy, int(max_r * 0.28), 8, c2, lw)
    elif mode == 2:
        # 3. Вертикальные античные колонны-орнаменты по бокам
        for side in [int(w * 0.11), int(w * 0.89)]:
            draw.line([(side - lw * 3, int(h * 0.08)), (side - lw * 3, int(h * 0.92))], fill=c1, width=lw)
            draw.line([(side + lw * 3, int(h * 0.08)), (side + lw * 3, int(h * 0.92))], fill=c1, width=lw)
            step = max(70, h // 12)
            sh = int((progress * step * 3) % step) if is_anim else 0
            for y in range(int(h * 0.1) - step + sh, int(h * 0.9), step):
                _curl(draw, side - lw * 6, y, int(step * 0.32), 1.3, 1, c2, lw)
                _curl(draw, side + lw * 6, y, int(step * 0.32), 1.3, -1, c2, lw)
    else:
        # 4. Верхний и нижний барочные вензеля-разделители
        for y0, sign in [(int(h * 0.14), 1), (int(h * 0.86), -1)]:
            draw.line([(int(w * 0.12), y0), (int(w * 0.88), y0)], fill=c1, width=lw + 1)
            _rosette(draw, w // 2, y0, int(min(w, h) * 0.055 * pulse), 8, c1, lw)
            for dx in [-1, 1]:
                _curl(draw, w // 2 + dx * int(w * 0.16), y0 + sign * int(h * 0.02), int(min(w, h) * 0.065), 1.7, dx * sign, c2, lw + 1)
                _curl(draw, w // 2 + dx * int(w * 0.29), y0 - sign * int(h * 0.015), int(min(w, h) * 0.045), 1.4, -dx * sign, c1, lw)
    return img
