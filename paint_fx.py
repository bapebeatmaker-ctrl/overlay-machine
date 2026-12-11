"""paint_fx.py — слот «1. АРТ — МАРКЕРЫ, КИСТИ, ВАЛИКИ, АЭРОЗОЛЬ».

Стрит-арт: жирный chisel-маркер со сплошным следом (без треугольников),
сухая щетинистая кисть, фактурный валик, аэрозоль с потёками,
сплеш = горизонтальная полоса краски со стекающими каплями.
Хлёсткие штрихи 0.25–0.45 c, 3–6 слоёв с нахлёстом, все 3 цвета.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

__all__ = ["draw_paint_and_spray"]


def _rng(rng):
    """Generator из rng БЕЗ мутации состояния (стабильность между кадрами)."""
    if isinstance(rng, np.random.Generator):
        return rng
    if hasattr(rng, "getstate"):
        return np.random.default_rng(abs(hash(str(rng.getstate()))) % (2**64))
    if hasattr(rng, "getrandbits"):
        return np.random.default_rng(rng.getrandbits(64))
    return np.random.default_rng(abs(hash(rng)) % (2**64))


def _ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out(t):
    t = min(max(t, 0.0), 1.0)
    return 16 * t**5 if t < 0.5 else 1.0 - (-2 * t + 2) ** 5 / 2


def _resample(pts, n=96):
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] <= 1e-6:
        return np.repeat(pts[:1], n, axis=0)
    u = np.linspace(0.0, s[-1], n)
    return np.stack([np.interp(u, s, pts[:, 0]), np.interp(u, s, pts[:, 1])], 1)


def _frame(p):
    d = np.gradient(p, axis=0)
    ln = np.linalg.norm(d, axis=1); ln[ln < 1e-6] = 1.0
    t = d / ln[:, None]
    return t, np.stack([-t[:, 1], t[:, 0]], 1)


def _bezier(r, w, h, n=90):
    p0 = np.array([-0.08 * w, r.uniform(0.2, 0.8) * h])
    p3 = np.array([1.08 * w, r.uniform(0.2, 0.8) * h])
    c1 = p0 + np.array([0.4 * w, r.uniform(-0.5, 0.5) * h])
    c2 = p3 - np.array([0.4 * w, r.uniform(-0.5, 0.5) * h])
    u = np.linspace(0, 1, n)[:, None]
    return (1-u)**3*p0 + 3*(1-u)**2*u*c1 + 3*(1-u)*u**2*c2 + u**3*p3


def _cut(pts, frac):
    if frac >= 0.999:
        return pts
    return pts[:max(int(len(pts) * frac), 2)]


def _col(colors, i):
    c = colors[i % len(colors)]
    return tuple(int(v) for v in c[:3])

# ------------------------------------------------ A: жирный chisel-маркер

def _marker(w, h, r, col, frac):
    """Граффити-маркер: скошенный грифель 35–45°, широкий СПЛОШНОЙ след,
    толщина естественно гуляет на поворотах, хвост — сужающаяся линия."""
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    kind = int(r.integers(0, 3))
    if kind == 0:                                   # широкий зигзаг-тег
        xs = np.linspace(-0.05*w, 1.05*w, int(r.integers(4, 7)))
        ys = r.uniform(0.3, 0.7)*h + r.uniform(-0.22, 0.22, len(xs))*h
        pts = _resample(np.stack([xs, ys], 1), 130)
    elif kind == 1:                                 # каллиграфическая дуга
        pts = _bezier(r, w, h, 130)
    else:                                           # жирное перечёркивание
        a = np.array([r.uniform(0.02, 0.2)*w, r.uniform(0.2, 0.8)*h])
        b = np.array([r.uniform(0.8, 0.98)*w, r.uniform(0.2, 0.8)*h])
        pts = _resample(np.stack([a, (a+b)/2 + r.uniform(-40, 40, 2), b]), 130)
    pts = _cut(pts, frac)
    t, nrm = _frame(pts)
    ang = math.radians(r.uniform(35, 45))
    nib = np.array([math.cos(ang), math.sin(ang)])
    half = r.uniform(0.045, 0.075) * min(w, h)      # жирный: 9–15% кадра
    if r.random() < 0.6:                            # чаще всего — очень широкий
        half *= r.uniform(1.15, 1.5)
    hw = half * (0.55 + 0.45*np.abs(nrm @ nib))     # не схлопывается в нить
    poly = np.concatenate([pts + nrm*hw[:, None], (pts - nrm*hw[:, None])[::-1]])
    d.polygon([tuple(p) for p in poly], fill=(*col, 200))
    # сплошной след: центральная линия добивает щели на изломах
    d.line([tuple(p) for p in pts], fill=(*col, 200),
           width=max(int(half*0.9), 2), joint="curve")
    # лёгкое самопотемнение чернил СТРОГО внутри следа (маска по альфе)
    dark = Image.new("L", (w, h), 0)
    dd = ImageDraw.Draw(dark)
    for i in range(0, len(pts)-10, 26):
        dd.line([tuple(p) for p in pts[i:i+11]], fill=70,
                width=max(int(hw[i]*0.8), 2), joint="curve")
    la = np.asarray(layer).copy()
    da = np.asarray(dark)
    add = np.where(la[..., 3] > 0, da, 0).astype(np.uint8)
    la[..., 3] = np.clip(la[..., 3].astype(np.int16) + add, 0, 255).astype(np.uint8)
    layer = Image.fromarray(la, "RGBA")
    d = ImageDraw.Draw(layer)
    if frac > 0.9:                                  # хвост-вылет: линия, не треугольник
        tip, tv = pts[-1], t[-1]
        tail = [tip + tv*half*r.uniform(0.4, 0.9)*f for f in (0, .4, .8, 1.2)]
        for i in range(len(tail)-1):
            wd = max(int(hw[-1]*(1 - i/len(tail))*0.8), 1)
            d.line([tuple(tail[i]), tuple(tail[i+1])], fill=(*col, 200), width=wd)
    return layer

# ------------------------------------------------ B: сухая щетинистая кисть

def _brush(w, h, r, col, frac):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = _cut(_bezier(r, w, h, 90), frac)
    n_pts = len(pts)
    _, nrm = _frame(pts)
    width = r.uniform(0.03, 0.10) * min(w, h)
    hairs = int(r.integers(40, 81))
    offs = r.uniform(-1, 1, hairs) * width * 0.5
    thick = r.uniform(1, 4, hairs)
    alpha = r.integers(90, 235, hairs)
    start = r.uniform(0.0, 0.15, hairs)
    end = r.uniform(0.62, 1.0, hairs)
    gaps = r.random((hairs, 6)) < 0.35
    for k in range(hairs):
        i0, i1 = int(start[k]*(n_pts-1)), max(int(end[k]*(n_pts-1)), 2)
        idx = np.arange(i0, min(i1, n_pts))
        if len(idx) < 2:
            continue
        wob = np.sin(idx*0.7 + k) * width * 0.02
        line = pts[idx] + nrm[idx]*(offs[k] + wob)[:, None]
        bounds = np.linspace(0, len(idx), 7).astype(int)
        for b in range(6):
            if gaps[k, b]:
                continue
            seg = line[bounds[b]:bounds[b+1]]
            if len(seg) > 1:
                a = int(alpha[k] * (1 - 0.55*(bounds[b]/len(idx))))
                d.line([tuple(p) for p in seg], fill=(*col, max(a, 25)),
                       width=int(thick[k]))
    return layer

# ------------------------------------------------ C: фактурный валик

def _roller(w, h, r, col, frac):
    pts = _resample(np.stack([np.linspace(-0.06*w, 1.06*w, 6),
                    r.uniform(0.3, 0.7)*h + r.uniform(-0.08, 0.08, 6)*h], 1), 80)
    pts = _cut(pts, frac)
    half = r.uniform(0.045, 0.085) * min(w, h)
    pad = int(half*2.2) + 8
    x0 = max(int(pts[:, 0].min())-pad, 0); y0 = max(int(pts[:, 1].min())-pad, 0)
    x1 = min(int(pts[:, 0].max())+pad, w); y1 = min(int(pts[:, 1].max())+pad, h)
    gw, gh = max(x1-x0, 1), max(y1-y0, 1)
    S = 4
    cw, ch = max(gw//S, 2), max(gh//S, 2)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    xx = xx*S + x0; yy = yy*S + y0
    dist = np.full((ch, cw), 1e9, np.float32)
    en = r.normal(0, 1, len(pts)).cumsum()
    en /= (np.abs(en).max() + 1e-6)
    for i in range(0, len(pts)-1, 2):
        a, b = pts[i], pts[min(i+2, len(pts)-1)]
        ab = b - a; L2 = float(ab @ ab) + 1e-6
        tt = np.clip(((xx-a[0])*ab[0] + (yy-a[1])*ab[1]) / L2, 0, 1)
        dd = np.hypot(xx-(a[0]+tt*ab[0]), yy-(a[1]+tt*ab[1]))
        dist = np.minimum(dist, dd - half*(1 + 0.28*en[i]))
    inside = dist < 0
    noise = r.random((ch, cw)).astype(np.float32)
    alpha = np.zeros((ch, cw), np.uint8)
    alpha[inside & (noise > 0.16)] = int(r.integers(150, 205))
    edge = (dist > -half*0.22) & inside
    alpha[edge & (noise > 0.05)] = 235
    rgba = np.zeros((ch, cw, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = col
    rgba[..., 3] = alpha
    tile = Image.fromarray(rgba, "RGBA").resize((gw, gh), Image.NEAREST)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.paste(tile, (x0, y0))
    return img

# ------------------------------------------------ D: аэрозоль + потёки

def _spray(w, h, r, col, frac):
    pts = _resample(np.stack([np.linspace(0.1*w, 0.9*w, 5),
                    r.uniform(0.3, 0.6, 5)*h], 1), 70)
    pts = _cut(pts, frac)
    n = len(pts)
    rc = r.uniform(0.02, 0.035) * min(w, h)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.line([tuple(p) for p in pts], fill=(*col, 230), width=max(int(rc*1.5), 2))
    layer = layer.filter(ImageFilter.GaussianBlur(rc*0.35))
    N = 9000
    idx = r.integers(0, n, N)
    ang = r.uniform(0, 2*np.pi, N)
    rad = np.abs(r.normal(0, 1, N)) * rc * 2.4
    px = pts[idx, 0] + np.cos(ang)*rad
    py = pts[idx, 1] + np.sin(ang)*rad
    far = rad >= rc*0.8
    sz = r.choice([1, 1, 1, 2, 2, 3], N)[far]
    al = r.integers(30, 120, N)[far]
    xs, ys = px[far].astype(int), py[far].astype(int)
    buf = np.zeros((h, w, 4), np.uint8)
    ok = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    xs, ys, sz, al = xs[ok], ys[ok], sz[ok], al[ok]
    buf[ys, xs, 0], buf[ys, xs, 1], buf[ys, xs, 2] = col
    np.maximum.at(buf[..., 3], (ys, xs), al.astype(np.uint8))
    big = sz > 1
    for dx, dy in ((1, 0), (0, 1), (1, 1)):
        xb, yb = np.clip(xs[big]+dx, 0, w-1), np.clip(ys[big]+dy, 0, h-1)
        buf[yb, xb, 0], buf[yb, xb, 1], buf[yb, xb, 2] = col
        np.maximum.at(buf[..., 3], (yb, xb), (al[big]*0.7).astype(np.uint8))
    layer.alpha_composite(Image.fromarray(buf, "RGBA"))
    d = ImageDraw.Draw(layer)
    if frac > 0.55:
        slow = pts[int(n*0.55)]
        d.ellipse([slow[0]-rc, slow[1]-rc*0.6, slow[0]+rc, slow[1]+rc*0.6],
                  fill=(*col, 245))
        dl = r.uniform(0.12, 0.3)*h * min((frac-0.55)/0.45, 1.0)
        dw = max(rc*0.28, 2)
        ex = slow[0] + r.uniform(-4, 4)
        d.line([(slow[0], slow[1]), (ex, slow[1]+dl)], fill=(*col, 235), width=int(dw))
        d.ellipse([ex-dw, slow[1]+dl-dw, ex+dw, slow[1]+dl+dw*1.4], fill=(*col, 250))
        d.ellipse([ex-dw*0.4, slow[1]+dl-dw*0.5, ex, slow[1]+dl], fill=(255, 255, 255, 90))
    return layer

# ------------------------------------------------ E: сплеш — полоса краски + капли

def _splash(w, h, r, col, frac):
    """Горизонтальная полоса краски, стекающая вниз каплями:
    рваный мазок + мелкие брызги по краям + 2–6 потёков с каплей на конце."""
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bands = []
    for _ in range(int(r.integers(1, 3))):
        cy = r.uniform(0.2, 0.75) * h
        x0 = r.uniform(-0.05, 0.15) * w
        x1 = r.uniform(0.85, 1.05) * w
        th = r.uniform(0.02, 0.045) * h * min(frac*1.5, 1)
        pts = _resample(np.stack([np.linspace(x0, x1, 7),
                        cy + r.uniform(-0.015, 0.015, 7)*h], 1), 90)
        pp = _cut(pts, min(frac*1.3, 1.0))
        t, nrm = _frame(pp)
        hw = th * (0.7 + 0.5*r.random(len(pp)))     # неровная толщина полосы
        poly = np.concatenate([pp + nrm*hw[:, None], (pp - nrm*hw[:, None])[::-1]])
        d.polygon([tuple(p) for p in poly], fill=(*col, 235))
        d.line([tuple(p) for p in pp], fill=(*col, 235),
               width=max(int(th*0.8), 2), joint="curve")
        bands.append((pp, hw, th, t, nrm))
        for _ in range(int(24*frac)):               # вытянутые брызги по краям
            i = int(r.integers(0, len(pp)))
            side = 1 if r.random() < 0.5 else -1
            pos = pp[i] + nrm[i]*side*hw[i]*r.uniform(1.2, 3.5)
            v = t[i]*r.choice([-1, 1]) + nrm[i]*side*0.4
            ln = r.uniform(3, 14)
            d.line([tuple(pos), tuple(pos + v*ln)],
                   fill=(*col, int(r.integers(150, 235))), width=int(r.uniform(1, 3)))
    for pp, hw, th, t, nrm in bands:                # потёки вниз с каплями
        for _ in range(int(r.integers(2, 7))):
            i = int(r.integers(len(pp)*0.1, len(pp)*0.9))
            x, y = pp[i]
            y += hw[i]*0.6
            dl = r.uniform(0.06, 0.28)*h * max(frac-0.25, 0)/0.75
            if dl < 4:
                continue
            dw = max(th*r.uniform(0.12, 0.25), 2)
            sway = r.uniform(-6, 6)
            for s in range(8):                      # ножка сужается книзу
                t0, t1 = s/8, (s+1)/8
                wd = max(int(dw*(1 - 0.45*t0)), 1)
                d.line([(x+sway*t0, y+dl*t0), (x+sway*t1, y+dl*t1)],
                       fill=(*col, 235), width=wd)
            ex, ey = x+sway, y+dl                   # утолщённая капля на кончике
            rr = dw*r.uniform(1.1, 1.7)
            d.ellipse([ex-rr, ey-rr*0.7, ex+rr, ey+rr*1.3], fill=(*col, 245))
            d.ellipse([ex-rr*0.35, ey-rr*0.3, ex+rr*0.1, ey+rr*0.2],
                      fill=(255, 255, 255, 70))     # глянцевый блик
    return layer


def _fade_edges(img, w, h):
    m = int(min(w, h) * 0.035)
    if m < 2:
        return img
    a = np.asarray(img).copy()
    ramp = np.linspace(0.0, 1.0, m, dtype=np.float32)
    a[:m, :, 3] = (a[:m, :, 3] * ramp[:, None]).astype(np.uint8)
    a[-m:, :, 3] = (a[-m:, :, 3] * ramp[::-1, None]).astype(np.uint8)
    a[:, :m, 3] = (a[:, :m, 3] * ramp[None, :]).astype(np.uint8)
    a[:, -m:, 3] = (a[:, -m:, 3] * ramp[None, ::-1]).astype(np.uint8)
    return Image.fromarray(a, "RGBA")

# ------------------------------------------------ композиция / API

_MODES = (_marker, _brush, _roller, _spray, _splash)
_CLIP_SECONDS = 3.0
_STROKE_MIN, _STROKE_MAX = 0.25, 0.45
_CACHE = {}


def _plan(r, n_layers):
    starts, durs = [], []
    t = 0.0
    span = _CLIP_SECONDS - _STROKE_MAX
    for _ in range(n_layers):
        starts.append(t)
        durs.append(float(r.uniform(_STROKE_MIN, _STROKE_MAX)))
        t += durs[-1] * r.uniform(0.45, 0.75)
    if t > span and t > 0:
        k = span / t
        starts = [s*k for s in starts]
    return starts, durs


def draw_paint_and_spray(w, h, rng, colors, progress=0.5, is_anim=False):
    """Стрит-арт: 3–6 хлёстких штрихов, все 3 цвета, RGBA прозрачный фон."""
    r = _rng(rng)
    w, h = int(w), int(h)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if not colors:
        return img
    p = min(max(float(progress), 0.0), 1.0)

    if hasattr(rng, "getstate"):
        sig = str(rng.getstate())
    elif isinstance(rng, np.random.Generator):
        sig = str(rng.bit_generator.state)
    else:
        sig = str(hash(rng))
    key = (sig, w, h, tuple(tuple(c[:3]) for c in colors))
    plan = _CACHE.get(key)
    if plan is None:
        lead = int(r.integers(0, 5))
        n_layers = int(r.integers(3, 7))
        order = [lead] + [int(x) for x in r.integers(0, 5, n_layers-1)]
        cols = [i % 3 for i in range(n_layers)]
        r.shuffle(cols)
        for i in range(min(3, n_layers)):
            if i not in cols:
                cols[i] = i
        starts, durs = _plan(r, n_layers)
        seeds = [int(r.integers(0, 2**63)) for _ in range(n_layers)]
        plan = dict(order=order, cols=cols, starts=starts, durs=durs,
                    seeds=seeds, done={})
        if len(_CACHE) > 8:
            _CACHE.clear()
        _CACHE[key] = plan

    now = p * _CLIP_SECONDS
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i, mode_id in enumerate(plan["order"]):
        if is_anim:
            local = (now - plan["starts"][i]) / plan["durs"][i]
            if local <= 0:
                continue
            ease = _ease_out if mode_id in (0, 3, 4) else _ease_in_out
            frac = ease(local)
        else:
            frac = 1.0
        col = _col(colors, plan["cols"][i])
        if frac >= 0.999:
            layer = plan["done"].get(i)
            if layer is None:
                lr = np.random.default_rng(plan["seeds"][i])
                layer = _MODES[mode_id](w, h, lr, col, 1.0)
                plan["done"][i] = layer
        else:
            lr = np.random.default_rng(plan["seeds"][i])
            layer = _MODES[mode_id](w, h, lr, col, frac)
        base.alpha_composite(layer)
    return _fade_edges(base, w, h)
