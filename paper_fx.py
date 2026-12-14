"""Мятая бумага (слот 3) по ТЗ: цельный полнокадровый фон, alpha=255.
Domain Warp + Ridged Noise (4 октавы) + магистральные заломы с гауссовым
затуханием + Lambert/AO + два слоя волокон + stop-motion ~8 FPS.
Без гофры, без кафельной сетки, без low-poly/Voronoi. Без оверлейной альфы.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

_CP_CACHE = {}
_CACHE_LIMIT = 36
_WORK_MAX = 1024

_STYLES = {
    0: dict(amps=(0.34, 0.20, 0.12, 0.07), cells=(7, 10), crease=0.10, gain=6.0, tint=(0.95, 0.98, 1.04)),
    1: dict(amps=(0.62, 0.34, 0.20, 0.12), cells=(10, 14), crease=0.22, gain=10.0, tint=(1.04, 0.99, 0.93)),
    2: dict(amps=(0.46, 0.26, 0.16, 0.10), cells=(12, 17), crease=0.16, gain=8.0, tint=(0.96, 0.99, 1.03)),
}


def _seed_from(rng):
    if hasattr(rng, "getrandbits"):
        return int(rng.getrandbits(31))
    if hasattr(rng, "integers"):
        return int(rng.integers(0, 2 ** 31 - 1))
    if hasattr(rng, "getstate"):
        return int(abs(hash(repr(rng.getstate()))) % (2 ** 31))
    return int(abs(hash(repr(rng))) % (2 ** 31))


def _value_noise(r, sw, sh, cells):
    cw, ch = max(2, int(cells[0])), max(2, int(cells[1]))
    g = r.random((ch, cw), dtype=np.float32)
    im = Image.fromarray((g * 255.0).astype(np.uint8), "L").resize((sw, sh), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _sample2(f, xs, ys):
    sh, sw = f.shape
    x0 = np.clip(np.floor(xs).astype(np.int32), 0, sw - 2)
    y0 = np.clip(np.floor(ys).astype(np.int32), 0, sh - 2)
    fx = np.clip(xs - x0, 0.0, 1.0)
    fy = np.clip(ys - y0, 0.0, 1.0)
    flat = f.ravel()
    i = y0 * sw + x0
    a, b = flat[i], flat[i + 1]
    c, d = flat[i + sw], flat[i + sw + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _blur01(field, radius):
    if radius <= 0:
        return field
    mx = float(field.max()) or 1.0
    im = Image.fromarray(np.clip(field / mx * 255.0, 0, 255).astype(np.uint8), "L")
    im = im.filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im, dtype=np.float32) / 255.0 * mx


def _relief(r, sw, sh, cfg):
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    wx = (_value_noise(r, sw, sh, (5, 5)) - 0.5) * sw * 0.10
    wy = (_value_noise(r, sw, sh, (5, 5)) - 0.5) * sh * 0.10
    xs, ys = xx + wx, yy + wy
    relief = np.zeros((sh, sw), dtype=np.float32)
    for k in range(4):
        cells = (cfg["cells"][0] * (2 ** k), cfg["cells"][1] * (2 ** k))
        n = _value_noise(r, sw, sh, cells)
        ridged = 1.0 - np.abs(2.0 * n - 1.0)
        relief += cfg["amps"][k] * _sample2(ridged, xs, ys)
    return relief


def _creases(r, sw, sh):
    scale = min(sw, sh)
    img = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(img)
    for _ in range(int(r.integers(3, 7))):
        ang = r.uniform(0.0, math.tau)
        cx, cy = r.uniform(0.15, 0.85) * sw, r.uniform(0.15, 0.85) * sh
        length = r.uniform(0.7, 1.5) * math.hypot(sw, sh)
        dx, dy = math.cos(ang), math.sin(ang)
        x0, y0 = cx - dx * length / 2, cy - dy * length / 2
        x1, y1 = cx + dx * length / 2, cy + dy * length / 2
        bend = r.uniform(-0.18, 0.18) * scale
        mx, my = (x0 + x1) / 2 - dy * bend, (y0 + y1) / 2 + dx * bend
        pts = []
        for j in range(25):
            t = j / 24.0
            u = 1 - t
            pts.append((int(u * u * x0 + 2 * u * t * mx + t * t * x1),
                        int(u * u * y0 + 2 * u * t * my + t * t * y1)))
        d.line(pts, fill=255, width=max(1, int(scale * r.uniform(0.004, 0.010))), joint="curve")
    mask = np.asarray(img, dtype=np.float32) / 255.0
    return _blur01(mask, max(1.0, scale * 0.012))


def _fibers(r, sw, sh):
    scale = min(sw, sh)
    cellulose = (_value_noise(r, sw, sh, (max(24, sw // 3), max(24, sh // 3))) - 0.5) * 3.0
    laid = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(laid)
    for _ in range(int(r.integers(120, 200))):
        x = r.uniform(-0.1, 1.1) * sw
        y = r.uniform(0, 1) * sh
        ang = r.uniform(-0.12, 0.12) + (0.0 if r.random() < 0.7 else math.pi / 2)
        ln = r.uniform(0.15, 0.5) * sw
        d.line((int(x), int(y), int(x + math.cos(ang) * ln), int(y + math.sin(ang) * ln)),
               fill=int(r.integers(40, 90)), width=1)
    laid = laid.filter(ImageFilter.GaussianBlur(0.5))
    laid_arr = np.asarray(laid, dtype=np.float32) / 255.0
    tooth = Image.new("L", (sw, sh), 0)
    dt = ImageDraw.Draw(tooth)
    for _ in range(max(200, sw * sh // 1400)):
        x, y = int(r.integers(0, sw)), int(r.integers(0, sh))
        ln = int(r.integers(2, 7))
        dt.line((x, y, x + int(r.integers(-2, 3)), y + ln), fill=int(r.integers(20, 50)), width=1)
    tooth_arr = np.asarray(tooth, dtype=np.float32) / 255.0
    return cellulose, laid_arr, tooth_arr


def _render(r, sw, sh, color, style, step, base_angle):
    cfg = _STYLES[style]
    relief = _relief(r, sw, sh, cfg)
    relief += cfg["crease"] * _creases(r, sw, sh)
    scale = min(sw, sh)
    relief = _blur01(relief, 0.8)

    ao = np.clip(_blur01(relief, max(2.0, scale * 0.02)) - relief, 0.0, None)
    ao_norm = ao / (float(np.percentile(ao, 97)) + 1e-5)
    ao_norm = np.clip(ao_norm, 0.0, 1.0)

    gy, gx = np.gradient(relief)
    nx, ny = -gx * cfg["gain"], -gy * cfg["gain"]
    norm = np.sqrt(nx * nx + ny * ny + 1.0)
    az = base_angle + 0.18 * math.sin(step * 0.7)
    elev = 0.6
    lx, ly, lz = math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)
    lambert = np.clip((nx * lx + ny * ly + lz) / norm, 0.0, 1.0)
    shade = (0.62 + 0.50 * lambert) * (1.0 - 0.38 * ao_norm)

    base = np.asarray(color[:3], dtype=np.float32)
    lum = float(base @ np.array([0.299, 0.587, 0.114], dtype=np.float32))
    if lum > 205 and float(base.max() - base.min()) < 35:
        base = np.array([243.0, 241.0, 236.0], dtype=np.float32)
    deep = np.clip((0.72 - shade) / 0.30, 0.0, 1.0)[..., None]
    tint = 1.0 + deep * (np.asarray(cfg["tint"], dtype=np.float32) - 1.0) * 0.5
    rgb = base[None, None, :] * shade[..., None] * tint

    cellulose, laid, tooth = _fibers(r, sw, sh)
    rgb += cellulose[..., None]
    rgb -= laid[..., None] * np.array([6.0, 5.6, 4.8], dtype=np.float32)
    rgb -= tooth[..., None] * np.array([2.2, 2.1, 1.8], dtype=np.float32)
    rgb += r.normal(0.0, 0.8, (sh, sw, 1)).astype(np.float32)

    sx, sy = (step * 5) % 9 - 4, (step * 3) % 7 - 3
    if sx or sy:
        rgb = np.roll(rgb, (sy, sx), axis=(0, 1))

    rgba = np.empty((sh, sw, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = 255
    return Image.fromarray(rgba, "RGBA")


def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Полнокадровый непрозрачный бумажный фон. Stop-motion ~8 FPS на 3-сек цикл."""
    w, h = max(8, int(w)), max(8, int(h))
    color = tuple(int(v) for v in color_rgb[:3])
    base_seed = _seed_from(rng)
    step = int(min(max(float(progress), 0.0), 1.0) * 24)
    key = (base_seed, w, h, color, step)
    cached = _CP_CACHE.get(key)
    if cached is not None:
        return cached.copy()

    factor = min(1.0, _WORK_MAX / float(max(w, h)))
    sw, sh = max(96, int(w * factor)), max(96, int(h * factor))
    style = base_seed % 3
    base_angle = (base_seed % 628) / 100.0
    r = np.random.default_rng(base_seed + step * 7919)
    im = _render(r, sw, sh, color, style, step, base_angle)
    if (sw, sh) != (w, h):
        im = im.resize((w, h), Image.Resampling.LANCZOS)

    if len(_CP_CACHE) >= _CACHE_LIMIT:
        _CP_CACHE.pop(next(iter(_CP_CACHE)))
    _CP_CACHE[key] = im
    return im.copy()
