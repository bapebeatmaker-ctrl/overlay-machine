import math, random
from PIL import Image, ImageDraw

def _make_tape_strip(length, width, style, user_col, rng):
    tile = Image.new("RGBA", (length + 24, width + 16), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile, "RGBA")
    x0, y0, x1, y1 = 12, 8, 12 + length, 8 + width

    if style == 0:
        base, hi, alpha = (195, 202, 210), (248, 250, 255), 235
    elif style == 1:
        base, hi, alpha = (232, 232, 226), (255, 255, 255), 145
    elif style == 2:
        base, hi, alpha = user_col, tuple(min(255, c + 45) for c in user_col), 220
    else:
        base, hi, alpha = (48, 52, 58), (110, 116, 124), 240

    tooth = max(4, width // 10)
    l_pts = [(x0 + (tooth if i % 2 else 0), y) for i, y in enumerate(range(y0, y1 + tooth, tooth))]
    r_pts = list(reversed([(x1 - (tooth if i % 2 else 0), y) for i, y in enumerate(range(y0, y1 + tooth, tooth))]))
    td.polygon(l_pts + r_pts, fill=(*base, alpha))

    for _ in range(max(4, width // 8)):
        ly = rng.randint(y0 + 3, max(y0 + 4, y1 - 3))
        td.line([(x0 + 4, ly), (x1 - 4, ly)], fill=(*hi, min(255, alpha + 20)), width=rng.randint(1, 3))
    return tile

def draw_tape_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mode = rng.choices([0, 1, 2], weights=[55, 25, 20])[0]
    count = 1 if mode == 0 else (2 if mode == 1 else rng.randint(3, 5))

    for i in range(count):
        if is_anim and progress < (i * 0.22):
            continue
        style = rng.randint(0, 3)
        col = rng.choice(colors)
        vertical = (rng.random() > 0.5)
        length = rng.randint(int(min(w, h) * 0.24), int(max(w, h) * 0.88))
        width = rng.randint(max(24, min(w, h) // 28), max(85, min(w, h) // 9))

        strip = _make_tape_strip(length, width, style, col, rng)
        base_ang = 90 if vertical else 0
        jitter_ang = rng.uniform(-7.0, 7.0)
        rot = strip.rotate(base_ang + jitter_ang, expand=True, resample=Image.Resampling.BICUBIC)

        cx = rng.randint(int(w * 0.15), int(w * 0.85))
        cy = rng.randint(int(h * 0.15), int(h * 0.85))
        if is_anim:
            slap = min(1.0, (progress - i * 0.22) * 5.0)
            cy -= int((1.0 - slap) * 35)
        img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))
    return img
