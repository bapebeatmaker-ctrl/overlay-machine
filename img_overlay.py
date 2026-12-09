import os
import math
import random
import tempfile
import subprocess
import numpy as np
from PIL import Image
import imageio_ffmpeg

USER_SOURCE_IMAGE = None
KEEP_ORIGINAL_POS = False

def _open_any_image(path):
    try:
        im = Image.open(path)
        if getattr(im, "is_animated", False):
            im.seek(0)
        return im.convert("RGBA")
    except Exception:
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        tmp = tempfile.mktemp(suffix=".png")
        subprocess.run([ffmpeg, "-y", "-i", path, "-vframes", "1", tmp],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0, check=True)
        im = Image.open(tmp).convert("RGBA")
        try: os.remove(tmp)
        except OSError: pass
        return im

def set_user_image(path):
    global USER_SOURCE_IMAGE
    img = _open_any_image(path)
    arr = np.array(img, dtype=np.float32)
    h, w, _ = arr.shape

    if np.min(arr[:, :, 3]) > 250:
        corners = np.array([arr[0, 0, :3], arr[0, w - 1, :3], arr[h - 1, 0, :3], arr[h - 1, w - 1, :3]])
        bg_col = np.median(corners, axis=0)
        lum_bg = float(np.mean(bg_col))
        lum_px = np.mean(arr[:, :, :3], axis=2)
        if lum_bg < 35.0:
            arr[:, :, 3] = np.clip((lum_px - 14.0) * 1.45, 0.0, 255.0)
        elif lum_bg > 220.0:
            arr[:, :, 3] = np.clip((242.0 - lum_px) * 1.45, 0.0, 255.0)
        else:
            dist = np.linalg.norm(arr[:, :, :3] - bg_col, axis=2)
            arr[:, :, 3] = np.clip((dist - 24.0) * 5.2, 0.0, 255.0)

    clean = Image.fromarray(arr.astype(np.uint8), "RGBA")
    if not KEEP_ORIGINAL_POS:
        bbox = clean.getbbox()
        if bbox: clean = clean.crop(bbox)
    USER_SOURCE_IMAGE = clean

def render_image_overlay(w, h, seed, progress=0.0):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if USER_SOURCE_IMAGE is None: return canvas
    phase = progress * math.tau
    if KEEP_ORIGINAL_POS:
        sc = 1.0 + 0.04 * math.sin(phase)
        tw = max(16, int(w * 0.85 * sc))
        th = max(16, int(tw * (USER_SOURCE_IMAGE.height / max(1, USER_SOURCE_IMAGE.width))))
        if th > int(h * 0.85):
            th = int(h * 0.85 * sc); tw = max(16, int(th * (USER_SOURCE_IMAGE.width / max(1, USER_SOURCE_IMAGE.height))))
        piece = USER_SOURCE_IMAGE.resize((tw, th), Image.Resampling.LANCZOS)
        canvas.alpha_composite(piece, ((w - tw) // 2, (h - th) // 2))
        return canvas

    rng = random.Random(seed)
    mode, count = rng.randint(0, 2), rng.randint(4, 10)
    for i in range(count):
        zoom = 1.0 + rng.uniform(-0.25, 0.35) * math.sin(phase + i)
        angle = rng.choice([0, 90, -90, 180, rng.uniform(-45, 45)]) + rng.uniform(-25, 25) * math.sin(phase)
        if mode == 0:
            cx, cy = (w * ((i / max(1, count)) + progress * rng.choice([-0.5, 0.5]))) % w, rng.uniform(0.1, 0.9) * h
        elif mode == 1:
            cx, cy = (rng.uniform(0, w) + progress * w * 0.6) % w, (rng.uniform(0, h) + progress * h * 0.6) % h
        else:
            cx, cy = rng.uniform(0.08, 0.92) * w, rng.uniform(0.08, 0.92) * h
        tw = max(24, int(min(w, h) * rng.uniform(0.22, 0.9) * zoom))
        th = max(24, int(tw * (USER_SOURCE_IMAGE.height / max(1, USER_SOURCE_IMAGE.width))))
        piece = USER_SOURCE_IMAGE.resize((tw, th), Image.Resampling.LANCZOS).rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        canvas.alpha_composite(piece, (int(cx - piece.width / 2), int(cy - piece.height / 2)))
    return canvas
