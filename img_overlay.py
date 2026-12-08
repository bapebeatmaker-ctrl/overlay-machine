import math
import random
import numpy as np
from PIL import Image

USER_SOURCE_IMAGE = None

def set_user_image(path):
    global USER_SOURCE_IMAGE
    img = Image.open(path).convert("RGBA")
    arr = np.array(img, dtype=np.float32)
    h, w, _ = arr.shape
    if np.min(arr[:, :, 3]) > 250:
        corners = np.array([arr[0, 0, :3], arr[0, w - 1, :3], arr[h - 1, 0, :3], arr[h - 1, w - 1, :3]])
        bg_col = np.median(corners, axis=0)
        dist = np.linalg.norm(arr[:, :, :3] - bg_col, axis=2)
        arr[:, :, 3] = np.clip((dist - 22.0) * 5.5, 0.0, 255.0)
    clean = Image.fromarray(arr.astype(np.uint8), "RGBA")
    bbox = clean.getbbox()
    USER_SOURCE_IMAGE = clean.crop(bbox) if bbox else clean

def render_image_overlay(w, h, seed, progress=0.0):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if USER_SOURCE_IMAGE is None:
        return canvas
    rng = random.Random(seed)
    phase = progress * math.tau
    for i in range(rng.randint(5, 14)):
        scale = rng.uniform(0.18, 0.85)
        base_angle = rng.uniform(-180, 180)
        rot_speed = rng.choice([-1, 0, 1]) * rng.uniform(15, 65)
        cx, cy = rng.uniform(0.05, 0.95) * w, rng.uniform(0.05, 0.95) * h
        dx = rng.uniform(-w * 0.08, w * 0.08) * math.sin(phase + i * 1.1)
        dy = rng.uniform(-h * 0.08, h * 0.08) * math.cos(phase + i * 0.9)
        pulse = 1.0 + 0.12 * math.sin(phase * 2.0 + i)
        opacity = rng.uniform(0.55, 1.0)
        tw = max(24, int(min(w, h) * scale * pulse))
        th = max(24, int(tw * (USER_SOURCE_IMAGE.height / max(1, USER_SOURCE_IMAGE.width))))
        piece = USER_SOURCE_IMAGE.resize((tw, th), Image.Resampling.LANCZOS)
        if opacity < 0.99:
            r, g, b, a = piece.split()
            piece = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(p * opacity))))
        piece = piece.rotate(base_angle + rot_speed * progress, expand=True, resample=Image.Resampling.BICUBIC)
        canvas.alpha_composite(piece, (int(cx + dx - piece.width / 2), int(cy + dy - piece.height / 2)))
    return canvas
