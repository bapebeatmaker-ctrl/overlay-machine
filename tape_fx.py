import math
import random
from PIL import Image, ImageDraw

def _make_tape_strip(length, width, style, col, rng):
    im = Image.new("RGBA", (length + 30, width + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    if style == 0:
        fill_c, edge_c, gloss = (232, 238, 245, 138), (255, 255, 255, 195), True
    elif style == 1:
        fill_c, edge_c, gloss = (234, 224, 192, 228), (212, 198, 162, 245), False
    else:
        fill_c, edge_c, gloss = (*col, 238), tuple(min(255, c + 35) for c in col) + (250,), True

    # Рваные зубчатые края отрыва слева и справа
    pts_l = [(15 + rng.randint(-6, 6), y) for y in range(5, width + 6, max(4, width // 8))]
    pts_r = [(15 + length + rng.randint(-6, 6), y) for y in range(5, width + 6, max(4, width // 8))]
    poly = pts_l + list(reversed(pts_r))
    d.polygon(poly, fill=fill_c, outline=edge_c)

    if gloss:
        d.line([(20, 8), (length + 10, 8)], fill=(255, 255, 255, 175), width=2)
        d.line([(20, width + 2), (length + 10, width + 2)], fill=(255, 255, 255, 145), width=2)
    for _ in range(rng.randint(3, 8)):
        wx = rng.randint(25, max(30, length))
        d.line([(wx, 6), (wx + rng.randint(-12, 12), width + 4)], fill=(255, 255, 255, 95), width=2)
    return im

def draw_tape_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    count = rng.randint(1, 5)
    p = progress if is_anim else 1.0
    vis_count = max(1, int(math.ceil(count * max(0.15, p))))

    for i in range(vis_count):
        style = rng.randint(0, 2)
        col = rng.choice(colors)
        tw = rng.randint(max(34, min(w, h) // 18), max(95, min(w, h) // 7))
        tl = rng.randint(int(min(w, h) * 0.28), int(max(w, h) * 0.88))
        frac = min(1.0, (p * count - i)) if is_anim else 1.0
        cur_len = max(30, int(tl * max(0.15, frac)))

        strip = _make_tape_strip(cur_len, tw, style, col, rng)
        ang = rng.choice([0, 90, -45, 45, rng.uniform(-35, 35)])
        rot = strip.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
        cx = rng.randint(int(w * 0.14), int(w * 0.86))
        cy = rng.randint(int(h * 0.14), int(h * 0.86))
        img.alpha_composite(rot, (int(cx - rot.width // 2), int(cy - rot.height // 2)))
    return img
