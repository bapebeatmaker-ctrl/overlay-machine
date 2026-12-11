_CC_CACHE = {}


def _cc_rng(rng):
    """random.Random или np.random.Generator -> единый Generator."""
    if isinstance(rng, np.random.Generator):
        return rng
    seed = rng.getrandbits(64) if hasattr(rng, "getrandbits") else abs(hash(rng)) % (2**64)
    return np.random.default_rng(seed)


def _cc_flute_strip(L, T, base_rgb, phase=0.0, grain_seed=0, teeth=12, tiers=2, antiphase=False):
    """Ядро flute reveal: полоса открытой гофры L x T, полностью векторно.

    Рваные белёсые кромки лайнера, 2–3 яруса треугольного зигзага,
    тёмная глубина ячеек (-40%), светлые рёбра, крапчатое зерно.
    Светлый base_rgb -> серо-голубой белёсый крафт; цветной -> тонирование
    с сохранением белёсых потёртых рёбер.
    """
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
    # рваная ломаная кромка отрыва (не линейка): шум + низкочастотная волна
    jag_t = gr.uniform(0, edge * .9, L).astype(np.float32) + np.sin(ar * .13 + gr.uniform(0, 6)) * edge * .25
    jag_b = gr.uniform(0, edge * .9, L).astype(np.float32) + np.sin(ar * .11 + gr.uniform(0, 6)) * edge * .25
    top = edge + jag_t[None, :]
    bot = T - edge - jag_b[None, :]
    inside = (yy > top) & (yy < bot)
    # ярусы гофры, разделённые перемычками-лайнерами
    tier_h = (T - 2 * edge) / tiers
    ty = (yy - edge) / tier_h
    tidx = np.clip(ty.astype(np.int32), 0, tiers - 1)
    local = ty - tidx
    ph = phase + tidx * (0.5 if antiphase else 0.0)     # встречная -> ромбы
    tri = np.abs(((xx / (L / teeth) + ph) % 1.0) * 2 - 1.0)   # пилообразный зигзаг
    liner = np.broadcast_to((local < 0.10) | (local > 0.92), (T, L))
    dist = np.abs(local - (0.14 + tri * 0.74))
    rib = dist < 0.085                                   # белёсое ребро волны
    cell = (~rib) & (~liner)                             # глубина ячейки
    depth = body * 0.60                                  # -40% контраст объёма
    rib_col = (np.array([246, 244, 238], np.float32) if light
               else body * 0.35 + np.array([250, 248, 242], np.float32) * 0.65)
    liner_col = np.clip(body * 1.06, 0, 255)
    pal = np.stack([body, depth, rib_col, liner_col])    # палитра: тело/глубина/ребро/лайнер
    idx = np.zeros((T, L), np.uint8)
    idx[cell] = 1
    idx[rib] = 2
    idx[liner] = 3
    rgb = pal[idx]                                       # быстрый gather вместо масок по 3D
    shade = (np.clip(1 - dist * 1.6, 0, 1) * 0.2 * cell).astype(np.float32)
    rgb *= 1 - shade[..., None]                          # мягкое затенение у рёбер
    rim = inside & ((yy < top + 3) | (yy > bot - 3))
    rgb[rim] = np.clip(rgb[rim] * 1.12 + 10, 0, 255)     # высветленная кромка лайнера
    # крапчато-волокнистое зерно: светлая целлюлоза + тёмные микроточки
    n1 = gr.random((T, L), dtype=np.float32)
    n2 = gr.random((T, L), dtype=np.float32)
    rgb[n1 > 0.965] += 38
    rgb[n2 > 0.975] *= 0.55
    rgb += (gr.random((T, L, 1), dtype=np.float32) - 0.5) * 11
    out = np.empty((T, L, 4), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[..., 3] = inside * 255                           # сквозная альфа вне полосы
    return Image.fromarray(out, "RGBA")
