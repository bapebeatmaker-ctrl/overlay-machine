"""wood_fx.py — слот «10. КОРА ДЕРЕВА»: гранж-оверлей фактуры коры.

Высококонтрастный трафаретный threshold-штамп коры на сквозной альфе,
окрашенный в выбранный цвет. Карта высот NumPy (анизотропный шум +
продольные трещины + поперечные разрывы) -> жёсткий порог -> альфа.
6 режимов, stop-motion ~9 FPS, расчёт на половинной сетке с апскейлом.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image

__all__ = ["draw_wood_overlay"]

_W_CACHE = {}
_W_FRAMES = {}


def _wrng(rng):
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


def _height_map(gw, gh, mode, phase_seed):
    """Карта рельефа коры на половинной сетке; волокнистые слои — на 1/4."""
    pr = np.random.default_rng(phase_seed)
    if mode == 4:                                   # годовые кольца спила
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        cx, cy = gw * pr.uniform(.3, .7), gh * pr.uniform(.3, .7)
        rad = np.hypot(xx - cx, yy - cy)
        warp = _vnoise(pr, gh, gw, 6, 6) * gw * .06
        ring = np.abs(np.sin((rad + warp) * 2 * math.pi / (gw * pr.uniform(.05, .09))))
        radial = _vnoise(pr, gh, gw, 3, 48)         # радиальные трещины
        return (ring * .65 + radial * .35).astype(np.float32)
    hh, hw = max(gh // 2, 8), max(gw // 2, 8)

    def up(a):
        return np.asarray(Image.fromarray((a * 255).astype(np.uint8), "L")
                          .resize((gw, gh), Image.BILINEAR), np.float32) / 255.0

    if mode == 2:                                   # чешуйчатые пластины
        plates = _vnoise(pr, gh, gw, max(gh // 28, 6), max(gw // 28, 6))
        web = np.abs(plates - .5) < .045            # паутина трещин между плит
        fibers = up(_vnoise(pr, hh, hw, max(hh // 6, 4), max(hw // 60, 3)))
        coarse = _vnoise(pr, gh, gw, 5, 5)
        cracks = up(_vnoise(pr, hh, hw, max(hh // 3, 6), max(hw // 25, 4)))
        Hm = fibers * .35 + coarse * .45 + cracks * .2
        Hm[web] *= .25
        return Hm.astype(np.float32)
    if mode == 3:                                   # береста: горизонтальные чечевички
        fibers = up(_vnoise(pr, hh, hw, max(hh // 60, 3), max(hw // 5, 4)))
        cracks = up(_vnoise(pr, hh, hw, max(hh // 20, 4), max(hw // 3, 3)))
    else:                                           # продольная кора (0, 1, 5)
        fibers = up(_vnoise(pr, hh, hw, max(hh // 6, 4), max(hw // 60, 3)))
        cracks = up(_vnoise(pr, hh, hw, max(hh // 3, 6), max(hw // 25, 4)))
    coarse = _vnoise(pr, gh, gw, 5, 5)
    cross = _vnoise(pr, gh, gw, max(gh // 14, 8), max(gw // 3, 3))
    return (fibers * .5 + cracks * .3 + coarse * .12 + cross * .08).astype(np.float32)


def _threshold_alpha(Hm, thr, softness=0.06):
    """Жёсткий порог: прозрачность или плотная фактура 180..255."""
    a = np.clip((Hm - thr) / softness, 0, 1)
    a = (a > 0.5).astype(np.float32) * (0.71 + 0.29 * np.clip((Hm - thr) * 4, 0, 1))
    return (a * 255).astype(np.uint8)


def draw_wood_overlay(w, h, rng, colors=None, progress=0.5, is_anim=False):
    """Трафаретный гранж-оверлей коры: RGBA, сквозная альфа, цвет из colors.

    Совместимость с generator.py: colors может отсутствовать (3 аргумента),
    быть списком RGB-кортежей или одним плоским RGB; progress/is_anim опциональны.
    is_anim=True: stop-motion ~9 FPS — дыхание порога трещин, 3–4 фазы
    отпечатка, лёгкий per-step сдвиг текстуры.
    """
    if colors is None:
        colors = [(235, 225, 205)]
    if isinstance(colors, (tuple, list)) and len(colors) > 0 and isinstance(colors[0], (int, float)):
        colors = [colors]
    r = _wrng(rng)
    w, h = int(w), int(h)
    p = min(max(float(progress), 0.0), 1.0)

    key = _rng_key(rng, w, h, colors)
    plan = _W_CACHE.get(key)
    if plan is None:
        plan = dict(
            mode=int(r.integers(0, 6)),
            col=tuple(int(v) for v in colors[int(r.integers(0, len(colors)))][:3]),
            seed=int(r.integers(0, 2**31)),
            thr=float(r.uniform(.42, .58)),
            fade_center=bool(r.random() < .4),
            side=int(r.integers(0, 4)),
            nphases=int(r.integers(3, 5)),
            ang=float(r.uniform(-30, 30)),
        )
        if len(_W_CACHE) > 12:
            _W_CACHE.clear()
        _W_CACHE[key] = plan
    mode = plan["mode"]

    step = int(p * 27) if is_anim else 0            # 27 шагов / ~3 c ≈ 9 FPS
    fkey = (key, step, bool(is_anim))
    hit = _W_FRAMES.get(fkey)
    if hit is not None:
        return hit.copy()
    phase = step % plan["nphases"]                  # 3–4 фазы отпечатка
    gseed = plan["seed"] + phase * 104729
    gw, gh = max(w // 2, 8), max(h // 2, 8)
    Hm = _height_map(gw, gh, mode, gseed)
    if mode == 1:                                   # диагональный срез -30..+30
        Hm = np.asarray(Image.fromarray((Hm * 255).astype(np.uint8), "L")
                        .rotate(plan["ang"], resample=Image.BILINEAR, fillcolor=128),
                        np.float32) / 255.0
    thr = plan["thr"] + (0.03 * math.sin(step * .9) if is_anim else 0)
    A = _threshold_alpha(Hm, thr)

    if (mode == 0 and plan["fade_center"]) or mode == 5:
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        if mode == 0:                               # затухание к центру
            d = np.hypot((xx - gw / 2) / (gw / 2), (yy - gh / 2) / (gh / 2))
            A = (A * np.clip(d * .9 + .15, 0, 1)).astype(np.uint8)
        else:                                       # боковой штамп, рваное затухание
            s = plan["side"]
            t = xx / gw if s == 0 else (1 - xx / gw) if s == 1 else yy / gh if s == 2 else (1 - yy / gh)
            rag = (_vnoise(np.random.default_rng(gseed + 7), gh, gw, 4, 14) if s < 2
                   else _vnoise(np.random.default_rng(gseed + 7), gh, gw, 14, 4))
            fall = np.clip((1 - t) * 1.6 - .15 + rag * .35, 0, 1)
            A = (A * fall).astype(np.uint8)

    if is_anim and step:                            # лёгкий сдвиг per-step
        dx, dy = (step * 3) % 7 - 3, (step * 5) % 5 - 2
        A = np.roll(A, (dy, dx), (0, 1))

    alpha = np.asarray(Image.fromarray(A, "L").resize((w, h), Image.BILINEAR)).astype(np.float32)
    # жёсткий трафарет: 0 или плотные 180..255, узкая рваная кайма
    alpha = np.where(alpha < 70, alpha * 0.35, np.clip(180 + (alpha - 70) / 185 * 75, 0, 255))
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = plan["col"]
    out[..., 3] = alpha.astype(np.uint8)
    result = Image.fromarray(out, "RGBA")
    if len(_W_FRAMES) > 64:
        _W_FRAMES.clear()
    _W_FRAMES[fkey] = result
    return result.copy()
