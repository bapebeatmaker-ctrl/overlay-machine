"""Быстрая реалистичная фактура мятой бумаги для слота 3."""
import hashlib
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

_CACHE = {}


def _rng_from(rng):
    if isinstance(rng, np.random.Generator):
        state = repr(rng.bit_generator.state)
    elif hasattr(rng, "getstate"):
        state = repr(rng.getstate())
    else:
        state = repr(rng)
    digest = hashlib.blake2b(state.encode("utf-8"), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "big")), state


def _cloud_noise(r, size, cells, blur=0):
    """Плавная неоднородность тона; маленькое поле быстро растягивается."""
    w, h = size
    cw, ch = max(2, int(cells[0])), max(2, int(cells[1]))
    a = r.normal(127, 28, (ch, cw)).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a, "L").resize((w, h), Image.Resampling.BICUBIC)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return (np.asarray(im, dtype=np.float32) - 127.0) / 28.0


def _crease_layer(r, size, style):
    """Реальные мягкие складки: парные светлая и теневая стороны."""
    w, h = size
    shadow = Image.new("L", (w, h), 0)
    light = Image.new("L", (w, h), 0)
    ds, dl = ImageDraw.Draw(shadow), ImageDraw.Draw(light)
    scale = min(w, h)
    if style == 0:
        count, width_range = 5, (1, 2)
    elif style == 1:
        count, width_range = 25, (2, 4)
    elif style == 2:
        count, width_range = 17, (1, 3)
    elif style == 3:
        count, width_range = 9, (2, 3)
    else:
        count, width_range = 12, (1, 3)

    for _ in range(count):
        x0 = int(r.uniform(-0.08*w, 0.18*w))
        y0 = int(r.uniform(0.05*h, 0.95*h))
        x1 = int(r.uniform(0.82*w, 1.08*w))
        y1 = int(np.clip(y0 + r.uniform(-0.35, 0.35)*h, -0.08*h, 1.08*h))
        bend = r.uniform(-0.13, 0.13) * scale
        pts = []
        for j in range(9):
            t = j / 8.0
            x = x0 + (x1-x0)*t
            y = y0 + (y1-y0)*t + math.sin(math.pi*t)*bend
            pts.append((int(x), int(y)))
        width = int(r.integers(width_range[0], width_range[1] + 1))
        # Тень и узкий блик рядом дают объём, а не нарисованную чёрную линию.
        ds.line(pts, fill=int(r.integers(28, 62)), width=width*3, joint="curve")
        offset = int(r.choice([-1, 1])) * max(1, width)
        highlight_pts = [(x, y + offset) for x, y in pts]
        dl.line(highlight_pts, fill=int(r.integers(22, 48)), width=width, joint="curve")

    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1.0, scale / 520)))
    light = light.filter(ImageFilter.GaussianBlur(max(0.7, scale / 900)))
    return (np.asarray(shadow, dtype=np.float32) / 255.0,
            np.asarray(light, dtype=np.float32) / 255.0)


def _render_paper(r, w, h, color, style):
    # Ограничиваем рабочий размер: даже 1080x1920 не требует тяжёлых
    # покадровых циклов по каждому пикселю.
    max_side = 720
    factor = min(1.0, max_side / float(max(w, h)))
    sw, sh = max(96, int(w * factor)), max(96, int(h * factor))
    size = (sw, sh)

    broad = _cloud_noise(r, size, (max(4, sw//90), max(4, sh//90)), 2.0)
    medium = _cloud_noise(r, size, (max(8, sw//28), max(8, sh//28)), 0.8)
    fine = _cloud_noise(r, size, (max(20, sw//5), max(20, sh//5)), 0.15)

    if style == 0:       # плотный лист, слегка помятый
        relief = broad*0.035 + medium*0.025 + fine*0.006
        crease_strength, grain = 0.45, 1.25
    elif style == 1:     # скомканный крафт
        relief = broad*0.15 + medium*0.075 + fine*0.018
        crease_strength, grain = 1.15, 2.3
    elif style == 2:     # тонкая мятая бумага
        relief = broad*0.065 + medium*0.055 + fine*0.014
        crease_strength, grain = 0.8, 1.6
    elif style == 3:     # лист со сгибами
        relief = broad*0.045 + medium*0.035 + fine*0.009
        crease_strength, grain = 0.95, 1.5
    else:                # старая волокнистая бумага
        relief = broad*0.12 + medium*0.06 + fine*0.022
        crease_strength, grain = 0.7, 2.0

    shadow, highlight = _crease_layer(r, size, style)
    # Направленный свет по рельефу: крупные мягкие перепады + складки.
    gy, gx = np.gradient(relief)
    norm = np.percentile(np.sqrt(gx[::3, ::3]**2 + gy[::3, ::3]**2), 96) + 1e-5
    angle = r.uniform(0, math.tau)
    shade = (-(gx*math.cos(angle) + gy*math.sin(angle)) / (norm*2.2))
    shade = np.clip(shade, -0.22, 0.22)
    shade -= shadow * (0.18 * crease_strength)
    shade += highlight * (0.12 * crease_strength)

    base = np.asarray(color[:3], dtype=np.float32)
    if float(base.mean()) > 205 and float(base.max()-base.min()) < 35:
        base = np.array([241.0, 238.0, 229.0], dtype=np.float32)
    rgb = base[None, None, :] * (1.0 + shade[..., None])
    grain_field = r.normal(0.0, grain, (sh, sw)).astype(np.float32)
    rgb += (broad*1.1 + medium*0.55 + fine*0.28 + grain_field)[..., None]
    # Очень лёгкий тёплый бумажный подтон без жёлтой заливки.
    warmth = r.uniform(0.0, 1.8)
    rgb[..., 0] += warmth
    rgb[..., 2] -= warmth * 0.65

    # Микроволокна рисуются редкими короткими штрихами, а не растянутыми полосами.
    fibre = Image.new("L", size, 0)
    fd = ImageDraw.Draw(fibre)
    amount = max(180, int(sw * sh / 180))
    for _ in range(amount):
        x = int(r.integers(0, sw))
        y = int(r.integers(0, sh))
        length = int(r.integers(2, 9))
        dx = int(r.integers(-2, 3))
        dy = int(r.integers(-length, length + 1))
        fd.line((x, y, x+dx, y+dy), fill=int(r.integers(12, 35)), width=1)
    fibre_arr = np.asarray(fibre, dtype=np.float32) / 255.0
    rgb -= fibre_arr[..., None] * np.array([5.0, 4.8, 4.2], dtype=np.float32)

    rgba = np.empty((sh, sw, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = 255
    im = Image.fromarray(rgba, "RGBA")
    if (sw, sh) != (w, h):
        im = im.resize((w, h), Image.Resampling.LANCZOS)
    return im


def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Полноразмерный бумажный фон с быстрым кэшируемым рендером."""
    r0, state = _rng_from(rng)
    w, h = max(8, int(w)), max(8, int(h))
    color = tuple(int(v) for v in color_rgb[:3])
    # Для статичного фона progress не меняет фактуру; в анимации меняет её
    # небольшими дискретными шагами, чтобы сохранить stop-motion характер.
    step = int(min(max(float(progress), 0.0), 1.0) * 12)
    key = (state, w, h, color, step)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached.copy()

    style = int(r0.integers(0, 5))
    seed = int(r0.integers(0, 2**31 - 1)) + step * 7919
    result = _render_paper(np.random.default_rng(seed), w, h, color, style)
    if len(_CACHE) >= 24:
        _CACHE.clear()
    _CACHE[key] = result
    return result.copy()
