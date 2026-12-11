from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

__all__ = ["draw_paint_and_spray"]

def _rng(rng):
    if isinstance(rng, np.random.Generator): return rng
    seed = rng.getrandbits(64) if hasattr(rng, "getrandbits") else abs(hash(rng)) % (2**64)
    return np.random.default_rng(seed)

def _ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** 3

def _resample(pts, n=96):
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] <= 1e-6: return np.repeat(pts[:1], n, axis=0)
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
    return pts if frac >= 0.999 else pts[:max(int(len(pts) * frac), 2)]

def _col(colors, i):
    return tuple(int(v) for v in colors[i % len(colors)][:3])

def _marker(w, h, r, col, frac):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    kind = int(r.integers(0, 3))
    if kind == 0:
        xs = np.linspace(-0.05*w, 1.05*w, int(r.integers(5, 9)))
        pts = _resample(np.stack([xs, r.uniform(0.25, 0.75)*h + r.uniform(-0.2, 0.2, len(xs))*h], 1), 110)
    elif kind == 1: pts = _bezier(r, w, h, 110)
    else:
        a = np.array([r.uniform(0.05, 0.25)*w, r.uniform(0.2, 0.8)*h])
        b = np.array([r.uniform(0.75, 0.95)*w, r.uniform(0.2, 0.8)*h])
        pts = _resample(np.stack([a, (a+b)/2 + r.uniform(-60, 60, 2), b]), 110)
    pts = _cut(pts, frac); t, nrm = _frame(pts)
    ang = math.radians(r.uniform(35, 45))
    nib = np.array([math.cos(ang), math.sin(ang)])
    half = r.uniform(0.020, 0.034) * min(w, h)
    hw = half * (0.22 + 0.78*np.abs(nrm @ nib))
    d.polygon([tuple(p) for p in np.concatenate([pts + nrm*hw[:, None], (pts - nrm*hw[:, None])[::-1]])], fill=(*col, int(r.integers(180, 211))))
    for i in range(0, len(pts)-6, 9):
        seg = np.concatenate([pts[i:i+7] + nrm[i:i+7]*hw[i:i+7, None], (pts[i:i+7] - nrm[i:i+7]*hw[i:i+7, None])[::-1]])
        d.polygon([tuple(p) for p in seg], fill=(*col, 110))
    if frac > 0.9:
        tip, tv = pts[-1], t[-1]
        d.polygon([tuple(tip), tuple(tip + tv*r.uniform(0.06, 0.12)*w + nrm[-1]*half*0.2), tuple(tip + nrm[-1]*hw[-1]*0.9)], fill=(*col, 205))
        if kind == 2:
            base = tip - tv*half*2.2
            d.polygon([tuple(tip), tuple(base + nrm[-1]*half*1.6), tuple(base - nrm[-1]*half*1.6)], fill=(*col, 205))
    return layer

def _brush(w, h, r, col, frac):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    pts = _cut(_bezier(r, w, h, 90), frac); n_pts = len(pts); _, nrm = _frame(pts)
    width = r.uniform(0.03, 0.10) * min(w, h); hairs = int(r.integers(40, 81))
    offs, thick, alpha = r.uniform(-1, 1, hairs)*width*0.5, r.uniform(1, 4, hairs), r.integers(90, 235, hairs)
    start, end, gaps = r.uniform(0.0, 0.15, hairs), r.uniform(0.62, 1.0, hairs), r.random((hairs, 6)) < 0.35
    for k in range(hairs):
        i0, i1 = int(start[k]*(n_pts-1)), max(int(end[k]*(n_pts-1)), 2)
        idx = np.arange(i0, min(i1, n_pts))
        if len(idx) < 2: continue
        line = pts[idx] + nrm[idx]*(offs[k] + np.sin(idx*0.7 + k)*width*0.02)[:, None]
        bounds = np.linspace(0, len(idx), 7).astype(int)
        for b in range(6):
            if gaps[k, b]: continue
            seg = line[bounds[b]:bounds[b+1]]
            if len(seg) > 1: d.line([tuple(p) for p in seg], fill=(*col, max(int(alpha[k]*(1 - 0.55*(bounds[b]/len(idx)))), 25)), width=int(thick[k]))
    return layer
def _roller(w, h, r, col, frac):
    pts = _cut(_resample(np.stack([np.linspace(-0.06*w, 1.06*w, 6), r.uniform(0.3, 0.7)*h + r.uniform(-0.08, 0.08, 6)*h], 1), 80), frac)
    half = r.uniform(0.045, 0.085) * min(w, h); pad = int(half*2.2) + 8
    x0, y0 = max(int(pts[:, 0].min())-pad, 0), max(int(pts[:, 1].min())-pad, 0)
    x1, y1 = min(int(pts[:, 0].max())+pad, w), min(int(pts[:, 1].max())+pad, h)
    gw, gh = max(x1-x0, 1), max(y1-y0, 1); cw, ch = max(gw//4, 2), max(gh//4, 2)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32); xx, yy = xx*4 + x0, yy*4 + y0
    dist = np.full((ch, cw), 1e9, np.float32)
    en = r.normal(0, 1, len(pts)).cumsum(); en /= (np.abs(en).max() + 1e-6)
    for i in range(0, len(pts)-1, 2):
        a, b = pts[i], pts[min(i+2, len(pts)-1)]; ab = b - a
        tt = np.clip(((xx-a[0])*ab[0] + (yy-a[1])*ab[1]) / (float(ab @ ab) + 1e-6), 0, 1)
        dist = np.minimum(dist, np.hypot(xx-(a[0]+tt*ab[0]), yy-(a[1]+tt*ab[1])) - half*(1 + 0.28*en[i]))
    inside, noise, alpha = dist < 0, r.random((ch, cw)).astype(np.float32), np.zeros((ch, cw), np.uint8)
    alpha[inside & (noise > 0.16)] = int(r.integers(150, 205))
    alpha[(dist > -half*0.22) & inside & (noise > 0.05)] = 235
    rgba = np.zeros((ch, cw, 4), np.uint8); rgba[..., :3], rgba[..., 3] = col, alpha
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); img.paste(Image.fromarray(rgba, "RGBA").resize((gw, gh), Image.NEAREST), (x0, y0))
    return img

def _spray(w, h, r, col, frac):
    pts = _cut(_resample(np.stack([np.linspace(0.1*w, 0.9*w, 5), r.uniform(0.3, 0.6, 5)*h], 1), 70), frac)
    n, rc, halo = len(pts), r.uniform(0.014, 0.028) * min(w, h), r.uniform(0.055, 0.11) * min(w, h)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for p in pts[::2]: d.ellipse([p[0] - rc, p[1] - rc, p[0] + rc, p[1] + rc], fill=(*col, 165))
    layer = layer.filter(ImageFilter.GaussianBlur(max(3, int(rc * 0.6)))); d = ImageDraw.Draw(layer)
    m_cnt = int(1400 * frac) + 120; idx, ang, dist = r.integers(0, n, m_cnt), r.uniform(0, math.tau, m_cnt), (r.random(m_cnt) ** 0.65) * halo
    for x, y in zip((pts[idx, 0] + np.cos(ang) * dist).astype(int), (pts[idx, 1] + np.sin(ang) * dist).astype(int)):
        if 0 <= x < w and 0 <= y < h:
            sz = int(r.integers(1, 4)); d.ellipse([x - sz, y - sz, x + sz, y + sz], fill=(*col, int(r.integers(75, 225))))
    for p in pts[::max(1, n // 7)]:
        if r.random() < 0.65:
            dw, x0, y0 = int(r.integers(3, 8)), int(p[0]), int(p[1])
            y1 = min(h - 1, int(y0 + r.uniform(0.05, 0.24) * h * frac))
            d.line([(x0, y0), (x0, y1)], fill=(*col, 230), width=dw); d.ellipse([x0 - dw, y1 - dw, x0 + dw, y1 + dw], fill=(*col, 245))
    return layer

def _splatter(w, h, r, col, frac):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy, throw_ang = r.uniform(0.18, 0.82) * w, r.uniform(0.18, 0.82) * h, r.uniform(0, math.tau)
    rad = r.uniform(0.035, 0.085) * min(w, h) * (0.3 + 0.7 * frac)
    angs = np.linspace(0, math.tau, 28, endpoint=False)
    d.polygon([(int(cx + math.cos(a) * rr), int(cy + math.sin(a) * rr)) for a, rr in zip(angs, rad * r.uniform(0.45, 1.45, 28))], fill=(*col, 235))
    for _ in range(int(r.integers(24, 52))):
        a = throw_ang + r.normal(0, 0.55) if r.random() < 0.7 else r.uniform(0, math.tau)
        dist, stretch, lw = r.uniform(0.8, 4.5) * rad * frac, r.uniform(1.5, 4.5) * max(2, rad * 0.14), int(r.integers(2, 7))
        x1, y1 = cx + math.cos(a) * dist, cy + math.sin(a) * dist; x2, y2 = x1 + math.cos(a) * stretch, y1 + math.sin(a) * stretch
        d.line([(int(x1), int(y1)), (int(x2), int(y2))], fill=(*col, int(r.integers(150, 245))), width=lw)
        d.ellipse([int(x2 - lw), int(y2 - lw), int(x2 + lw), int(y2 + lw)], fill=(*col, 245))
    return layer

def draw_paint_and_spray(w, h, rng, colors, progress=0.5, is_anim=False):
    r, w, h, canvas = _rng(rng), int(w), int(h), Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    if not colors: return canvas
    layers, tools, p = int(r.integers(3, 7)), [_marker, _brush, _roller, _spray, _splatter], min(max(float(progress), 0.0), 1.0)
    primary = int(r.integers(0, len(tools)))
    for i in range(layers):
        t_start = i * (0.55 / max(1, layers))
        if is_anim and p < t_start: continue
        frac = _ease_out((p - t_start) / 0.35) if is_anim else 1.0
        fn = tools[primary] if (i == 0 or r.random() < 0.65) else tools[int(r.integers(0, len(tools)))]
        canvas = Image.alpha_composite(canvas, fn(w, h, r, _col(colors, i), frac))
    return canvas
