"""timer_fx.py — слот «ТАЙМЕРЫ И СЕКУНДОМЕРЫ».

Циферблатные и цифровые (7-segment LCD, ровные без наклона) приборы,
отсчитывающие РЕАЛЬНОЕ время клипа: секундомер 0 -> duration,
таймер duration -> 0. Максимум 15 секунд. 1–4 прибора за генерацию,
со своим фоном (плашка/циферблат) и без (голые стрелки/цифры).
Цвета из colors. RGBA на прозрачном фоне.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw

__all__ = ["draw_timers"]

_T_CACHE = {}
_MAX_SECONDS = 15.0

_SEG_MAP = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgecd", "7": "abc", "8": "abcdefg", "9": "abcdfg",
}


def _trng(rng):
    if isinstance(rng, np.random.Generator):
        return rng
    if hasattr(rng, "getstate"):
        return np.random.default_rng(abs(hash(str(rng.getstate()))) % (2**64))
    if hasattr(rng, "getrandbits"):
        return np.random.default_rng(rng.getrandbits(64))
    return np.random.default_rng(abs(hash(rng)) % (2**64))


def _tkey(rng, w, h, colors):
    if isinstance(rng, np.random.Generator):
        sig = str(rng.bit_generator.state)
    elif hasattr(rng, "getstate"):
        sig = str(rng.getstate())
    else:
        sig = str(hash(rng))
    return (sig, w, h, tuple(tuple(int(v) for v in c[:3]) for c in colors))


def _seg_poly(kind, x, y, w, h, t):
    """Гексагональный сегмент со скошенными концами (классический LCD)."""
    k = t * .5
    if kind == "h":
        return [(x+k, y), (x+w-k, y), (x+w, y+t/2), (x+w-k, y+t), (x+k, y+t), (x, y+t/2)]
    return [(x+w/2, y), (x+w, y+k), (x+w, y+h-k), (x+w/2, y+h), (x, y+h-k), (x, y+k)]


def _digit_polys(ch, cx, cy, dw, dh, t):
    segs = _SEG_MAP[ch]
    polys = []
    gap = t * .35
    if "a" in segs:
        polys.append(_seg_poly("h", cx+gap, cy, dw-2*gap, t, t))
    if "g" in segs:
        polys.append(_seg_poly("h", cx+gap, cy+dh/2-t/2, dw-2*gap, t, t))
    if "d" in segs:
        polys.append(_seg_poly("h", cx+gap, cy+dh-t, dw-2*gap, t, t))
    if "f" in segs:
        polys.append(_seg_poly("v", cx, cy+gap, t, dh/2-1.5*gap, t))
    if "b" in segs:
        polys.append(_seg_poly("v", cx+dw-t, cy+gap, t, dh/2-1.5*gap, t))
    if "e" in segs:
        polys.append(_seg_poly("v", cx, cy+dh/2+gap*.5, t, dh/2-1.5*gap, t))
    if "c" in segs:
        polys.append(_seg_poly("v", cx+dw-t, cy+dh/2+gap*.5, t, dh/2-1.5*gap, t))
    return polys


def _draw_digital(d, text, cx, cy, dh, col, alpha=255, bg=None):
    """7-seg строка MM:SS.cc по центру (cx,cy). Ровные цифры, без наклона."""
    dw = dh * .55
    t = dh * .14
    gap = dw * .28
    colon_w = dw * .5
    widths = [(colon_w if ch in ":." else dw) for ch in text]
    total = sum(widths) + gap * (len(text) - 1)
    x = cx - total / 2
    y = cy - dh / 2
    if bg is not None:
        p = dh * .25
        d.rounded_rectangle([x-p, y-p, x+total+p, y+dh+p],
                            radius=dh*.18, fill=(*bg, alpha))
    for ch, wdt in zip(text, widths):
        if ch == ":":
            r = t * .45
            d.ellipse([x+wdt/2-r, y+dh*.3-r, x+wdt/2+r, y+dh*.3+r], fill=(*col, alpha))
            d.ellipse([x+wdt/2-r, y+dh*.7-r, x+wdt/2+r, y+dh*.7+r], fill=(*col, alpha))
        elif ch == ".":
            r = t * .5
            d.ellipse([x+wdt/2-r, y+dh-r, x+wdt/2+r, y+dh+r], fill=(*col, alpha))
        else:
            for p in _digit_polys(ch, x, y, wdt, dh, t):
                d.polygon(p, fill=(*col, alpha))
    return total


def _draw_dial(size, col_face, col_marks, col_hand, angle, with_face, ticks60):
    """Циферблат: деления + одна стрелка. Со своим круглым фоном или без."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    R = size * .46
    if with_face:
        d.ellipse([c-R, c-R, c+R, c+R], fill=(*col_face, 255),
                  outline=(*col_marks, 255), width=max(int(size*.012), 2))
    n = 60 if ticks60 else 12
    for i in range(n):
        a = i / n * 2 * math.pi - math.pi / 2
        major = (i % 5 == 0) if ticks60 else True
        r0 = R * (.82 if major else .88)
        r1 = R * .94
        wd = max(int(size * (.012 if major else .006)), 1)
        d.line([(c+math.cos(a)*r0, c+math.sin(a)*r0),
                (c+math.cos(a)*r1, c+math.sin(a)*r1)],
               fill=(*col_marks, 255), width=wd)
    a = angle - math.pi / 2
    hx, hy = c + math.cos(a)*R*.78, c + math.sin(a)*R*.78
    d.line([(c, c), (hx, hy)], fill=(*col_hand, 255), width=max(int(size*.02), 2))
    hub = size * .03
    d.ellipse([c-hub, c-hub, c+hub, c+hub], fill=(*col_hand, 255))
    return im


def _fmt(t):
    t = min(max(t, 0.0), _MAX_SECONDS)
    m = int(t // 60)
    s = int(t % 60)
    cs = int(round((t % 1) * 100))
    if cs == 100:
        cs = 0; s += 1
    return f"{m:02d}:{s:02d}.{cs:02d}"


def draw_timers(w, h, rng, colors=None, progress=0.5, is_anim=False):
    """1–4 прибора (таймер/секундомер, циферблат/цифры, фон/без).

    Реальное время: elapsed = progress * duration прибора (duration 5–15 c).
    Секундомер считает вверх 0 -> duration, таймер вниз duration -> 0.
    Стрелка циферблата: полный оборот = duration (секундомер) или остаток (таймер).
    """
    if colors is None:
        colors = [(235, 45, 55), (245, 245, 248), (25, 28, 35)]
    if isinstance(colors, (tuple, list)) and len(colors) > 0 and isinstance(colors[0], (int, float)):
        colors = [colors]
    r = _trng(rng)
    w, h = int(w), int(h)
    p = min(max(float(progress), 0.0), 1.0)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if not colors:
        return img

    key = _tkey(rng, w, h, colors)
    plan = _T_CACHE.get(key)
    if plan is None:
        n = int(r.integers(1, 5))                   # 1..4 прибора
        items = []
        # раскладка по сетке без наложений
        cells = [(0.5, 0.5)] if n == 1 else (
            [(0.5, 0.28), (0.5, 0.72)] if n == 2 else (
            [(0.3, 0.3), (0.7, 0.3), (0.5, 0.72)] if n == 3 else
            [(0.3, 0.28), (0.7, 0.28), (0.3, 0.72), (0.7, 0.72)]))
        for i in range(n):
            kind = int(r.integers(0, 2))            # 0 циферблат, 1 цифровой
            mode = int(r.integers(0, 2))            # 0 секундомер, 1 таймер
            with_bg = bool(r.random() < 0.55)
            duration = float(r.uniform(5, _MAX_SECONDS))
            ci = int(r.integers(0, len(colors)))
            col = tuple(int(v) for v in colors[ci][:3])
            # цвет фона: контрастный из палитры или тёмная плашка
            lum = col[0]*.299 + col[1]*.587 + col[2]*.114
            face = (250, 250, 252) if lum < 140 else (25, 28, 35)
            if len(colors) > 1 and r.random() < .5:
                face = tuple(int(v) for v in colors[int(r.integers(0, len(colors)))][:3])
            scale = float(r.uniform(0.8, 1.2))
            ticks60 = bool(r.random() < 0.6)
            jx, jy = float(r.uniform(-.04, .04)), float(r.uniform(-.04, .04))
            items.append(dict(kind=kind, mode=mode, bg=with_bg, dur=duration,
                              col=col, face=face, scale=scale, ticks=ticks60,
                              cell=cells[i], jx=jx, jy=jy))
        plan = dict(items=items)
        if len(_T_CACHE) > 12:
            _T_CACHE.clear()
        _T_CACHE[key] = plan

    for it in plan["items"]:
        elapsed = p * it["dur"]                     # РЕАЛЬНОЕ время клипа
        shown = elapsed if it["mode"] == 0 else max(it["dur"] - elapsed, 0.0)
        frac = elapsed / it["dur"]
        angle = (frac if it["mode"] == 0 else 1.0 - frac) * 2 * math.pi
        cx = (it["cell"][0] + it["jx"]) * w
        cy = (it["cell"][1] + it["jy"]) * h
        base = min(w, h) / (1.6 if len(plan["items"]) > 1 else 1.0)
        if it["kind"] == 0:                         # циферблат
            size = max(int(base * 0.55 * it["scale"]), 40)
            dial = _draw_dial(size, it["face"], it["col"], it["col"],
                              angle, it["bg"], it["ticks"])
            img.alpha_composite(dial, (int(cx - size/2), int(cy - size/2)))
        else:                                       # цифровой 7-seg
            dh = max(base * 0.16 * it["scale"], 14)
            d = ImageDraw.Draw(img)
            _draw_digital(d, _fmt(shown), cx, cy, dh, it["col"], 255,
                          bg=it["face"] if it["bg"] else None)
    return img
