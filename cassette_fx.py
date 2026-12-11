import math, random
from PIL import Image, ImageDraw

def _reel(draw, cx, cy, r, ang, col):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(22, 24, 28, 255), outline=col, width=max(2, r // 12))
    hub = int(r * 0.44)
    draw.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], fill=(242, 242, 238, 255))
    for i in range(6):
        a = ang + (i / 6.0) * math.tau
        x1, y1 = cx + math.cos(a) * (hub * 0.45), cy + math.sin(a) * (hub * 0.45)
        x2, y2 = cx + math.cos(a) * (hub * 0.92), cy + math.sin(a) * (hub * 0.92)
        draw.line([(int(x1), int(y1)), (int(x2), int(y2))], fill=(22, 24, 28, 255), width=max(2, r // 14))

def _cassette(w, h, rng, colors, ang, tape_mode=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    body_c = (*colors[0], 248)
    accent_c = (*colors[1 % len(colors)], 248)
    detail_c = (*colors[2 % len(colors)], 248)
    m = max(4, min(w, h) // 28)

    if tape_mode:
        # Компактная аудиокассета
        draw.rounded_rectangle([m, m, w - m, h - m], radius=max(10, m * 2), fill=body_c, outline=detail_c, width=3)
        draw.rectangle([int(w * 0.14), int(h * 0.16), int(w * 0.86), int(h * 0.64)], fill=accent_c)
        win = [int(w * 0.24), int(h * 0.28), int(w * 0.76), int(h * 0.54)]
        draw.rounded_rectangle(win, radius=8, fill=(28, 30, 34, 255))
        rr = max(14, int(h * 0.11))
        _reel(draw, int(w * 0.34), int(h * 0.41), rr, ang, detail_c)
        _reel(draw, int(w * 0.66), int(h * 0.41), rr, ang * 1.15, detail_c)
        draw.polygon([(int(w * 0.22), h - m), (int(w * 0.28), int(h * 0.74)), (int(w * 0.72), int(h * 0.74)), (int(w * 0.78), h - m)], fill=(34, 36, 40, 255))
    else:
        # Классическая VHS-кассета
        draw.rounded_rectangle([m, m, w - m, h - m], radius=max(8, m * 2), fill=body_c, outline=detail_c, width=3)
        draw.rectangle([m + 4, m + 4, w - m - 4, int(h * 0.20)], fill=accent_c)
        rr = max(22, int(min(w, h) * 0.17))
        for cx in (int(w * 0.27), int(w * 0.73)):
            draw.ellipse([cx - rr - 4, int(h * 0.54) - rr - 4, cx + rr + 4, int(h * 0.54) + rr + 4], fill=(240, 240, 236, 255))
            _reel(draw, cx, int(h * 0.54), rr, ang, detail_c)
        draw.rectangle([int(w * 0.43), int(h * 0.30), int(w * 0.57), int(h * 0.78)], fill=accent_c, outline=detail_c, width=2)
    return img

def draw_cassettes_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mode = rng.randint(0, 2)
    ang = (progress * math.tau * 3.0) if is_anim else rng.uniform(0, math.tau)
    count = 1 if mode == 0 else (2 if mode == 1 else rng.randint(4, 7))

    for i in range(count):
        cw = int(min(w, h) * (0.68 if count == 1 else (0.52 if count == 2 else rng.uniform(0.32, 0.46))))
        ch = int(cw * 0.62)
        c_cols = [colors[(i + k) % len(colors)] for k in range(3)]
        tile = _cassette(cw, ch, rng, c_cols, ang + i * 0.9, tape_mode=(rng.random() > 0.45))
        rot_ang = rng.uniform(-22, 22) + (math.sin(progress * math.tau + i) * 5.0 if is_anim else 0.0)
        rot = tile.rotate(rot_ang, expand=True, resample=Image.Resampling.BICUBIC)
        cx = (w // 2) if count == 1 else rng.randint(int(w * 0.22), int(w * 0.78))
        cy = (h // 2) if count == 1 else rng.randint(int(h * 0.20), int(h * 0.80))
        img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))
    return img
