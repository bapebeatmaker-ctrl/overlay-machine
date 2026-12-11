import os, math, random, tempfile, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
import imageio_ffmpeg

USER_SOURCE_IMAGE = None
KEEP_ORIGINAL_POS = False

def _open_any_image(path):
    try:
        image = Image.open(path)
        if getattr(image, "is_animated", False): image.seek(0)
        return image.convert("RGBA")
    except Exception:
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        fd, tmp = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        try:
            subprocess.run([ffmpeg, "-y", "-i", path, "-vframes", "1", tmp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0), check=True)
            return Image.open(tmp).convert("RGBA")
        finally:
            try: os.remove(tmp)
            except OSError: pass

def _smart_cutout(image):
    arr = np.array(image, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 4: return image
    if np.min(arr[:, :, 3]) <= 245: return image
    h, w, _ = arr.shape
    border = np.concatenate([arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]], axis=0)
    bg_med = np.median(border, axis=0)
    bg_std = max(18.0, float(np.mean(np.std(border, axis=0))) * 1.35)
    dist = np.sqrt(np.sum((arr[:, :, :3] - bg_med) ** 2, axis=2))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge_mask = np.clip(np.minimum(np.minimum(xx, w - 1 - xx) / max(1.0, w * 0.12), np.minimum(yy, h - 1 - yy) / max(1.0, h * 0.12)), 0.0, 1.0)
    arr[:, :, 3] = np.clip((dist - bg_std) * 5.5, 0.0, 255.0) * edge_mask
    res = Image.fromarray(arr.astype(np.uint8), "RGBA")
    res.putalpha(res.getchannel("A").filter(ImageFilter.GaussianBlur(1.0)))
    return res

def set_user_image(path):
    global USER_SOURCE_IMAGE
    USER_SOURCE_IMAGE = _open_any_image(path)

def _fit_cover(image, w, h):
    factor = max(w / max(1, image.width), h / max(1, image.height))
    resized = image.resize((max(1, int(image.width * factor)), max(1, int(image.height * factor))), Image.Resampling.LANCZOS)
    x0 = (resized.width - w) // 2
    y0 = (resized.height - h) // 2
    return resized.crop((x0, y0, x0 + w, y0 + h))

def _fit_contain(image, w, h, scale):
    max_w, max_h = max(1, int(w * scale)), max(1, int(h * scale))
    factor = min(max_w / max(1, image.width), max_h / max(1, image.height))
    return image.resize((max(1, int(image.width * factor)), max(1, int(image.height * factor))), Image.Resampling.LANCZOS)

def _to_stencil(img, c1, c2, thr_shift=0.0):
    arr = np.array(img, dtype=np.float32)
    lum = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114) / 255.0
    blur_lum = np.array(Image.fromarray((lum * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(12)), np.float32) / 255.0
    detail = np.abs(lum - blur_lum) * 3.0 + (0.52 - lum) * 0.6 + thr_shift
    hi_mask = detail > 0.34
    mid_mask = (detail > 0.20) & (~hi_mask)
    out = np.zeros_like(arr, dtype=np.uint8)
    out[hi_mask, :3] = c1
    out[mid_mask, :3] = c2
    a = np.where(hi_mask, 245, np.where(mid_mask, 165, 0)).astype(np.float32)
    out[:, :, 3] = (a * (arr[:, :, 3] / 255.0)).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

def _torn_piece(src, size, seed):
    r = random.Random(seed)
    crop = _fit_cover(src, size, size)
    cx, cy, rad = size / 2.0, size / 2.0, size * 0.45
    pts = [(int(cx + math.cos((i / 36) * math.tau) * rad * r.uniform(0.72, 1.02)),
            int(cy + math.sin((i / 36) * math.tau) * rad * r.uniform(0.72, 1.02))) for i in range(36)]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    orig_a = np.array(crop.getchannel("A"), np.float32) / 255.0
    crop.putalpha(Image.fromarray((np.array(mask, np.float32) * orig_a).astype(np.uint8), "L"))
    return crop

def render_image_overlay(w, h, seed, progress=0.0, colors=None):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if USER_SOURCE_IMAGE is None: return canvas

    rng = random.Random(seed)
    cols = [tuple(int(v) for v in c[:3]) for c in (colors or []) if isinstance(c, (tuple, list)) and len(c) >= 3]
    if not cols: cols = [(245, 245, 245), (239, 68, 68), (30, 32, 38)]
    c1, c2 = cols[0], cols[1 % len(cols)]

    p = min(max(float(progress), 0.0), 1.0)
    phase = p * math.tau
    step = int(p * 27)

    if KEEP_ORIGINAL_POS:
        piece = _fit_contain(_smart_cutout(USER_SOURCE_IMAGE), w, h, 0.85 * (1.0 + 0.05 * math.sin(phase * 2.0)))
        if rng.random() > 0.45: piece = _to_stencil(piece, c1, c2, math.sin(phase) * 0.04)
        canvas.alpha_composite(piece, ((w - piece.width) // 2, (h - piece.height) // 2))
        return canvas

    mode = rng.randint(0, 5)  # 0=Полнокадровый трафарет/ксерокс, 1=Рваный коллаж-разброс, 2=Бегущие кино-полосы, 3=Калейдоскоп-сетка, 4=Сканлайн-растр, 5=RGB-глитч вырезка

    if mode == 0:
        # 1. Полнокадровый трафаретный принт на весь экран (в цветах пользователя)
        full = _fit_cover(USER_SOURCE_IMAGE, w, h)
        if rng.random() > 0.5: full = ImageOps.mirror(full)
        stamp = _to_stencil(full, c1, c2, thr_shift=math.sin(phase * 2.0) * 0.06)
        dx, dy = int(math.sin(phase) * 14), int(math.cos(phase * 2.0) * 10)
        canvas.alpha_composite(stamp, (dx, dy))

    elif mode == 1:
        # 2. Рваный коллаж из 7-12 обрывков по всему кадру (Stop-Motion)
        sr = random.Random(seed + step * 7919)
        cut = _smart_cutout(USER_SOURCE_IMAGE)
        for i in range(rng.randint(7, 12)):
            sz = sr.randint(max(120, min(w, h) // 5), max(260, min(w, h) // 2))
            frag = _torn_piece(cut if i % 2 == 0 else USER_SOURCE_IMAGE, sz, seed + i * 31)
            if i % 3 == 0: frag = _to_stencil(frag, c1, c2)
            frag = frag.rotate(sr.uniform(-35, 35), expand=True, resample=Image.Resampling.BICUBIC)
            cx, cy = sr.randint(0, w), sr.randint(0, h)
            canvas.alpha_composite(frag, (cx - frag.width // 2, cy - frag.height // 2))

    elif mode == 2:
        # 3. Динамичные бегущие кино-полосы (горизонтальные или вертикальные)
        full = _to_stencil(_fit_cover(USER_SOURCE_IMAGE, w, h), c1, c2) if rng.random() > 0.4 else _fit_cover(USER_SOURCE_IMAGE, w, h)
        n = rng.randint(4, 7)
        sh = h // n
        for i in range(n):
            if i % 2 == 1 and rng.random() > 0.5: continue
            y0, y1 = i * sh, min(h, (i + 1) * sh - max(8, sh // 6))
            if y1 <= y0 + 6: continue
            strip = full.crop((0, y0, w, y1))
            shift_x = int(((p * w * 1.6 * (1 if i % 2 == 0 else -1)) + i * 90) % w)
            canvas.alpha_composite(strip, (shift_x - w, y0))
            canvas.alpha_composite(strip, (shift_x, y0))

    elif mode == 3:
        # 4. Калейдоскоп / ритмичный паттерн на весь экран
        cut = _smart_cutout(USER_SOURCE_IMAGE)
        cols_n = rng.randint(2, 3)
        cw = w // cols_n
        rows_n = max(3, h // cw + 1)
        tile = _fit_contain(cut, cw, cw, 0.88 * (1.0 + 0.08 * math.sin(phase * 2.0)))
        if rng.random() > 0.45: tile = _to_stencil(tile, c1, c2)
        for ry in range(rows_n):
            for cx_i in range(cols_n):
                t_c = ImageOps.mirror(tile) if (cx_i + ry) % 2 == 1 else tile
                px = cx_i * cw + (cw - t_c.width) // 2 + int(math.sin(phase + ry) * 12)
                py = ry * cw + (cw - t_c.height) // 2 + int(math.cos(phase + cx_i) * 12)
                canvas.alpha_composite(t_c, (px, py))

    elif mode == 4:
        # 5. Растровый сканлайн-оверлей на весь кадр
        stamp = _to_stencil(_fit_cover(USER_SOURCE_IMAGE, w, h), c1, c2)
        arr = np.array(stamp)
        line_step = max(6, h // 110)
        shift_y = int((p * line_step * 8) % line_step)
        mask_lines = (np.arange(h) + shift_y) % line_step < (line_step // 2)
        arr[mask_lines, 3] = 0
        canvas = Image.fromarray(arr, "RGBA")

    else:
        # 6. RGB-глитч расслоение объекта с бегущими разрывами
        cut = _smart_cutout(USER_SOURCE_IMAGE)
        bbox = cut.getbbox()
        if bbox and (bbox[2] - bbox[0]) > 24: cut = cut.crop(bbox)
        piece = _fit_contain(cut, w, h, 0.86)
        arr = np.array(_to_stencil(piece, c1, c2))
        sh = int(12 + abs(math.sin(phase * 4.0)) * 26)
        l_src, r_src = np.roll(arr, -sh, axis=1), np.roll(arr, sh, axis=1)
        out = np.zeros_like(arr)
        out[:, :, 0] = np.maximum(arr[:, :, 0], l_src[:, :, 0])
        out[:, :, 1] = arr[:, :, 1]
        out[:, :, 2] = np.maximum(arr[:, :, 2], r_src[:, :, 2])
        out[:, :, 3] = np.maximum(arr[:, :, 3], np.maximum(l_src[:, :, 3], r_src[:, :, 3]) // 2)
        sr = random.Random(seed + step * 31)
        for _ in range(7):
            y0 = sr.randint(0, max(0, out.shape[0] - 14))
            bh = sr.randint(4, max(6, out.shape[0] // 14))
            out[y0:y0 + bh] = np.roll(out[y0:y0 + bh], sr.randint(-35, 35), axis=1)
        gl = Image.fromarray(out, "RGBA")
        canvas.alpha_composite(gl, ((w - gl.width) // 2, (h - gl.height) // 2))

    return canvas

