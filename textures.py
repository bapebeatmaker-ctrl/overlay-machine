import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

_CC_CACHE, _CP_CACHE = {}, {}

def _cc_sig(rng):
    if isinstance(rng, np.random.Generator): return str(rng.bit_generator.state)
    if hasattr(rng, "getstate"): return str(rng.getstate())
    return str(hash(rng))

def _cc_flute_strip(L, T, base_rgb, phase=0.0, grain_seed=0, teeth=12, tiers=2, antiphase=False):
    sL, sT = max(int(L * 0.5), 16), max(int(T * 0.5), 12)
    base = np.asarray(base_rgb[:3], np.float32)
    light = float(base @ [0.299, 0.587, 0.114]) > 200
    body = (np.array([218, 220, 226], np.float32) if light else base * 0.76 + np.array([235, 228, 214], np.float32) * 0.24)
    xx, yy = np.arange(sL, dtype=np.float32)[None, :], np.arange(sT, dtype=np.float32)[:, None]
    edge, gr, ar = max(int(sT * 0.08), 2), np.random.default_rng(grain_seed), np.arange(sL, dtype=np.float32)
    top = edge + (gr.uniform(0, edge * .7, sL).astype(np.float32) + np.sin(ar * .26 + gr.uniform(0, 6)) * edge * .2)[None, :]
    bot = sT - edge - (gr.uniform(0, edge * .7, sL).astype(np.float32) + np.sin(ar * .22 + gr.uniform(0, 6)) * edge * .2)[None, :]
    inside = (yy > top) & (yy < bot)
    ty = (yy - edge) / ((sT - 2 * edge) / tiers)
    tidx = np.clip(ty.astype(np.int32), 0, tiers - 1)
    local = ty - tidx
    tri = np.abs(((xx / (sL / teeth) + phase + tidx * (0.5 if antiphase else 0.0)) % 1.0) * 2 - 1.0)
    liner = np.broadcast_to((local < 0.11) | (local > 0.91), (sT, sL))
    dist = np.abs(local - (0.15 + tri * 0.72))
    rib, cell = dist < 0.095, (dist >= 0.095) & (~liner)
    rib_col = (np.array([248, 246, 240], np.float32) if light else body * 0.30 + np.array([250, 248, 242], np.float32) * 0.70)
    pal = np.stack([body, body * 0.56, rib_col, np.clip(body * 1.08, 0, 255)])
    idx = np.zeros((sT, sL), np.uint8); idx[cell], idx[rib], idx[liner] = 1, 2, 3
    rgb = pal[idx] * (1 - (np.clip(1 - dist * 1.5, 0, 1) * 0.18 * cell).astype(np.float32)[..., None])
    rim = inside & ((yy < top + 2) | (yy > bot - 2))
    rgb[rim] = np.clip(rgb[rim] * 1.10 + 8, 0, 255)
    rgb[gr.random((sT, sL), dtype=np.float32) > 0.985] += 24
    rgb[gr.random((sT, sL), dtype=np.float32) > 0.990] *= 0.72
    rgb += (gr.random((sT, sL, 1), dtype=np.float32) - 0.5) * 7
    out = np.empty((sT, sL, 4), np.uint8); out[..., :3], out[..., 3] = np.clip(rgb, 0, 255).astype(np.uint8), inside * 255
    return Image.fromarray(out, "RGBA").resize((int(L), max(int(T), 24)), Image.Resampling.BILINEAR)

def _torn_cardboard_patch(w, h, base_rgb, phase, grain_seed, u):
    pw, ph = int(w * (0.48 + 0.34 * u[0])), int(h * (0.34 + 0.32 * u[1]))
    strip = _cc_flute_strip(pw, ph, base_rgb, phase=phase, grain_seed=grain_seed, teeth=8 + int(u[2] * 12), tiers=2 + int(u[3] * 2), antiphase=(u[4] > 0.5))
    mask = Image.new("L", (pw, ph), 0)
    r = random.Random(int(u[5] * 99999))
    pts = [
        (r.randint(0, int(pw * 0.16)), r.randint(0, int(ph * 0.22))),
        (int(pw * 0.5), r.randint(0, int(ph * 0.14))),
        (r.randint(int(pw * 0.84), pw), r.randint(0, int(ph * 0.24))),
        (r.randint(int(pw * 0.88), pw), int(ph * 0.5)),
        (r.randint(int(pw * 0.82), pw), r.randint(int(ph * 0.76), ph)),
        (int(pw * 0.5), r.randint(int(ph * 0.86), ph)),
        (r.randint(0, int(pw * 0.18)), r.randint(int(ph * 0.76), ph)),
        (r.randint(0, int(pw * 0.12)), int(ph * 0.5)),
    ]
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    bevel = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(bevel, "RGBA").polygon(pts, outline=(245, 242, 235, 210), width=max(3, min(pw, ph) // 45))
    strip.putalpha(mask)
    return Image.alpha_composite(strip, bevel)

def draw_corrugated_cardboard(w, h, rng, base_rgb, progress=0.5, is_anim=False):
    w, h, sig = int(w), int(h), _cc_sig(rng)
    img, p = Image.new("RGBA", (w, h), (0, 0, 0, 0)), min(max(float(progress), 0.0), 1.0)
    key = (sig, w, h, tuple(int(v) for v in base_rgb[:3]))
    plan = _CC_CACHE.get(key)
    if plan is None:
        r = np.random.default_rng(abs(hash(sig)) % (2**64))
        plan = dict(kind=int(r.integers(0, 7)), teeth=int(r.choice([r.integers(7, 11), r.integers(11, 17), r.integers(18, 26)])), tiers=int(r.integers(2, 4)), anti=bool(r.random() < 0.35), u=r.random(16))
        if len(_CC_CACHE) > 16: _CC_CACHE.clear()
        _CC_CACHE[key] = plan
    u, step = plan["u"], int(p * 27) if is_anim else 0
    phase, gseed, diag = step * 0.11, step * 7919 + 13, math.hypot(w, h)
    def make(L, T, off=0.0):
        return _cc_flute_strip(int(L), max(int(T), 24), base_rgb, phase=phase + off, grain_seed=gseed + int(off * 1000), teeth=plan["teeth"], tiers=plan["tiers"], antiphase=plan["anti"])
    kind = plan["kind"]
    if kind in (0, 1):
        cnt = 1 if kind == 0 else 2
        for i in range(cnt):
            patch = _torn_cardboard_patch(w, h, base_rgb, phase + i * 0.4, gseed + i * 97, np.roll(u, i * 3))
            rot = patch.rotate(-22 + 44 * u[(i + 6) % 16] + (math.sin(p * math.tau + i) * 4 if is_anim else 0), expand=True, resample=Image.Resampling.BILINEAR)
            cx = int(w * (0.5 if cnt == 1 else (0.34 if i == 0 else 0.68)))
            cy = int(h * (0.5 if cnt == 1 else (0.32 if i == 0 else 0.68)))
            img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))
    elif kind == 2:
        T, cy = (0.14 + 0.10 * u[0]) * h, (0.5, 0.18, 0.82)[int(u[1] * 3) % 3] * h
        img.alpha_composite(make(w * 1.15, T), (int(-w * 0.075), int(cy - T / 2)))
    elif kind == 3:
        n, T, gap = 2 + int(u[0] * 2), (0.09 + 0.05 * u[1]) * h, (0.05 + 0.05 * u[2]) * h
        y = (h - (n * T + (n - 1) * gap)) / 2
        for i in range(n): img.alpha_composite(make(w * 1.15, T, off=i * 0.37), (int(-w * 0.075), int(y + i * (T + gap))))
    elif kind == 4:
        ang, T = -35 + 70 * u[0], (0.13 + 0.09 * u[1]) * min(w, h)
        s = make(diag * 1.2, T).rotate(ang, expand=True, resample=Image.Resampling.BILINEAR)
        img.alpha_composite(s, (int((w - s.width) / 2), int((h - s.height) / 2)))
    elif kind == 5:
        T, cx = (0.14 + 0.10 * u[0]) * w, (0.12, 0.88)[int(u[1] * 2) % 2] * w
        s = make(h * 1.15, T).rotate(90, expand=True); img.alpha_composite(s, (int(cx - s.width / 2), int(-h * 0.075)))
    else:
        T = (0.16 + 0.10 * u[0]) * min(w, h); s = make(diag * (0.5 + 0.3 * u[1]), T); a = np.asarray(s).copy()
        jr = np.random.default_rng(step * 31 + 7).uniform(0, T * 0.4, 64)
        cut = np.interp(np.arange(a.shape[1]), np.linspace(0, a.shape[1], 64), np.linspace(a.shape[0] * 1.2, -a.shape[0] * 0.2, 64) + jr)
        a[..., 3][np.arange(a.shape[0])[:, None] > cut[None, :]] = 0
        s = Image.fromarray(a, "RGBA").rotate((20 + 30 * u[2]) if u[3] < 0.5 else -(20 + 30 * u[2]), expand=True, resample=Image.Resampling.BILINEAR)
        corner = int(u[4] * 4) % 4
        img.alpha_composite(s, (int(-s.width // 3 if corner in (0, 2) else w - s.width * 2 // 3), int(-s.height // 3 if corner in (0, 1) else h - s.height * 2 // 3)))
    return img

def _cp_vnoise(r, gh, gw, cy, cx):
    cell = r.random((max(int(cy), 2), max(int(cx), 2))).astype(np.float32)
    return np.asarray(Image.fromarray((cell * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR), np.float32) / 255.0

def _cp_voronoi(gw, gh, r, n):
    cw, ch = max(gw // 3, 8), max(gh // 3, 8)
    pts = r.uniform(0, 1, (n, 2)).astype(np.float32) * np.array([cw, ch], np.float32)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32); X, Y = xx.ravel(), yy.ravel()
    d1 = np.full(ch * cw, 1e9, np.float32); d2 = d1.copy()
    for i in range(n):
        dd = (X - pts[i, 0]) ** 2 + (Y - pts[i, 1]) ** 2; m = dd < d1
        d2, d1 = np.where(m, d1, np.minimum(d2, dd)), np.minimum(d1, dd)
    edge = np.sqrt(d2) - np.sqrt(d1); edge /= edge.max() + 1e-6
    return np.asarray(Image.fromarray((edge.reshape(ch, cw) * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR), np.float32) / 255.0

def _cp_creases(gw, gh, r, n, width_scale=1.0):
    cw, ch = max(gw // 3, 8), max(gh // 3, 8)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32); ridge = np.zeros((ch, cw), np.float32)
    for _ in range(n):
        horiz, k = r.random() < .5, int(r.integers(3, 6))
        xs, ys = (np.linspace(-cw * .1, cw * 1.1, k), r.uniform(.1, .9) * ch + r.uniform(-.25, .25, k) * ch) if horiz else (r.uniform(.1, .9) * cw + r.uniform(-.25, .25, k) * cw, np.linspace(-ch * .1, ch * 1.1, k))
        pts, wd, sign, acc = np.stack([xs, ys], 1).astype(np.float32), r.uniform(.008, .02) * min(cw, ch) * width_scale * (3 ** .5), 1.0 if r.random() < .6 else -1.0, np.zeros((ch, cw), np.float32)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]; ab = b - a
            tt = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (float(ab @ ab) + 1e-6), 0, 1)
            np.maximum(acc, np.clip(1 - np.hypot(xx - (a[0] + tt * ab[0]), yy - (a[1] + tt * ab[1])) / wd, 0, 1) ** 0.7, out=acc)
        ridge = np.maximum(ridge, acc) if sign > 0 else np.minimum(ridge, -acc)
    return np.asarray(Image.fromarray(((ridge * .5 + .5) * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR), np.float32) / 255.0 * 2 - 1
def _cp_height(gw, gh, r, variant):
    if variant == 0:
        Hm, sharp = _cp_voronoi(gw, gh, r, int(r.integers(25, 40))) * .35 + _cp_creases(gw, gh, r, int(r.integers(5, 9)), 1.3) * .65, 1.0
    elif variant == 1:
        Hm, sharp = _cp_voronoi(gw, gh, r, int(r.integers(40, 56))) * .3 + _cp_voronoi(gw, gh, r, int(r.integers(25, 40))) * .25 + _cp_creases(gw, gh, r, int(r.integers(8, 13)), 1.0) * .45, .9
    elif variant == 2:
        Hm, sharp = _cp_vnoise(r, gh, gw, 5, 5) * .4 + _cp_vnoise(r, gh, gw, 10, 10) * .2 + _cp_creases(gw, gh, r, int(r.integers(5, 8)), 2.2) * .4, .45
    elif variant == 3:
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32); Hm = np.zeros((gh, gw), np.float32); nfold = int(r.choice([2, 3]))
        for i in range(1, nfold + 1):
            for axis in (0, 1):
                pos, coord, wd = (i / (nfold + 1)) * (gw if axis == 0 else gh), xx if axis == 0 else yy, min(gw, gh) * .012
                Hm = np.maximum(Hm, (np.clip(1 - np.abs(coord - pos) / wd, 0, 1) ** .6) * (1 if (i + axis) % 2 else -.8))
        Hm, sharp = Hm * .7 + _cp_voronoi(gw, gh, r, 30) * .18 + _cp_vnoise(r, gh, gw, 7, 7) * .12, .85
    else:
        Hm, sharp = _cp_voronoi(gw, gh, r, int(r.integers(25, 40))) * .3 + _cp_creases(gw, gh, r, int(r.integers(6, 10)), 1.6) * .5 + _cp_vnoise(r, gh, gw, 6, 6) * .2, .6
    return Hm.astype(np.float32), sharp

def _cp_shade(Hm, color_rgb, light_angle, sharp, r, gh, gw):
    base = np.asarray(color_rgb[:3], np.float32); lum, sat = float(base @ [.299, .587, .114]), float(base.max() - base.min())
    whiteish = lum > 200 and sat < 28
    if whiteish: base = np.array([244, 243, 240], np.float32)
    gy, gx = np.gradient(Hm); g95 = float(np.percentile(np.hypot(gx[::3, ::3], gy[::3, ::3]), 95)) + 1e-6
    k = (0.55 + 0.75 * sharp) / g95; nx, ny = -gx * k, -gy * k; lx, ly, lz = math.cos(light_angle), math.sin(light_angle), .7
    lambert = np.clip((nx * lx + ny * ly + lz) / (np.sqrt(nx * nx + ny * ny + 1.0) * math.sqrt(lx * lx + ly * ly + lz * lz)), 0, 1)
    shade = .62 + .38 * lambert ** .65; rgb = base[None, None, :] * shade[..., None]
    hi = lambert > .55; spec = np.zeros_like(lambert)
    spec[hi] = lambert[hi] ** (14 + 22 * sharp) * (.7 * sharp + .35 * (1 - lum / 255))
    rgb += spec[..., None] * (255 - rgb) * 1.25
    shadow = np.clip((.9 - shade) * 2.6, 0, 1)
    tint = (np.array([-16, -7, 12], np.float32) if r.random() < .5 else np.array([12, 4, -12], np.float32)) if whiteish else -base * .25
    rgb += shadow[..., None] * tint[None, None, :] + (_cp_vnoise(r, gh, gw, max(gh // 3, 8), max(gw // 2, 4)) - .5)[..., None] * 5
    return np.clip(rgb, 0, 255).astype(np.uint8)

def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    sig = _cc_sig(rng)
    r0 = rng if isinstance(rng, np.random.Generator) else np.random.default_rng(abs(hash(sig)) % (2**64))
    w, h, step = int(w), int(h), int(min(max(float(progress), 0.0), 1.0) * 24)
    key = (sig, w, h, tuple(int(v) for v in color_rgb[:3]), step)
    if key in _CP_CACHE: return _CP_CACHE[key].copy()
    variant, base_seed, light, gw, gh = int(r0.integers(0, 5)), int(r0.integers(0, 2**31)), float(r0.uniform(0, 2 * math.pi)), max(w // 2, 8), max(h // 2, 8)
    r = np.random.default_rng(base_seed + step * 7919)
    Hm, sharp = _cp_height(gw, gh, r, variant)
    rgb = _cp_shade(Hm, color_rgb, light, sharp, r, gh, gw)
    res_rgb = np.asarray(Image.fromarray(rgb, "RGB").resize((w, h), Image.BILINEAR))
    res = Image.fromarray(np.concatenate([res_rgb, np.full((h, w, 1), 255, np.uint8)], axis=2), "RGBA")
    if len(_CP_CACHE) > 48: _CP_CACHE.clear()
    _CP_CACHE[key] = res
    return res.copy()

def draw_film_frames(w, h, rng, base_rgb, progress=0.0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); draw = ImageDraw.Draw(img, "RGBA")
    mode = rng.randint(0, 4); f_rng = random.Random(rng.randint(1, 99999) + int(progress * 12) * 313)
    jx, jy, dark = f_rng.randint(-4, 4), f_rng.randint(-5, 5), (14, 15, 18, 245)
    if mode in (0, 1):
        bw, step = max(36, int(w * 0.11)), max(54, h // 14); draw.rectangle([0, 0, bw, h], fill=dark); draw.rectangle([w - bw, 0, w, h], fill=dark)
        sh, hw, hh = int((progress * h * 2.5) % step), int(bw * 0.46), int(step * 0.48)
        for y in range(-step + sh, h + step, step):
            draw.rounded_rectangle([bw // 2 - hw // 2 + jx, y + jy, bw // 2 + hw // 2 + jx, y + hh + jy], radius=6, fill=(245, 245, 242, 235))
            if mode == 1: draw.rounded_rectangle([w - bw // 2 - hw // 2 + jx, y + jy, w - bw // 2 + hw // 2 + jx, y + hh + jy], radius=6, fill=(245, 245, 242, 235))
    elif mode == 2:
        bh, step = max(44, int(h * 0.09)), max(56, w // 9); draw.rectangle([0, 0, w, bh], fill=dark); draw.rectangle([0, h - bh, w, h], fill=dark)
        sh = int((progress * w * 2.2) % step)
        for x in range(-step + sh, w + step, step):
            draw.rounded_rectangle([x + jx, bh // 4, x + int(step * 0.52) + jx, bh * 3 // 4], radius=6, fill=(240, 238, 230, 220))
            draw.rounded_rectangle([x + jx, h - bh * 3 // 4, x + int(step * 0.52) + jx, h - bh // 4], radius=6, fill=(240, 238, 230, 220))
    elif mode == 3:
        bw, bh, mask = int(w * 0.07), int(h * 0.06), Image.new("L", (w, h), 255)
        ImageDraw.Draw(mask).rounded_rectangle([bw + jx, bh + jy, w - bw + jx, h - bh + jy], radius=max(40, w // 9), fill=0)
        img = Image.new("RGBA", (w, h), (10, 10, 12, 248)); img.putalpha(mask.filter(ImageFilter.GaussianBlur(3.5)))
    else:
        bw, step = max(65, int(w * 0.18)), max(90, h // 8); draw.rectangle([w - bw, 0, w, h], fill=dark); sh = int((progress * h * 4.0) % step)
        for y in range(-step + sh, h + step, step): draw.rounded_rectangle([w - int(bw * 0.72), y, w - int(bw * 0.22), y + int(step * 0.52)], radius=10, fill=(245, 245, 245, 215))
    return img

def draw_dust_and_scratches(w, h, rng, base_rgb, progress=0.0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); draw = ImageDraw.Draw(img, "RGBA")
    base_seed = rng.randint(1, 999999)
    mode = rng.randint(0, 3)
    tick = int(progress * 72)
    f_rng = random.Random(base_seed + tick * 7919)

    if mode in (0, 2):
        specks = f_rng.randint(260, 480) if mode == 2 else f_rng.randint(120, 240)
        for _ in range(specks):
            px, py = f_rng.randint(0, w), f_rng.randint(0, h)
            r = f_rng.choice([1, 1, 2, 3, 4])
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(*base_rgb, f_rng.randint(140, 255)))
        for _ in range(f_rng.randint(8, 18)):
            cx, cy, ang, pts = f_rng.randint(0, w), f_rng.randint(0, h), f_rng.uniform(0, math.tau), []
            for _ in range(f_rng.randint(5, 11)):
                ang += f_rng.uniform(-0.8, 0.8); cx += math.cos(ang) * f_rng.randint(6, 18); cy += math.sin(ang) * f_rng.randint(6, 18); pts.append((int(cx), int(cy)))
            draw.line(pts, fill=(*base_rgb, f_rng.randint(165, 255)), width=f_rng.choice([1, 2]))

    if mode in (1, 2):
        h_rng = random.Random(base_seed + (tick // 2) * 3571)
        for _ in range(h_rng.randint(3, 7)):
            cx, cy, ang = h_rng.randint(int(w * 0.1), int(w * 0.9)), h_rng.randint(int(h * 0.1), int(h * 0.9)), h_rng.uniform(0, math.tau)
            pts = [(cx, cy)]
            for _ in range(h_rng.randint(8, 16)):
                ang += h_rng.uniform(-0.65, 0.65); cx += math.cos(ang) * h_rng.randint(12, 26); cy += math.sin(ang) * h_rng.randint(12, 26); pts.append((int(cx), int(cy)))
            draw.line(pts, fill=(*base_rgb, h_rng.randint(190, 255)), width=h_rng.choice([2, 3]))

    if mode in (0, 3):
        s_rng = random.Random(base_seed + (tick // 3) * 1009)
        for _ in range(s_rng.randint(6, 15) if mode == 3 else s_rng.randint(3, 8)):
            x = s_rng.randint(0, w) + int(math.sin(progress * math.tau * 3 + s_rng.uniform(0, 6)) * 18)
            y_start = s_rng.randint(0, h // 2) if s_rng.random() > 0.5 else 0
            y_end = s_rng.randint(h // 2, h) if s_rng.random() > 0.5 else h
            pts = [(x + f_rng.randint(-3, 3), y) for y in range(y_start, y_end + 40, 40)]
            if len(pts) > 1:
                draw.line(pts, fill=(*base_rgb, f_rng.randint(155, 255)), width=s_rng.choice([1, 2, 3]))
    return img
