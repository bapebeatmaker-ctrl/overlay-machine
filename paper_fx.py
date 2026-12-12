import math
import numpy as np
from PIL import Image

# ---- слот «3. МЯТАЯ БУМАГА»: полнокадровый stop-motion фон ----

_CP_CACHE = {}


def _cp_vnoise(r, gh, gw, cy, cx):
    """Анизотропный value-noise: ячейки cy x cx -> BILINEAR-апскейл."""
    cell = r.random((max(int(cy), 2), max(int(cx), 2))).astype(np.float32)
    im = Image.fromarray((cell * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255.0


def _cp_voronoi(gw, gh, r, n):
    """Полигональные фасетки: F2-F1 Вороного -> острые линейные хребты.
    Счёт на сетке /3 с качественным апскейлом, векторно по центрам."""
    S = 3
    cw, ch = max(gw // S, 8), max(gh // S, 8)
    pts = r.uniform(0, 1, (n, 2)).astype(np.float32) * np.array([cw, ch], np.float32)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    X, Y = xx.ravel(), yy.ravel()
    N = ch * cw
    d1 = np.full(N, 1e9, np.float32)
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
    """Магистральные заломы: длинные ломаные через весь лист,
    острый хребет (гора) или впадина. Счёт на сетке /3."""
    S = 3
    cw, ch = max(gw // S, 8), max(gh // S, 8)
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
        wd = r.uniform(.008, .02) * min(cw, ch) * width_scale * S ** .5
        sign = 1.0 if r.random() < .6 else -1.0
        acc = np.zeros((ch, cw), np.float32)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            ab = b - a
            L2 = float(ab @ ab) + 1e-6
            tt = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / L2, 0, 1)
            dx = xx - (a[0] + tt * ab[0])
            dy = yy - (a[1] + tt * ab[1])
            dd = np.sqrt(dx * dx + dy * dy)
            np.maximum(acc, np.clip(1 - dd / wd, 0, 1) ** 0.7, out=acc)
        ridge = np.maximum(ridge, acc) if sign > 0 else np.minimum(ridge, -acc)
    im = Image.fromarray(((ridge * .5 + .5) * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255.0 * 2 - 1


def _cp_height(gw, gh, r, variant):
    """Карта высот листа: 5 фактур. Возвращает (H, sharp)."""
    if variant == 0:                                # плотный ватман
        facets = _cp_voronoi(gw, gh, r, int(r.integers(25, 40)))
        creases = _cp_creases(gw, gh, r, int(r.integers(5, 9)), 1.3)
        Hm = facets * .35 + creases * .65
        sharp = 1.0
    elif variant == 1:                              # скомканный крафт
        f1 = _cp_voronoi(gw, gh, r, int(r.integers(40, 56)))
        f2 = _cp_voronoi(gw, gh, r, int(r.integers(25, 40)))
        creases = _cp_creases(gw, gh, r, int(r.integers(8, 13)), 1.0)
        Hm = f1 * .3 + f2 * .25 + creases * .45
        sharp = .9
    elif variant == 2:                              # мягкая тишью
        w1 = _cp_vnoise(r, gh, gw, 5, 5)
        w2 = _cp_vnoise(r, gh, gw, 10, 10)
        creases = _cp_creases(gw, gh, r, int(r.integers(5, 8)), 2.2)
        Hm = w1 * .4 + w2 * .2 + creases * .4
        sharp = .45
    elif variant == 3:                              # сложенный вчетверо/ввосьмеро
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        Hm = np.zeros((gh, gw), np.float32)
        nfold = int(r.choice([2, 3]))
        for i in range(1, nfold + 1):
            for axis in (0, 1):
                pos = (i / (nfold + 1)) * (gw if axis == 0 else gh)
                coord = xx if axis == 0 else yy
                wd = min(gw, gh) * .012
                prof = np.clip(1 - np.abs(coord - pos) / wd, 0, 1) ** .6
                Hm = np.maximum(Hm, prof * (1 if (i + axis) % 2 else -.8))
        crumple = _cp_voronoi(gw, gh, r, 30)
        Hm = Hm * .7 + crumple * .18 + _cp_vnoise(r, gh, gw, 7, 7) * .12
        sharp = .85
    else:                                           # старый пергамент
        facets = _cp_voronoi(gw, gh, r, int(r.integers(25, 40)))
        creases = _cp_creases(gw, gh, r, int(r.integers(6, 10)), 1.6)
        wear = _cp_vnoise(r, gh, gw, 6, 6)
        Hm = facets * .3 + creases * .5 + wear * .2
        sharp = .6
    return Hm.astype(np.float32), sharp


def _cp_shade(Hm, color_rgb, light_angle, sharp, r, gh, gw):
    """Lambert + Phong по градиенту карты высот, боковой студийный свет,
    волокна целлюлозы без цифрового песка, адаптация под цвет."""
    base = np.asarray(color_rgb[:3], np.float32)
    lum = float(base @ [.299, .587, .114])
    sat = float(base.max() - base.min())
    whiteish = lum > 200 and sat < 28               # только ахроматический светлый -> молочный
    if whiteish:
        base = np.array([244, 243, 240], np.float32)
    gy, gx = np.gradient(Hm)
    g95 = float(np.percentile(np.hypot(gx[::3, ::3], gy[::3, ::3]), 95)) + 1e-6
    k = (0.55 + 0.75 * sharp) / g95                 # авто-масштаб рельефа
    nx, ny = -gx * k, -gy * k
    ln = np.sqrt(nx * nx + ny * ny + 1.0)
    lx, ly = math.cos(light_angle), math.sin(light_angle)
    lz = .7
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lambert = np.clip((nx * lx + ny * ly + lz) / (ln * ll), 0, 1)
    shade = .62 + .38 * lambert ** .65
    rgb = base[None, None, :] * shade[..., None]
    hi = lambert > .55                              # блики только на освещённых рёбрах
    spec = np.zeros_like(lambert)
    spec[hi] = lambert[hi] ** (14 + 22 * sharp) * (.7 * sharp + .35 * (1 - lum / 255))
    rgb += spec[..., None] * (255 - rgb) * 1.25     # блик тянется к белому на любом тоне
    shadow = np.clip((.9 - shade) * 2.6, 0, 1)
    if whiteish:                                    # холодные/тёплые тени в складках
        tint = (np.array([-16, -7, 12], np.float32) if r.random() < .5
                else np.array([12, 4, -12], np.float32))
    else:
        tint = -base * .25
    rgb += shadow[..., None] * tint[None, None, :]
    fib = _cp_vnoise(r, gh, gw, max(gh // 3, 8), max(gw // 2, 4)) - .5
    rgb += fib[..., None] * 5                       # деликатные волокна, не песок
    return np.clip(rgb, 0, 255).astype(np.uint8)


def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Слот «3. МЯТАЯ БУМАГА»: цельный полнокадровый фон (alpha=255),
    скомканный лист под боковым студийным светом. Крупные архитектурные
    заломы (Вороной-фасетки + магистральные ломаные), без пиксельной ряби.
    5 фактур через rng; stop-motion ~8 FPS: step=int(progress*24),
    каждый шаг — новое положение листа. Расчёт на (w//2, h//2), BILINEAR.
    """
    if isinstance(rng, np.random.Generator):
        sig = str(rng.bit_generator.state)
        r0 = rng
    elif hasattr(rng, "getstate"):
        sig = str(rng.getstate())                   # состояние БЕЗ мутации rng
        r0 = np.random.default_rng(abs(hash(sig)) % (2**64))
    else:
        sig = str(hash(rng))
        r0 = np.random.default_rng(abs(hash(rng)) % (2**64))
    w, h = int(w), int(h)
    p = min(max(float(progress), 0.0), 1.0)
    step = int(p * 24)                              # ~8 FPS на клип ~3 c
    key = (sig, w, h, tuple(int(v) for v in color_rgb[:3]), step)
    hit = _CP_CACHE.get(key)
    if hit is not None:
        return hit.copy()
    variant = int(r0.integers(0, 5))
    base_seed = int(r0.integers(0, 2**31))
    light = float(r0.uniform(0, 2 * math.pi))       # случайный боковой свет
    gw, gh = max(w // 2, 8), max(h // 2, 8)
    r = np.random.default_rng(base_seed + step * 7919)   # новый лист на каждый шаг
    Hm, sharp = _cp_height(gw, gh, r, variant)
    rgb = _cp_shade(Hm, color_rgb, light + (r.uniform(-.06, .06) if step else 0),
                    sharp, r, gh, gw)
    rgba = np.dstack([rgb, np.full((gh, gw), 255, np.uint8)])
    result = Image.fromarray(rgba, "RGBA").resize((w, h), Image.BILINEAR)
    if len(_CP_CACHE) > 48:
        _CP_CACHE.clear()
    _CP_CACHE[key] = result
    return result
