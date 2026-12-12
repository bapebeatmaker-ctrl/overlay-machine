import math
import numpy as np
from PIL import Image, ImageFilter

_CP_CACHE = {}

def _noise_layer(r, gh, gw, cy, cx):
    cell = r.random((max(int(cy), 2), max(int(cx), 2))).astype(np.float32)
    im = Image.fromarray((cell * 255).astype(np.uint8), "L").resize((gw, gh), Image.Resampling.BICUBIC)
    return np.asarray(im, np.float32) / 255.0

def _paper_height(gw, gh, r, style):
    """Физическая карта высот скомканного и разглаженного листа (без лоу-поли и плитки)."""
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    nx, ny = xx / max(1.0, gw), yy / max(1.0, gh)

    # 1. Плавное искривление самого листа (Domain Warp — бумага не плоская как доска)
    warp_x = (_noise_layer(r, gh, gw, 4, 4) - 0.5) * 0.28 + (_noise_layer(r, gh, gw, 9, 9) - 0.5) * 0.10
    warp_y = (_noise_layer(r, gh, gw, 4, 4) - 0.5) * 0.28 + (_noise_layer(r, gh, gw, 9, 9) - 0.5) * 0.10
    wx, wy = nx + warp_x, ny + warp_y

    # 2. Многослойные заломы разного масштаба (Ridged Noise — от сжатия листа в комок)
    Hm = np.zeros((gh, gw), np.float32)
    octaves = [
        (5, 5, 0.42, 1.3),    # крупные волны смятия
        (11, 11, 0.30, 1.5),  # средние складки от ладони
        (22, 22, 0.18, 1.7),  # мелкие заломы
        (42, 42, 0.10, 1.8),  # микро-помятость
    ]
    if style == 1:  # Плотный крафт / картонная бумага (более крупные и глубокие заломы)
        octaves = [(4, 4, 0.48, 1.4), (9, 9, 0.32, 1.5), (18, 18, 0.20, 1.6)]
    elif style == 2:  # Тонкая папиросная / газетная бумага (много частых мелких складок)
        octaves = [(7, 7, 0.30, 1.3), (16, 16, 0.32, 1.6), (32, 32, 0.24, 1.8), (56, 56, 0.14, 1.9)]

    for cy, cx, weight, sharpness in octaves:
        n1 = _noise_layer(r, gh, gw, cy, cx)
        n2 = _noise_layer(r, gh, gw, cy + 1, cx + 1)
        # Смешиваем с учётом искривления листа и строим острый хребет складки (1 - |2n - 1|)
        val = np.clip(n1 * 0.65 + n2 * 0.35 + (wx * 0.15 - wy * 0.15) % 0.25, 0.0, 1.0)
        ridge = 1.0 - np.abs(val * 2.0 - 1.0)
        Hm += (ridge ** sharpness) * weight

    # 3. Несколько естественных длинных сгибов через лист (с мягким затуханием, без геометрии плитки)
    n_folds = int(r.integers(3, 7))
    for _ in range(n_folds):
        ang = float(r.uniform(0, math.tau))
        ca, sa = math.cos(ang), math.sin(ang)
        offset = float(r.uniform(-0.35, 0.35))
        # Изогнутая линия сгиба
        d = (wx - 0.5) * ca + (wy - 0.5) * sa + offset + (_noise_layer(r, gh, gw, 5, 5) - 0.5) * 0.14
        wd = float(r.uniform(0.012, 0.028))
        fold = np.exp(- (d / wd) ** 2)
        sign = 1.0 if r.random() > 0.45 else -0.85
        Hm += fold * 0.22 * sign

    # Лёгкое сглаживание, чтобы убрать любые цифровые ступеньки
    im_h = Image.fromarray(np.clip((Hm - Hm.min()) / max(1e-5, Hm.max() - Hm.min()) * 255, 0, 255).astype(np.uint8), "L")
    im_h = im_h.filter(ImageFilter.GaussianBlur(1.1))
    return np.asarray(im_h, np.float32) / 255.0

def _shade_paper(Hm, color_rgb, light_ang, r, gh, gw):
    base = np.asarray(color_rgb[:3], np.float32)
    lum = float(base @ [0.299, 0.587, 0.114])
    sat = float(base.max() - base.min())
    is_white = lum > 205 and sat < 26
    if is_white:
        base = np.array([243, 241, 236], np.float32)  # Натуральный тёплый оттенок бумаги

    gy, gx = np.gradient(Hm)
    norm_scale = 2.6 / (float(np.percentile(np.hypot(gx[::2, ::2], gy[::2, ::2]), 95)) + 1e-6)
    nx, ny = -gx * norm_scale, -gy * norm_scale

    # Мягкий боковой студийный свет (рассеянный, как от софтбокса — без пластикового глянца)
    lx, ly, lz = math.cos(light_ang) * 0.85, math.sin(light_ang) * 0.85, 0.75
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lambert = np.clip((nx * lx + ny * ly + lz) / (np.sqrt(nx * nx + ny * ny + 1.0) * ll), 0.0, 1.0)

    # Мягкая тональная кривая матовой бумаги + лёгкое затемнение в глубине складок (Ambient Occlusion)
    ao = 0.84 + 0.16 * Hm
    shade = (0.56 + 0.46 * (lambert ** 0.78)) * ao
    rgb = base[None, None, :] * shade[..., None]

    # Естественный оттенок в глубоких тенях заломов
    shadow = np.clip((0.88 - shade) * 2.2, 0.0, 1.0)
    tint = np.array([-14, -10, -4], np.float32) if is_white else (-base * 0.24)
    rgb += shadow[..., None] * tint[None, None, :]

    # Настоящая фактура бумажных волокон (тонкая целлюлоза + длинные волокна верже)
    fiber_fine = (_noise_layer(r, gh, gw, max(gh // 2, 16), max(gw // 2, 16)) - 0.5) * 7.5
    fiber_long = (_noise_layer(r, gh, gw, max(gh // 6, 8), max(gw, 32)) - 0.5) * 4.5
    rgb += (fiber_fine + fiber_long)[..., None]

    return np.clip(rgb, 0, 255).astype(np.uint8)

def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    """Полнокадровый реалистичный stop-motion фон мятой бумаги (alpha=255)."""
    if isinstance(rng, np.random.Generator):
        sig = str(rng.bit_generator.state)
        r0 = rng
    elif hasattr(rng, "getstate"):
        sig = str(rng.getstate())
        r0 = np.random.default_rng(abs(hash(sig)) % (2**64))
    else:
        sig = str(hash(rng))
        r0 = np.random.default_rng(abs(hash(rng)) % (2**64))

    w, h = int(w), int(h)
    p = min(max(float(progress), 0.0), 1.0)
    # Stop-motion ~8 FPS (24 кадра на 3 сек): каждый шаг — новое переминание и перекладывание листа
    step = int(p * 24)
    key = (sig, w, h, tuple(int(v) for v in color_rgb[:3]), step)
    if key in _CP_CACHE:
        return _CP_CACHE[key].copy()

    style = int(r0.integers(0, 3))
    base_seed = int(r0.integers(0, 2**31))
    base_light = float(r0.uniform(0, math.tau))

    gw, gh = max(w // 2, 32), max(h // 2, 32)
    r = np.random.default_rng(base_seed + step * 7919)
    light = base_light + float(r.uniform(-0.18, 0.18))

    Hm = _paper_height(gw, gh, r, style)
    rgb = _shade_paper(Hm, color_rgb, light, r, gh, gw)

    # Лёгкое живое смещение листа при stop-motion перекладке
    if step > 0:
        sh_x = int(r.integers(-max(5, w // 70), max(6, w // 70)))
        sh_y = int(r.integers(-max(5, h // 70), max(6, h // 70)))
        rgb = np.roll(rgb, (sh_y, sh_x), axis=(0, 1))

    res_rgb = np.asarray(Image.fromarray(rgb, "RGB").resize((w, h), Image.Resampling.BICUBIC))
    res = Image.fromarray(np.concatenate([res_rgb, np.full((h, w, 1), 255, np.uint8)], axis=2), "RGBA")
    if len(_CP_CACHE) > 48:
        _CP_CACHE.clear()
    _CP_CACHE[key] = res
    return res.copy()
