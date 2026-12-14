"""Мятая бумага (слот 3): цельный полнокадровый фон, alpha=255.
Физика как на референсах: кусочно-плоские грани + резкая сеть заломов
(горные/долинные хребты) + микро-морщины + магистральные сгибы + зерно.
Domain Warp, Lambert без Phong, AO в долинах, stop-motion ~8 FPS.
Не вата: кромки резкие, грани плоские с лёгкой выпуклостью.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

_CP_CACHE = {}
_CACHE_LIMIT = 36
_WORK_MAX = 1024

_STYLES = {
    0: dict(coarse=(8, 11), tilt=0.34, ridge=2.6, wrinkle=0.9, curve=0.00035, tint=(0.96, 0.99, 1.03)),
    1: dict(coarse=(11, 15), tilt=0.46, ridge=3.4, wrinkle=1.3, curve=0.00050, tint=(1.04, 0.99, 0.93)),
    2: dict(coarse=(14, 19), tilt=0.40, ridge=2.9, wrinkle=1.1, curve=0.00042, tint=(0.97, 0.99, 1.02)),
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


def _blur01(field, radius):
    if radius <= 0:
        return field
    mx = float(field.max()) or 1.0
    im = Image.fromarray(np.clip(field / mx * 255.0, 0, 255).astype(np.uint8), "L")
    im = im.filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im, dtype=np.float32) / 255.0 * mx


def _facet_scale(r, xs, ys, sw, sh, ncx, ncy, tilt, ridge_amp, ridge_w, curve, offset_amp):
    """Кусочно-плоские грани + резкие хребты на границах (сеть заломов)."""
    gw, gh = max(3, int(ncx)), max(3, int(ncy))
    cw, ch = sw / gw, sh / gh
    P = np.empty((gh, gw, 6), dtype=np.float32)
    P[..., 0] = (np.arange(gw)[None, :] + 0.5 + r.uniform(-0.42, 0.42, (gh, gw))) * cw
    P[..., 1] = (np.arange(gh)[:, None] + 0.5 + r.uniform(-0.42, 0.42, (gh, gw))) * ch
    P[..., 2] = r.uniform(-tilt, tilt, (gh, gw))
    P[..., 3] = r.uniform(-tilt, tilt, (gh, gw))
    P[..., 4] = r.uniform(-curve, curve, (gh, gw))
    P[..., 5] = r.uniform(-offset_amp, offset_amp, (gh, gw))

    ix = np.clip((xs / cw).astype(np.int32), 0, gw - 1)
    iy = np.clip((ys / ch).astype(np.int32), 0, gh - 1)
    d1 = np.full(xs.shape, np.inf, dtype=np.float32)
    d2 = np.full(xs.shape, np.inf, dtype=np.float32)
    id1 = np.zeros(xs.shape, dtype=np.int32)
    id2 = np.zeros(xs.shape, dtype=np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            gx = np.clip(ix + dx, 0, gw - 1)
            gy = np.clip(iy + dy, 0, gh - 1)
            cx, cy = P[gy, gx, 0], P[gy, gx, 1]
            d = (xs - cx) ** 2 + (ys - cy) ** 2
            cid = gy * gw + gx
            take1 = d < d1
            d2 = np.where(take1, d1, np.minimum(d2, d))
            id2 = np.where(take1, id1, np.where(d < d2, cid, id2))
            d1 = np.where(take1, d, d1)
            id1 = np.where(take1, cid, id1)

    gy1, gx1 = id1 // gw, id1 % gw
    cx1, cy1 = P[gy1, gx1, 0], P[gy1, gx1, 1]
    lx, ly = xs - cx1, ys - cy1
    h = (P[gy1, gx1, 2] * lx + P[gy1, gx1, 3] * ly
         + P[gy1, gx1, 4] * (lx * lx + ly * ly) + P[gy1, gx1, 5])
    edge = np.sqrt(np.maximum(d2, 0)) - np.sqrt(np.maximum(d1, 0))
    sign = (((id1 * 73856093) ^ (id2 * 19349663)) % 2).astype(np.float32) * 2.0 - 1.0
    h += sign * ridge_amp * np.exp(-((edge / ridge_w) ** 2))
    tone = 1.0 + ((id1 % 17).astype(np.float32) / 17.0 - 0.5) * 0.03
    return h, tone


def _main_folds(r, sw, sh):
    scale = min(sw, sh)
    img = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(img)
    for _ in range(int(r.integers(3, 7))):
        ang = r.uniform(0, math.tau)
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
        d.line(pts, fill=255, width=max(1, int(scale * 0.006)), joint="curve")
    mask = np.asarray(img, dtype=np.float32) / 255.0
    return _blur01(mask, max(1.0, scale * 0.010))


def _grain(r, sw, sh):
    cellulose = (_value_noise(r, sw, sh, (max(24, sw // 3), max(24, sh // 3))) - 0.5) * 2.6
    laid = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(laid)
    for _ in range(int(r.integers(90, 160))):
        x, y = r.uniform(-0.1, 1.1) * sw, r.uniform(0, 1) * sh
        ang = r.uniform(-0.12, 0.12) + (0.0 if r.random() < 0.7 else math.pi / 2)
        ln = r.uniform(0.15, 0.5) * sw
        d.line((int(x), int(y), int(x + math.cos(ang) * ln), int(y + math.sin(ang) * ln)),
               fill=int(r.integers(30, 70)), width=1)
    laid = laid.filter(ImageFilter.GaussianBlur(0.4))
    return cellulose, np.asarray(laid, dtype=np.float32) / 255.0


def _render(r, sw, sh, color, style, step, base_angle):
    cfg = _STYLES[style]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xs = xx + (_value_noise(r, sw, sh, (5, 5)) - 0.5) * sw * 0.07
    ys = yy + (_value_noise(r, sw, sh, (5, 5)) - 0.5) * sh * 0.07

    ncx, ncy = cfg["coarse"]
    h, tone = _facet_scale(r, xs, ys, sw, sh, ncx, ncy,
                           cfg["tilt"], cfg["ridge"], 2.6, cfg["curve"], 0.9)
    h2, _ = _facet_scale(r, xs, ys, sw, sh, int(ncx * 2.6), int(ncy * 2.6),
                         cfg["tilt"] * 0.42, cfg["ridge"] * 0.45, 1.6,
                         cfg["curve"] * 0.5, 0.35)
    h += h2
    wrinkles = _value_noise(r, sw, sh, (max(16, sw // 9), max(16, sh // 9)))
    h += cfg["wrinkle"] * (1.0 - np.abs(2.0 * wrinkles - 1.0)) ** 2
    h += 3.0 * _main_folds(r, sw, sh)
    h = _blur01(h, 0.4)

    scale = min(sw, sh)
    ao = np.clip(_blur01(h, max(2.0, scale * 0.015)) - h, 0.0, None)
    ao = np.clip(ao / (float(np.percentile(ao, 97)) + 1e-5), 0.0, 1.0)

    gy, gx = np.gradient(h)
    norm = np.sqrt(gx * gx + gy * gy + 1.0)
    az = base_angle + 0.18 * math.sin(step * 0.7)
    elev = 0.55
    lx, ly, lz = math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)
    lambert = np.clip((-gx * lx - gy * ly + lz) / norm, 0.0, 1.0)
    shade = (0.55 + 0.55 * lambert) * (1.0 - 0.45 * ao)

    base = np.asarray(color[:3], dtype=np.float32)
    lum = float(base @ np.array([0.299, 0.587, 0.114], dtype=np.float32))
    if lum > 205 and float(base.max() - base.min()) < 35:
        base = np.array([243.0, 241.0, 236.0], dtype=np.float32)
    deep = np.clip((0.70 - shade) / 0.30, 0.0, 1.0)[..., None]
    tint = 1.0 + deep * (np.asarray(cfg["tint"], dtype=np.float32) - 1.0) * 0.5
    rgb = base[None, None, :] * shade[..., None] * tint * tone[..., None]
    rgb += (lambert ** 6)[..., None] * 5.0

    cellulose, laid = _grain(r, sw, sh)
    rgb += cellulose[..., None]
    rgb -= laid[..., None] * np.array([4.5, 4.2, 3.6], dtype=np.float32)
    rgb += r.normal(0.0, 0.7, (sh, sw, 1)).astype(np.float32)

    sx, sy = (step * 5) % 9 - 4, (step * 3) % 7 - 3
    if sx or sy:
        rgb = np.roll(rgb, (sy, sx), axis=(0, 1))

    rgba = np.empty((sh, sw, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = 255
    return Image.fromarray(rgba, "RGBA")


def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Полнокадровый непрозрачный фон мятой бумаги. Stop-motion ~8 FPS / 3 сек."""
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
