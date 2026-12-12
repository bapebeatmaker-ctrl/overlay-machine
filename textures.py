"""textures.py — текстуры и оверлеи для генератора клипов.

Слот 2: draw_corrugated_cardboard — картонные полосы поверх видео
        (классическая гофра + печатный картон как на эталонных скринах).
Слот 3: draw_crumpled_paper — полнокадровый фон: мятая бумага (5 фактур)
        ИЛИ картонный фон (5 вариантов), выбор через rng ~50/50.
Служебные: fast_erode, draw_film_frames, draw_dust_and_scratches.

Стек: Python 3.10+, Pillow, NumPy. Все функции возвращают RGBA.
"""
from __future__ import annotations

import math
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


def draw_corrugated_cardboard(w, h, rng, base_rgb, progress=0
