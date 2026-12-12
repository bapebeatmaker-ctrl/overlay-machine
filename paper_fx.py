import math
import numpy as np
from PIL import Image

_CP_CACHE = {}

def _cp_vnoise(r, gh, gw, cy, cx):
    cell = r.random((max(int(cy), 2), max(int(cx), 2))).astype(np.float32)
    im = Image.fromarray((cell * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255.0

def _cp_voronoi(gw, gh, r, n):
    cw, ch = max(gw // 3, 8), max(gh // 3, 8)
    pts = r.uniform(0, 1, (n, 2)).astype(np.float32) * np.array([cw, ch], np.float32)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    X, Y = xx.ravel(), yy.ravel()
    d1 = np.full(ch * cw, 1e9, np.float32)
    d2 = d1.copy()
    for i in range(n):
        dd = (X - pts[i, 0]) ** 2 + (Y - pts[i, 1]) ** 2
        m = dd < d1
        d2 = np.where(m, d1, np.minimum(d2, dd))
        d1 = np.minimum(d1, dd)
    edge = np.sqrt(d2) - np.sqrt(d1)
    edge /= edge.max() + 1e-6
    im = Image.fromarray((edge.reshape(ch, cw) * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255.0

def _cp_creases(gw, gh, r, n, width_scale=1.0):
    cw, ch = max(gw // 3, 8), max(gh // 3, 8)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    ridge = np.zeros((ch, cw), np.float32)
    for _ in range(n):
        horiz = r.random() < .5
        k = int(r.integers(3, 6))
        if horiz:
            xs = np.linspace(-cw * .1, cw * 1.1, k)
            ys = r.uniform(.1, .9) * ch + r.uniform(-.25, .25, k) * ch
        else:
            ys = np.linspace(-ch * .1, ch * 1.1, k)
            xs = r.uniform(.1, .9) * cw + r.uniform(-.25, .25, k) * cw
        pts = np.stack([xs, ys], 1).astype(np.float32)
        wd = r.uniform(.007, .018) * min(cw, ch) * width_scale * (3 ** .5)
        sign = 1.0 if r.random() < .6 else -1.0
        acc = np.zeros((ch, cw), np.float32)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            ab = b - a
            L2 = float(ab @ ab) + 1e-6
            tt = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / L2, 0, 1)
            dd = np.hypot(xx - (a[0] + tt * ab[0]), yy - (a[1] + tt * ab[1]))
            np.maximum(acc, np.clip(1 - dd / wd, 0, 1) ** 0.7, out=acc)
        ridge = np.maximum(ridge, acc) if sign > 0 else np.minimum(ridge, -acc)
    im = Image.fromarray(((ridge * .5 + .5) * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255.0 * 2 - 1

def _cp_height(gw, gh, r, variant):
    if variant == 0:
        Hm = _cp_voronoi(gw, gh, r, int(r.integers(28, 44))) * .36 + _cp_creases(gw, gh, r, int(r.integers(6, 10)), 1.25) * .64
        sharp = 1.05
    elif variant == 1:
        f1 = _cp_voronoi(gw, gh, r, int(r.integers(42, 60)))
        f2 = _cp_voronoi(gw, gh, r, int(r.integers(28, 44)))
        Hm = f1 * .32 + f2 * .26 + _cp_creases(gw, gh, r, int(r.integers(9, 14)), 0.95) * .42
        sharp = .95
    elif variant == 2:
        Hm = _cp_vnoise(r, gh, gw, 5, 5) * .38 + _cp_vnoise(r, gh, gw, 11, 11) * .22 + _cp_creases(gw, gh, r, int(r.integers(6, 9)), 2.0) * .4
        sharp = .5
    elif variant == 3:
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        Hm = np.zeros((gh, gw), np.float32)
        nfold = int(r.choice([2, 3]))
        for i in range(1, nfold + 1):
            for axis in (0, 1):
                pos = (i / (nfold + 1)) * (gw if axis == 0 else gh)
                coord = xx if axis == 0 else yy
                wd = min(gw, gh) * .011
                prof = np.clip(1 - np.abs(coord - pos) / wd, 0, 1) ** .6
                Hm = np.maximum(Hm, prof * (1 if (i + axis) % 2 else -.8))
        Hm = Hm * .68 + _cp_voronoi(gw, gh, r, 34) * .20 + _cp_vnoise(r, gh, gw, 7, 7) * .12
        sharp = .9
    else:
        Hm = _cp_voronoi(gw, gh, r, int(r.integers(28, 44))) * .32 + _cp_creases(gw, gh, r, int(r.integers(7, 11)), 1.5) * .48 + _cp_vnoise(r, gh, gw, 6, 6) * .2
        sharp = .65
    return Hm.astype(np.float32), sharp
def _cp_shade(Hm, color_rgb, light_angle, sharp, r, gh, gw):
    base = np.asarray(color_rgb[:3], np.float32)
    lum = float(base @ [.299, .587, .114])
    sat = float(base.max() - base.min())
    whiteish = lum > 200 and sat < 28
    if whiteish:
        base = np.array([244, 243, 240], np.float32)
    gy, gx = np.gradient(Hm)
    g95 = float(np.percentile(np.hypot(gx[::3, ::3], gy[::3, ::3]), 95)) + 1e-6
    k = (0.62 + 0.80 * sharp) / g95
    nx, ny = -gx * k, -gy * k
    ln = np.sqrt(nx * nx + ny * ny + 1.0)
    lx, ly = math.cos(light_angle), math.sin(light_angle)
    lz = .68
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lambert = np.clip((nx * lx + ny * ly + lz) / (ln * ll), 0, 1)
    shade = .58 + .42 * lambert ** .68
    rgb = base[None, None, :] * shade[..., None]
    hi = lambert > .55
    spec = np.zeros_like(lambert)
    spec[hi] = lambert[hi] ** (14 + 22 * sharp) * (.75 * sharp + .35 * (1 - lum / 255))
    rgb += spec[..., None] * (255 - rgb) * 1.3
    shadow = np.clip((.9 - shade) * 2.7, 0, 1)
    if whiteish:
        tint = (np.array([-17, -8, 13], np.float32) if r.random() < .5 else np.array([13, 5, -13], np.float32))
    else:
        tint = -base * .27
    rgb += shadow[..., None] * tint[None, None, :]
    fib = _cp_vnoise(r, gh, gw, max(gh // 3, 8), max(gw // 2, 4)) - .5
    rgb += fib[..., None] * 5.5
    return np.clip(rgb, 0, 255).astype(np.uint8)

def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Полнокадровый stop-motion фон мятой бумаги (alpha=255, без прозрачности)."""
    if isinstance(rng, np.random.Generator):
        sig = str(rng.bit_generator.state)
        r0 = rng
    elif hasattr(rng, "getstate"):
        sig = str(rng.getstate())
        r0 = np.random.default_rng(abs(hash(sig)) % (2**64))
    else:
        sig = str(hash(rng))
        r0 = np.random.default_rng(abs(hash(rng)) % (2**64))

    w, h = int(w), int(h)
    p = min(max(float(progress), 0.0), 1.0)
    # Stop-motion ~9 FPS (27 кадров на 3 сек): каждый шаг — новое перекладывание листа
    step = int(p * 27)
    key = (sig, w, h, tuple(int(v) for v in color_rgb[:3]), step)
    if key in _CP_CACHE:
        return _CP_CACHE[key].copy()

    variant = int(r0.integers(0, 5))
    base_seed = int(r0.integers(0, 2**31))
    base_light = float(r0.uniform(0, 2 * math.pi))

    gw, gh = max(w // 2, 8), max(h // 2, 8)
    r = np.random.default_rng(base_seed + step * 7919)
    # Живой микродрейф студийного света при перекладывании листа
    light = base_light + float(r.uniform(-0.22, 0.22))
    Hm, sharp = _cp_height(gw, gh, r, variant)
    rgb = _cp_shade(Hm, color_rgb, light, sharp, r, gh, gw)

    # Лёгкий stop-motion сдвиг и поворот листа при перекладывании (с сохранением 100% заполнения кадра)
    if step > 0:
        sh_x = int(r.integers(-max(4, w // 90), max(5, w // 90)))
        sh_y = int(r.integers(-max(4, h // 90), max(5, h // 90)))
        rgb = np.roll(rgb, (sh_y, sh_x), axis=(0, 1))

    res_rgb = np.asarray(Image.fromarray(rgb, "RGB").resize((w, h), Image.BILINEAR))
    res = Image.fromarray(np.concatenate([res_rgb, np.full((h, w, 1), 255, np.uint8)], axis=2), "RGBA")
    if len(_CP_CACHE) > 48:
        _CP_CACHE.clear()
    _CP_CACHE[key] = res
    return res.copy()
