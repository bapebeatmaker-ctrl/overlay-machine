"""metal_fx.py — слот «13. МЕТАЛЛ»: трафаретный threshold-гранж оверлей.

Высококонтрастный Distress/Threshold-штамп металла на сквозной альфе,
окрашенный в выбранный цвет из colors. Карта рельефа Hm на половинной
сетке -> жёсткий порог -> альфа (0 или 180..255). 6 режимов, stop-motion
~9 FPS, кэш плана по состоянию rng + кэш готовых кадров.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw

__all__ = ["draw_metal_overlay"]

_M_CACHE = {}
_M_FRAMES = {}


def _mrng(rng):
    """Generator из rng БЕЗ мутации его состояния (стабильность между кадрами)."""
    if isinstance(rng, np.random.Generator):
        return rng
    if hasattr(rng, "getstate"):
        seed = abs(hash(str(rng.getstate()))) % (2**64)
    elif hasattr(rng, "getrandbits"):
        seed = rng.getrandbits(64)
    else:
        seed = abs(hash(rng)) % (2**64)
    return np.random.default_rng(seed)


def _rng_key(rng, w, h, colors):
    """Ключ плана по СОСТОЯНИЮ rng (id() ненадёжен после GC)."""
    if isinstance(rng, np.random.Generator):
        st = rng.bit_generator.state
        sig = (st["bit_generator"], str(st.get("state", st)))
    elif hasattr(rng, "getstate"):
        sig = str(rng.getstate())
    else:
        sig = str(hash(rng))
    return (sig, w, h, tuple(tuple(int(v) for v in c[:3]) for c in colors))


def _vnoise(r, gh, gw, cy, cx):
    """Анизотропный value-noise: ячейки cy x cx -> BILINEAR-апскейл."""
    cell = r.random((max(int(cy), 2), max(int(cx), 2))).astype(np.float32)
    im = Image.fromarray((cell * 255).astype(np.uint8), "L").resize((gw, gh), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255.0


def _steel(gw, gh, pr):
    """Режим 1: брашинг шлифовки + резкие продирЫ разной длины/толщины."""
    diag = bool(pr.random() < .4)
    fibers = _vnoise(pr, gh, gw, max(gh // 60, 3), max(gw // 2, 2))
    Hm = fibers * .55 + _vnoise(pr, gh, gw, 6, 6) * .2 + 0.15
    im = Image.fromarray((np.clip(Hm, 0, 1) * 255).astype(np.uint8), "L")
    d = ImageDraw.Draw(im)
    for _ in range(int(pr.integers(14, 30))):
        x0, y0 = pr.uniform(0, gw), pr.uniform(0, gh)
        ang = pr.uniform(-.5, .5) + (math.radians(pr.uniform(-35, 35)) if diag else 0)
        ln = pr.uniform(.08, .5) * gw
        d.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)],
               fill=int(pr.integers(0, 70)), width=int(pr.integers(1, 3)))
    if diag:
        im = im.rotate(pr.uniform(-30, 30), resample=Image.BILINEAR, fillcolor=110)
    return np.asarray(im, np.float32) / 255.0


def _rust(gw, gh, pr):
    """Режим 2: фрактальные многомасштабные раковины + россыпь точек."""
    Hm = np.zeros((gh, gw), np.float32)
    amp = .5
    for cy, cx in ((4, 4), (9, 9), (20, 20), (45, 45)):
        Hm += _vnoise(pr, gh, gw, cy, cx) * amp
        amp *= .55
    Hm /= 1.6
    speck = pr.random((gh, gw)).astype(np.float32)
    Hm[speck > .992] *= .3
    return Hm


def _chips(gw, gh, pr):
    """Режим 3: рваные островки отслоившейся краски + паутина трещин."""
    plates = _vnoise(pr, gh, gw, max(gh // 30, 6), max(gw // 30, 6))
    fine = _vnoise(pr, gh, gw, max(gh // 8, 10), max(gw // 8, 10))
    Hm = plates * .7 + fine * .3
    web = np.abs(plates - .5) < .035
    Hm[web] *= .2
    return Hm


def _weld(gw, gh, pr):
    """Режим 4: 1–3 чешуйчатых шва + заклёпки + паутина усталостных трещин."""
    base = _vnoise(pr, gh, gw, 8, 8) * .18 + 0.05
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "L")
    d = ImageDraw.Draw(im)
    seams = []
    for _ in range(int(pr.integers(1, 4))):
        if pr.random() < .5:
            y0 = pr.uniform(.2, .8) * gh
            ang = math.radians(pr.uniform(-25, 25))
            p0, p1 = (0, y0), (gw, y0 + math.tan(ang) * gw)
        else:
            x0 = pr.uniform(.2, .8) * gw
            ang = math.radians(pr.uniform(-25, 25))
            p0, p1 = (x0, 0), (x0 + math.tan(ang) * gh, gh)
        seams.append((p0, p1))
        wd = max(int(min(gw, gh) * pr.uniform(.035, .06)), 5)
        d.line([p0, p1], fill=235, width=wd)
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        vx, vy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, ny = -vy, vx
        for k in range(int(L / (wd * .8))):          # чешуйки-ripples шва
            t = k / max(int(L / (wd * .8)), 1)
            cx, cy = p0[0] + vx * L * t, p0[1] + vy * L * t
            off = wd * .45
            d.line([(cx - nx * off, cy - ny * off), (cx + nx * off, cy + ny * off)],
                   fill=int(pr.integers(120, 200)), width=max(wd // 4, 1))
        for k in range(int(pr.integers(4, 9))):      # ряды заклёпок
            t = (k + .5) / 8
            cx, cy = p0[0] + vx * L * t, p0[1] + vy * L * t
            rr = wd * .55
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
            d.ellipse([cx - rr * .45, cy - rr * .45, cx + rr * .45, cy + rr * .45], fill=90)
    Hm = np.asarray(im, np.float32) / 255.0
    crack = _vnoise(pr, gh, gw, max(gh // 6, 8), max(gw // 6, 8))
    web = np.abs(crack - .5) < .03
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    near = np.zeros((gh, gw), bool)
    for p0, p1 in seams:
        vx, vy = p1[0] - p0[0], p1[1] - p0[1]
        L2 = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - p0[0]) * vx + (yy - p0[1]) * vy) / L2, 0, 1)
        dd = np.hypot(xx - (p0[0] + tt * vx), yy - (p0[1] + tt * vy))
        near |= dd < min(gw, gh) * .2
    Hm[web & near] = np.maximum(Hm[web & near], .9)
    crack2 = _vnoise(pr, gh, gw, max(gh // 14, 8), max(gw // 14, 8))
    web2 = np.abs(crack2 - .5) < .018
    Hm[web2 & near] = np.maximum(Hm[web2 & near], .8)
    return Hm


def _mesh(gw, gh, pr):
    """Режим 5: ромбовидная/перфорированная сетка, стёртая и проржавевшая."""
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    per = min(gw, gh) * pr.uniform(.05, .09)
    if pr.random() < .5:
        u, v = (xx + yy) / per, (xx - yy) / per      # ромбы просечки
    else:
        u, v = xx / per, yy / per                    # квадратная перфорация
    du, dv = np.abs(u % 1 - .5), np.abs(v % 1 - .5)
    strand = (du > .36) | (dv > .36)
    Hm = np.where(strand, .85, .15).astype(np.float32)
    wear = _vnoise(pr, gh, gw, 5, 5) * .6 + _vnoise(pr, gh, gw, 14, 14) * .4
    Hm *= np.clip(wear * 1.6 - .15, 0, 1)
    rust = _vnoise(pr, gh, gw, 25, 25)
    Hm[rust > .8] *= .4
    return Hm


def _height_map(gw, gh, mode, phase_seed):
    pr = np.random.default_rng(phase_seed)
    if mode == 0:
        Hm = _steel(gw, gh, pr)
    elif mode == 1:
        Hm = _rust(gw, gh, pr)
    elif mode == 2:
        Hm = _chips(gw, gh, pr)
    elif mode == 3:
        Hm = _weld(gw, gh, pr)
    elif mode == 4:
        Hm = _mesh(gw, gh, pr)
    else:
        Hm = _steel(gw, gh, pr) * .6 + _rust(gw, gh, pr) * .55   # edge wear
    # калибровка диапазона: порог работает одинаково предсказуемо во всех режимах
    lo, hi = np.percentile(Hm, (2, 98))
    if hi - lo > 1e-6:
        Hm = np.clip((Hm - lo) / (hi - lo), 0, 1) * .9 + .05
    return Hm.astype(np.float32)


def _threshold_alpha(Hm, thr, softness=0.06):
    """Жёсткий порог: прозрачность или плотный штамп 180..255."""
    a = np.clip((Hm - thr) / softness, 0, 1)
    a = (a > 0.5).astype(np.float32) * (0.71 + 0.29 * np.clip((Hm - thr) * 4, 0, 1))
    return (a * 255).astype(np.uint8)


def draw_metal_overlay(w, h, rng, colors=None, progress=0.5, is_anim=False):
    """Трафаретный гранж-оверлей металла: RGBA, сквозная альфа, цвет из colors.

    Совместимость: colors может отсутствовать (3 аргумента), быть списком
    RGB-кортежей или одним плоским RGB; progress/is_anim опциональны.
    is_anim=True: stop-motion ~9 FPS — 3–4 фазы отпечатка, дыхание порога,
    микро-сдвиг текстуры на каждом шаге.
    """
    if colors is None:
        colors = [(210, 215, 225)]
    if isinstance(colors, (tuple, list)) and len(colors) > 0 and isinstance(colors[0], (int, float)):
        colors = [colors]
    r = _mrng(rng)
    w, h = int(w), int(h)
    p = min(max(float(progress), 0.0), 1.0)

    key = _rng_key(rng, w, h, colors)
    plan = _M_CACHE.get(key)
    if plan is None:
        plan = dict(
            mode=int(r.integers(0, 6)),
            col=tuple(int(v) for v in colors[int(r.integers(0, len(colors)))][:3]),
            seed=int(r.integers(0, 2**31)),
            thr=float(r.uniform(.40, .56)),
            side=int(r.integers(0, 4)),
            corner=bool(r.random() < .4),
            nphases=int(r.integers(3, 5)),
        )
        if len(_M_CACHE) > 12:
            _M_CACHE.clear()
        _M_CACHE[key] = plan
    mode = plan["mode"]

    step = int(p * 27) if is_anim else 0            # 27 шагов / ~3 c ≈ 9 FPS
    fkey = (key, step, bool(is_anim))
    hit = _M_FRAMES.get(fkey)
    if hit is not None:
        return hit.copy()
    phase = step % plan["nphases"]                  # 3–4 фазы отпечатка
    gseed = plan["seed"] + phase * 104729
    gw, gh = max(w // 2, 8), max(h // 2, 8)
    Hm = _height_map(gw, gh, mode, gseed)
    thr = plan["thr"] + (0.03 * math.sin(step * 0.9) if is_anim else 0)
    A = _threshold_alpha(Hm, thr)

    if mode == 5:                                   # боковой/угловой износ
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        s = plan["side"]
        t = xx / gw if s == 0 else (1 - xx / gw) if s == 1 else yy / gh if s == 2 else (1 - yy / gh)
        if plan["corner"]:                          # угловой: две оси
            t2 = yy / gh if s < 2 else xx / gw
            t = np.maximum(t, t2)
        rag = (_vnoise(np.random.default_rng(gseed + 7), gh, gw, 4, 14) if s < 2
               else _vnoise(np.random.default_rng(gseed + 7), gh, gw, 14, 4))
        fall = np.clip((1 - t) * 1.6 - .15 + rag * .35, 0, 1)
        A = (A * fall).astype(np.uint8)

    if is_anim and step:                            # микро-сдвиг per-step
        dx, dy = (step * 3) % 7 - 3, (step * 5) % 5 - 2
        A = np.roll(A, (dy, dx), (0, 1))

    alpha = np.asarray(Image.fromarray(A, "L").resize((w, h), Image.BILINEAR)).astype(np.float32)
    # жёсткий трафарет: 0 или плотные 180..255, узкая рваная кайма
    alpha = np.where(alpha < 70, alpha * 0.35, np.clip(180 + (alpha - 70) / 185 * 75, 0, 255))
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = plan["col"]
    out[..., 3] = alpha.astype(np.uint8)
    result = Image.fromarray(out, "RGBA")
    if len(_M_FRAMES) > 64:
        _M_FRAMES.clear()
    _M_FRAMES[fkey] = result
    return result.copy()
