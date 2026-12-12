"""Реалистичные фактуры бумаги для слота 3. Без полигональных фасеток и картона."""
import hashlib
import math
import numpy as np
from PIL import Image, ImageFilter

_CACHE = {}


def _make_rng(rng):
    if isinstance(rng, np.random.Generator):
        state = repr(rng.bit_generator.state)
    elif hasattr(rng, "getstate"):
        state = repr(rng.getstate())
    else:
        state = repr(rng)
    digest = hashlib.blake2b(state.encode("utf-8"), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "big")), state


def _noise(r, w, h, cells_x, cells_y, blur=0):
    """Мягкий многомасштабный шум без ячеек и геометрических границ."""
    small = r.normal(127, 34, (max(2, cells_y), max(2, cells_x)))
    small = np.clip(small, 0, 255).astype(np.uint8)
    im = Image.fromarray(small, "L").resize((w, h), Image.Resampling.BICUBIC)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return (np.asarray(im, dtype=np.float32) - 127.5) / 34.0


def _fibres(r, w, h, strength=1.0):
    """Тонкие вытянутые волокна, ориентированные преимущественно в одном направлении."""
    raw = r.normal(127, 24, (max(2, h // 3), max(2, w // 90)))
    raw = np.clip(raw, 0, 255).astype(np.uint8)
    im = Image.fromarray(raw, "L").resize((w, h), Image.Resampling.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(radius=0.45))
    return ((np.asarray(im, dtype=np.float32) - 127.5) / 24.0) * strength


def _crease_map(r, w, h, count, strength=1.0, mostly_straight=False):
    """Мягкие настоящие заломы: плавные линии с широкой светлой и теневой стороной."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    field = np.zeros((h, w), dtype=np.float32)
    scale = min(w, h)
    for _ in range(count):
        horizontal = bool(r.random() < 0.5)
        if horizontal:
            start = np.array([r.uniform(-0.1*w, 0.1*w), r.uniform(0.08*h, 0.92*h)])
            end = np.array([r.uniform(0.9*w, 1.1*w), start[1] + r.uniform(-0.22, 0.22)*h])
        else:
            start = np.array([r.uniform(0.08*w, 0.92*w), r.uniform(-0.1*h, 0.1*h)])
            end = np.array([start[0] + r.uniform(-0.22, 0.22)*w, r.uniform(0.9*h, 1.1*h)])
        bend = 0.0 if mostly_straight else r.uniform(-0.10, 0.10) * scale
        t = np.linspace(0.0, 1.0, 7, dtype=np.float32)
        pts = start[None, :] + (end-start)[None, :] * t[:, None]
        pts[:, 0] += np.sin(t * math.pi) * bend
        pts[:, 1] += np.sin(t * math.pi) * bend * (1 if horizontal else -1)
        width = r.uniform(0.0025, 0.009) * scale
        sign = -1.0 if r.random() < 0.5 else 1.0
        for a, b in zip(pts[:-1], pts[1:]):
            vx, vy = b[0]-a[0], b[1]-a[1]
            denom = vx*vx + vy*vy + 1e-6
            t0 = np.clip(((xx-a[0])*vx + (yy-a[1])*vy)/denom, 0.0, 1.0)
            dx = xx-(a[0]+t0*vx)
            dy = yy-(a[1]+t0*vy)
            dist = np.sqrt(dx*dx + dy*dy)
            ridge = np.exp(-(dist*dist)/(2*width*width))
            shoulder = np.exp(-((dist-width*2.2)**2)/(2*(width*1.35)**2))
            field += sign * (ridge - shoulder*0.52) * strength * 0.12
    return field


def _surface(r, w, h, variant):
    """Высота поверхности для пяти видов бумаги. Никаких Voronoi/полигонов."""
    broad = _noise(r, w, h, max(3, w//150), max(3, h//150), blur=1.2)
    medium = _noise(r, w, h, max(5, w//65), max(5, h//65), blur=0.55)
    fine = _noise(r, w, h, max(12, w//22), max(12, h//22), blur=0.2)
    if variant == 0:  # плотный ватман: почти ровный, мелкозернистый
        height = broad*0.018 + medium*0.025 + fine*0.012
        height += _crease_map(r, w, h, 2, 0.35, True)
        fibre_strength, grain = 0.85, 2.2
    elif variant == 1:  # скомканный крафт: округлые складки и заломы
        height = broad*0.12 + medium*0.075 + fine*0.018
        height += _crease_map(r, w, h, int(r.integers(13, 20)), 1.0)
        fibre_strength, grain = 1.3, 4.0
    elif variant == 2:  # тонкая тишью: нежные частые морщинки
        height = broad*0.045 + medium*0.055 + fine*0.025
        height += _crease_map(r, w, h, int(r.integers(10, 16)), 0.55)
        fibre_strength, grain = 0.65, 1.7
    elif variant == 3:  # лист со складками: заметные прямые линии сгиба
        height = broad*0.035 + medium*0.035 + fine*0.015
        height += _crease_map(r, w, h, int(r.integers(4, 7)), 1.25, True)
        height += _crease_map(r, w, h, 5, 0.35)
        fibre_strength, grain = 0.9, 2.5
    else:  # старый пергамент: мягкая неоднородность и волокна
        height = broad*0.10 + medium*0.045 + fine*0.025
        height += _crease_map(r, w, h, int(r.integers(5, 9)), 0.55)
        fibre_strength, grain = 1.5, 5.0
    return height.astype(np.float32), fibre_strength, grain, broad


def _render(height, color, r, fibre_strength, grain, broad):
    h, w = height.shape
    base = np.asarray(color[:3], dtype=np.float32)
    if base.max()-base.min() < 28 and float(base.mean()) > 195:
        base = np.array([244, 243, 239], dtype=np.float32)

    gy, gx = np.gradient(height)
    magnitude = np.percentile(np.sqrt(gx[::4, ::4]**2 + gy[::4, ::4]**2), 97) + 1e-7
    nx, ny = -gx/(magnitude*1.8), -gy/(magnitude*1.8)
    light_angle = r.uniform(0, 2*math.pi)
    lx, ly = math.cos(light_angle), math.sin(light_angle)
    lambert = np.clip((nx*lx + ny*ly + 1.15)/np.sqrt(nx*nx+ny*ny+1.15**2), 0, 1)
    illumination = 0.78 + 0.22*lambert
    rgb = base[None, None, :] * illumination[..., None]

    # Едва заметная волокнистая структура и натуральная бумажная зернистость.
    fibre = _fibres(r, w, h, fibre_strength)
    speckle = r.normal(0, grain, (h, w)).astype(np.float32)
    tonal = fibre*0.8 + speckle + broad*0.65
    rgb += tonal[..., None] * np.array([1.0, 0.98, 0.92], dtype=np.float32)

    # Слабая неоднородность тона, без пятен с резкими границами.
    warm = r.uniform(-1.5, 1.5)
    rgb[..., 0] += warm
    rgb[..., 2] -= warm*0.55
    return np.clip(rgb, 0, 255).astype(np.uint8)


def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Возвращает полноразмерный RGBA-лист бумаги одной из пяти реалистичных фактур."""
    r0, state = _make_rng(rng)
    w, h = max(8, int(w)), max(8, int(h))
    step = int(min(max(float(progress), 0.0), 1.0) * 24)
    key = (state, w, h, tuple(int(v) for v in color_rgb[:3]), step)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached.copy()

    variant = int(r0.integers(0, 5))
    seed = int(r0.integers(0, 2**31-1)) + step*7919
    r = np.random.default_rng(seed)
    # Работаем в половинном разрешении, затем аккуратно увеличиваем без фасеток.
    sw, sh = max(8, w//2), max(8, h//2)
    height, fibre_strength, grain, broad = _surface(r, sw, sh, variant)
    rgb = _render(height, color_rgb, r, fibre_strength, grain, broad)
    alpha = np.full((sh, sw), 255, dtype=np.uint8)
    rgba = Image.fromarray(np.dstack((rgb, alpha)), "RGBA")
    result = rgba.resize((w, h), Image.Resampling.LANCZOS)
    if len(_CACHE) > 40:
        _CACHE.clear()
    _CACHE[key] = result
    return result.copy()
