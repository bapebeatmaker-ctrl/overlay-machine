import math, random
from PIL import Image, ImageDraw

def _mix(a, b, t):
    return tuple(max(0, min(255, int(a[i] * (1 - t) + b[i] * t))) for i in range(3))

def _shade(color, factor):
    return tuple(max(0, min(255, int(v * factor))) for v in color)

def _palette(colors):
    res = [tuple(max(0, min(255, int(v))) for v in c[:3]) for c in (colors or []) if isinstance(c, (tuple, list)) and len(c) >= 3]
    if not res: res = [(115, 82, 55), (150, 160, 170), (85, 88, 92)]
    while len(res) < 3: res.append(res[-1])
    return res[:3]

def _path_points(w, h, horizon, center, gauge, curve, steps=100):
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        cx = center + curve * ((1 - t) ** 2)
        half = max(1.0, gauge * (t ** 1.08) * 0.5)
        y = int(horizon + (h - horizon) * t)
        left.append((cx - half, y))
        right.append((cx + half, y))
    return left, right

def _rail_polygon(points, width_func):
    le, re = [], []
    for x, y in points:
        wd = width_func(y)
        le.append((int(x - wd / 2), y))
        re.append((int(x + wd / 2), y))
    return le + list(reversed(re))

def _draw_ballast(img, horizon, center, gauge, curve, color, rng):
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for _ in range(max(850, w * 2)):
        t = rng.uniform(0.05, 1.0)
        cx = center + curve * ((1 - t) ** 2)
        half = gauge * (t ** 1.08) * 0.5
        x = int(cx + rng.uniform(-1.35, 1.35) * half * 1.45)
        y = int(horizon + (h - horizon) * t)
        if not (0 <= x < w and 0 <= y < h): continue
        rad = max(1, int(rng.uniform(1, 3.8) * (0.25 + t)))
        base = _mix(color, (rng.randint(35, 75), rng.randint(35, 75), rng.randint(35, 75)), rng.uniform(0.1, 0.35))
        draw.ellipse([x - rad, y - int(rad * 0.65), x + rad, y + int(rad * 0.65)], fill=(*base, rng.randint(145, 230)))
    img.alpha_composite(layer)

def _draw_sleeper(draw, cx, y, t, gauge_at_t, wood, rng):
    # Правильная перспектива: шпала шире колеи (~1.68x), трапеция уходит вдаль, плоский передний торец
    sw_front = max(16, int(gauge_at_t * 1.68))
    sw_back = max(14, int(sw_front * 0.94))
    top_h = max(2, int(2 + 16 * (t ** 1.15)))
    face_h = max(1, int(1 + 5 * (t ** 1.2)))
    xf0, xf1 = int(cx - sw_front / 2), int(cx + sw_front / 2)
    xb0, xb1 = int(cx - sw_back / 2), int(cx + sw_back / 2)
    y_back, y_front, y_bot = y - top_h, y, y + face_h

    concrete = rng.random() < 0.25
    base = _mix(wood, (145, 150, 155), 0.76) if concrete else _mix(wood, (66, 42, 28), 0.44)
    top_c, face_c, edge_c = _mix(base, (225, 215, 195), 0.22), _shade(base, 0.44), _shade(base, 0.30)

    # Тень на щебне вокруг шпалы
    draw.polygon([(xb0 - 3, y_back), (xb1 + 3, y_back), (xf1 + 5, y_bot + 3), (xf0 - 5, y_bot + 3)], fill=(0, 0, 0, 130))
    # Верхняя широкая плоскость шпалы (уходит в перспективу)
    draw.polygon([(xb0, y_back), (xb1, y_back), (xf1, y_front), (xf0, y_front)], fill=(*top_c, 255), outline=(*edge_c, 230))
    # Низкий передний торец (ближний к зрителю)
    draw.polygon([(xf0, y_front), (xf1, y_front), (xf1, y_bot), (xf0, y_bot)], fill=(*face_c, 255), outline=(18, 17, 15, 255))
    if not concrete:
        for _ in range(max(3, int(14 * t))):
            tx = rng.randint(xf0 + 3, max(xf0 + 3, xf1 - 3))
            ty = rng.randint(y_back + 1, max(y_back + 1, y_front - 1))
            draw.line((tx, ty, tx + rng.randint(-16, 16), ty), fill=(35, 22, 14, rng.randint(55, 145)), width=1)
    draw.line((xf0 + 2, y_front, xf1 - 2, y_front), fill=(245, 230, 205, 155), width=max(1, int(t * 1.6)))
def _draw_fastener(draw, x, y, t):
    pw, ph = max(3, int(13 * t)), max(2, int(4 * t))
    draw.polygon([(x - pw, y - ph), (x + pw, y - ph), (x + pw + 2, y + ph), (x - pw + 2, y + ph)], fill=(28, 33, 38, 255), outline=(8, 10, 12, 255))
    br = max(1, int(2.5 * t))
    draw.ellipse((x - br, y - br, x + br, y + br), fill=(185, 192, 198, 255), outline=(25, 28, 32, 255))

def _draw_rail(draw, points, tmax):
    def w_at(y, f):
        t = max(0.0, min(1.0, (y - tmax[0]) / max(1, tmax[1] - tmax[0])))
        return max(1.0, f * (0.20 + 0.80 * t))
    draw.polygon(_rail_polygon(points, lambda y: w_at(y, 14)), fill=(34, 39, 44, 255), outline=(8, 10, 12, 255))
    draw.polygon(_rail_polygon(points, lambda y: w_at(y, 7.5)), fill=(95, 105, 115, 255), outline=(25, 29, 33, 255))
    draw.polygon(_rail_polygon(points, lambda y: w_at(y, 4.5)), fill=(190, 198, 205, 255), outline=(55, 62, 70, 255))
    draw.line(points, fill=(238, 243, 248, 255), width=3)

def draw_rails_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    w, h = max(1, int(w)), max(1, int(h))
    seed = rng.randint(1, 2**30)
    r = random.Random(seed)
    c1, c2, c3 = _palette(colors)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mode = r.randint(0, 2)
    horizon = int(h * r.uniform(0.04, 0.16))
    gauge = w * r.uniform(0.42, 0.58)
    tracks = [w * 0.5] if mode != 2 else [w * 0.28, w * 0.72]
    curves = [r.uniform(-w * 0.22, w * 0.22) if mode == 1 else r.uniform(-w * 0.06, w * 0.06) for _ in tracks]

    for idx, (center, curve) in enumerate(zip(tracks, curves)):
        tr_rng = random.Random(seed + idx * 777)
        _draw_ballast(img, horizon, center, gauge, curve, c3, tr_rng)
        draw = ImageDraw.Draw(img, "RGBA")
        n_sleepers = 28
        shift = (progress * 4.0) % 1.0 if is_anim else 0.0
        for i in range(n_sleepers):
            u = (i + shift) / n_sleepers
            if u > 1.0: continue
            t = u ** 1.35
            y = int(horizon + (h - horizon) * t)
            cx = center + curve * ((1 - t) ** 2)
            g_at_t = max(6.0, gauge * (t ** 1.08))
            _draw_sleeper(draw, cx, y, t, g_at_t, c1, random.Random(seed + i * 31 + idx))
            _draw_fastener(draw, int(cx - g_at_t * 0.5), y - max(1, int(4 * t)), t)
            _draw_fastener(draw, int(cx + g_at_t * 0.5), y - max(1, int(4 * t)), t)
        left_pts, right_pts = _path_points(w, h, horizon, center, gauge, curve)
        _draw_rail(draw, left_pts, (horizon, h))
        _draw_rail(draw, right_pts, (horizon, h))
    return img
