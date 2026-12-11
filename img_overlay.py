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

