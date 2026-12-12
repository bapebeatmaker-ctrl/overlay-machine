"""textures.py — текстуры и оверлеи для генератора клипов.

Слот 2: draw_corrugated_cardboard — картонные полосы поверх видео
        (классическая гофра + печатный картон как на эталонных скринах).
Служебные: fast_erode, draw_film_frames, draw_dust_and_scratches.

Стек: Python 3.10+, Pillow, NumPy. Все функции возвращают RGBA.
"""
from __future__ import annotations

import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# ================= СЛОТ 2: КАРТОННЫЕ ПОЛОСЫ (ОВЕРЛЕЙ) =================

_CC_CACHE = {}


def _cc_rng(rng):
    if isinstance(rng, np.random.Generator):
        return rng
    if hasattr(rng, "getstate"):
        return np.random.default_rng(abs(hash(str(rng.getstate()))) % (2**64))
    if hasattr(rng, "getrandbits"):
        return np.random.default_rng(rng.getrandbits(64))
    return np.random.default_rng(abs(hash(rng)) % (2**64))


def _cc_key(rng, w, h, base_rgb):
    if isinstance(rng, np.random.Generator):
        sig = str(rng.bit_generator.state)
    elif hasattr(rng, "getstate"):
        sig = str(rng.getstate())
    else:
        sig = str(hash(rng))
    return (sig, w, h, tuple(int(v) for v in base_rgb[:3]))


def _cc_flute_strip(L, T, base_rgb, phase=0.0, grain_seed=0, teeth=12, tiers=2, antiphase=False):
    """Классическая открытая гофра: рваные кромки лайнера, треугольный
    зигзаг, тёмная глубина ячеек (-40%), светлые рёбра, крапчатое зерно."""
    base = np.asarray(base_rgb[:3], np.float32)
    lum = float(base @ [0.299, 0.587, 0.114])
    light = lum > 200
    body = (np.array([214, 216, 222], np.float32) if light
            else base * 0.72 + np.array([235, 228, 214], np.float32) * 0.28)
    xx = np.arange(L, dtype=np.float32)[None, :]
    yy = np.arange(T, dtype=np.float32)[:, None]
    edge = max(int(T * 0.10), 3)
    gr = np.random.default_rng(grain_seed)
    ar = np.arange(L, dtype=np.float32)
    jag_t = gr.uniform(0, edge * .9, L).astype(np.float32) + np.sin(ar * .13 + gr.uniform(0, 6)) * edge * .25
    jag_b = gr.uniform(0, edge * .9, L).astype(np.float32) + np.sin(ar * .11 + gr.uniform(0, 6)) * edge * .25
    top = edge + jag_t[None, :]
    bot = T - edge - jag_b[None, :]
    inside = (yy > top) & (yy < bot)
    tier_h = (T - 2 * edge) / tiers
    ty = (yy - edge) / tier_h
    tidx = np.clip(ty.astype(np.int32), 0, tiers - 1)
    local = ty - tidx
    ph = phase + tidx * (0.5 if antiphase else 0.0)
    tri = np.abs(((xx / (L / teeth) + ph) % 1.0) * 2 - 1.0)
    liner = np.broadcast_to((local < 0.10) | (local > 0.92), (T, L))
    dist = np.abs(local - (0.14 + tri * 0.74))
    rib = dist < 0.085
    cell = (~rib) & (~liner)
    depth = body * 0.60
    rib_col = (np.array([246, 244, 238], np.float32) if light
               else body * 0.35 + np.array([250, 248, 242], np.float32) * 0.65)
    liner_col = np.clip(body * 1.06, 0, 255)
    pal = np.stack([body, depth, rib_col, liner_col])
    idx = np.zeros((T, L), np.uint8)
    idx[cell] = 1
    idx[rib] = 2
    idx[liner] = 3
    rgb = pal[idx]
    shade = (np.clip(1 - dist * 1.6, 0, 1) * 0.2 * cell).astype(np.float32)
    rgb *= 1 - shade[..., None]
    rim = inside & ((yy < top + 3) | (yy > bot - 3))
    rgb[rim] = np.clip(rgb[rim] * 1.12 + 10, 0, 255)
    n1 = gr.random((T, L), dtype=np.float32)
    n2 = gr.random((T, L), dtype=np.float32)
    rgb[n1 > 0.965] += 38
    rgb[n2 > 0.975] *= 0.55
    rgb += (gr.random((T, L, 1), dtype=np.float32) - 0.5) * 11
    out = np.empty((T, L, 4), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[..., 3] = inside * 255
    return Image.fromarray(out, "RGBA")


def _cc_printed_flute(L, T, base_rgb, phase=0.0, grain_seed=0, teeth=14, tiers=3):
    """Печатный гофрокартон (как на эталонных скринах): серо-голубое тело,
    белёсые волнистые линии зигзага по ярусам, плотное чёрно-белое зерно."""
    base = np.asarray(base_rgb[:3], np.float32)
    lum = float(base @ [0.299, 0.587, 0.114])
    light = lum > 200
    body = (np.array([168, 176, 188], np.float32) if light
            else base * 0.55 + np.array([168, 176, 188], np.float32) * 0.45)
    xx = np.arange(L, dtype=np.float32)[None, :]
    yy = np.arange(T, dtype=np.float32)[:, None]
    edge = max(int(T * 0.06), 2)
    gr = np.random.default_rng(grain_seed)
    top = edge
    bot = T - edge
    inside = (yy >= top) & (yy < bot)
    tier_h = (T - 2 * edge) / tiers
    ty = (yy - edge) / tier_h
    tidx = np.clip(ty.astype(np.int32), 0, tiers - 1)
    local = ty - tidx
    ph = phase + tidx * 0.5
    wave = 0.5 + 0.5 * np.sin((xx / (L / teeth) + ph) * 2 * math.pi)
    rib_y = 0.12 + wave * 0.76
    dist = np.abs(local - rib_y)
    rib = dist < 0.075
    divider = (local < 0.04) | (local > 0.96)
    line = rib | divider
    rgb = np.broadcast_to(body, (T, L, 3)).copy()
    rgb[line] = np.array([244, 244, 240], np.float32)
    n_black = gr.random((T, L), dtype=np.float32)
    n_white = gr.random((T, L), dtype=np.float32)
    mask_b = n_black > 0.82
    rgb[mask_b] = rgb[mask_b] * 0.45
    mask_w = n_white > 0.90
    rgb[mask_w] = np.clip(rgb[mask_w] + 70, 0, 255)
    rgb += (gr.random((T, L, 1), dtype=np.float32) - 0.5) * 14
    out = np.empty((T, L, 4), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[..., 3] = inside * 255
    return Image.fromarray(out, "RGBA")


def draw_corrugated_cardboard(w, h, rng, base_rgb, progress=0.5, is_anim=False):
    """Слот «2. КАРТОН»: прозрачный оверлей открытой гофры.

    Полосы/ленты/угловые куски на сквозной альфе — без рамок.
    ~40% генераций — печатный картон (как на скринах), остальное —
    классический flute reveal. 5 ориентаций, 3 масштаба гофры,
    встречная фаза, адаптация под цвет, stop-motion ~9 FPS.
    """
    r = _cc_rng(rng)
    w, h = int(w), int(h)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = min(max(float(progress), 0.0), 1.0)

    key = _cc_key(rng, w, h, base_rgb)
    plan = _CC_CACHE.get(key)
    if plan is None:
        kind = int(r.integers(0, 5))
        teeth = int(r.choice([r.integers(6, 10), r.integers(10, 17), r.integers(20, 31)]))
        tiers = int(r.integers(2, 4))
        anti = bool(r.random() < 0.3)
        printed = bool(r.random() < 0.4)
        if printed:
            teeth = int(r.uniform(10, 20))
            tiers = int(r.integers(3, 5))
        plan = dict(kind=kind, teeth=teeth, tiers=tiers, anti=anti,
                    printed=printed, u=r.random(16))
        if len(_CC_CACHE) > 8:
            _CC_CACHE.clear()
        _CC_CACHE[key] = plan
    u = plan["u"]

    step = int(p * 27) if is_anim else 0
    phase = step * 0.11
    gseed = step * 7919 + 13
    diag = math.hypot(w, h)

    def make(L, T, off=0.0):
        if plan["printed"]:
            return _cc_printed_flute(int(L), max(int(T), 24), base_rgb,
                                     phase=phase + off,
                                     grain_seed=gseed + int(off * 1000),
                                     teeth=plan["teeth"], tiers=plan["tiers"])
        return _cc_flute_strip(int(L), max(int(T), 24), base_rgb,
                               phase=phase + off,
                               grain_seed=gseed + int(off * 1000),
                               teeth=plan["teeth"], tiers=plan["tiers"],
                               antiphase=plan["anti"])

    kind = plan["kind"]
    if kind == 0:                                   # горизонтальная полоса
        T = (0.14 + 0.10 * u[0]) * h
        cy = (0.5, 0.18, 0.82)[int(u[1] * 3) % 3] * h
        s = make(w * 1.15, T)
        img.alpha_composite(s, (int(-w * 0.075), int(cy - T / 2)))
    elif kind == 1:                                 # двойная/тройная параллель
        n = 2 + int(u[0] * 2)
        T = (0.09 + 0.05 * u[1]) * h
        gap = (0.05 + 0.05 * u[2]) * h
        y = (h - (n * T + (n - 1) * gap)) / 2
        for i in range(n):
            s = make(w * 1.15, T, off=i * 0.37)
            img.alpha_composite(s, (int(-w * 0.075), int(y + i * (T + gap))))
    elif kind == 2:                                 # диагональ -35..+35
        ang = -35 + 70 * u[0]
        T = (0.13 + 0.09 * u[1]) * min(w, h)
        s = make(diag * 1.2, T).rotate(ang, expand=True, resample=Image.BILINEAR)
        img.alpha_composite(s, (int((w - s.width) / 2), int((h - s.height) / 2)))
    elif kind == 3:                                 # вертикаль у края
        T = (0.14 + 0.10 * u[0]) * w
        cx = (0.12, 0.88)[int(u[1] * 2) % 2] * w
        s = make(h * 1.15, T).rotate(90, expand=True)
        img.alpha_composite(s, (int(cx - s.width / 2), int(-h * 0.075)))
    else:                                           # угловой рваный кусок
        T = (0.16 + 0.10 * u[0]) * min(w, h)
        s = make(diag * (0.5 + 0.3 * u[1]), T)
        a = np.asarray(s).copy()
        jr = np.random.default_rng(step * 31 + 7).uniform(0, T * 0.4, 64)
        cut = np.interp(np.arange(a.shape[1]),
                        np.linspace(0, a.shape[1], 64),
                        np.linspace(a.shape[0] * 1.2, -a.shape[0] * 0.2, 64) + jr)
        yy = np.arange(a.shape[0])[:, None]
        a[..., 3][yy > cut[None, :]] = 0
        ang = (20 + 30 * u[2]) if u[3] < 0.5 else -(20 + 30 * u[2])
        s = Image.fromarray(a, "RGBA").rotate(ang, expand=True, resample=Image.BILINEAR)
        corner = int(u[4] * 4) % 4
        px = -s.width // 3 if corner in (0, 2) else w - s.width * 2 // 3
        py = -s.height // 3 if corner in (0, 1) else h - s.height * 2 // 3
        img.alpha_composite(s, (int(px), int(py)))
    return img


# ================= СЛУЖЕБНЫЕ / ДРУГИЕ СЛОТЫ =================

def fast_erode(img, radius=2):
    """Быстрая эрозия альфа-канала через MinFilter (PIL, без циклов)."""
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    a = img.getchannel("A")
    k = max(int(radius) * 2 + 1, 3)
    a = a.filter(ImageFilter.MinFilter(k))
    out = img.copy()
    out.putalpha(a)
    return out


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

