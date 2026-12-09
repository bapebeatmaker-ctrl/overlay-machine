import math
import random
from PIL import Image, ImageDraw

def _draw_reel(draw, cx, cy, r_hub, r_tape, angle_deg, tooth_col=(245, 245, 245, 255), tape_col=(42, 26, 18, 245)):
    if r_tape > r_hub:
        draw.ellipse([cx - r_tape, cy - r_tape, cx + r_tape, cy + r_tape], fill=tape_col, outline=(20, 12, 8, 255), width=2)
    draw.ellipse([cx - r_hub, cy - r_hub, cx + r_hub, cy + r_hub], fill=(20, 22, 26, 230), outline=tooth_col, width=3)
    for k in range(6):
        a = math.radians(angle_deg + k * 60)
        x0, y0 = cx + math.cos(a) * (r_hub * 0.45), cy + math.sin(a) * (r_hub * 0.45)
        x1, y1 = cx + math.cos(a) * (r_hub * 0.92), cy + math.sin(a) * (r_hub * 0.92)
        draw.line([(int(x0), int(y0)), (int(x1), int(y1))], fill=tooth_col, width=max(2, int(r_hub * 0.16)))

def _make_vhs(w, style, body_col, angle, tape_ratio):
    h = int(w * 0.56)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    bg = (24, 25, 28, 252) if style != 2 else (*body_col, 248)
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius=max(8, w // 28), fill=bg, outline=(85, 90, 98, 255), width=3)
    d.rectangle([6, int(h * 0.16), w - 7, int(h * 0.19)], fill=(55, 58, 64, 255))
    # Левое и правое прозрачные окна бобин
    win_y0, win_y1 = int(h * 0.25), int(h * 0.86)
    lx0, lx1 = int(w * 0.06), int(w * 0.34)
    rx0, rx1 = int(w * 0.66), int(w * 0.94)
    d.rounded_rectangle([lx0, win_y0, lx1, win_y1], radius=16, fill=(215, 220, 226, 175), outline=(65, 70, 76, 255), width=2)
    d.rounded_rectangle([rx0, win_y0, rx1, win_y1], radius=16, fill=(215, 220, 226, 175), outline=(65, 70, 76, 255), width=2)
    # Бобины и магнитная лента
    r_hub = int(w * 0.055)
    r_max = int(w * 0.125)
    rl = int(r_hub + (r_max - r_hub) * tape_ratio)
    rr = int(r_hub + (r_max - r_hub) * (1.0 - tape_ratio))
    _draw_reel(d, (lx0 + lx1) // 2, (win_y0 + win_y1) // 2, r_hub, rl, angle)
    _draw_reel(d, (rx0 + rx1) // 2, (win_y0 + win_y1) // 2, r_hub, rr, angle * 1.15)
    # Центральная наклейка (пустая или белая разлинованная)
    cx0, cx1 = int(w * 0.36), int(w * 0.64)
    if style == 1:
        d.rounded_rectangle([cx0, win_y0, cx1, win_y1], radius=6, fill=(246, 245, 240, 255))
        for ly in range(win_y0 + 18, win_y1 - 10, max(12, (win_y1 - win_y0) // 4)):
            d.line([(cx0 + 10, ly), (cx1 - 10, ly)], fill=(170, 175, 182, 255), width=2)
    else:
        d.rounded_rectangle([cx0, win_y0, cx1, win_y1], radius=6, fill=(32, 34, 38, 255), outline=(70, 74, 80, 255), width=2)
    return im

def _make_audio_cassette(w, style, body_col, angle, tape_ratio):
    h = int(w * 0.63)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    shells = [(220, 228, 236, 165), (52, 58, 64, 215), (*body_col, 210), (20, 184, 166, 185), (234, 88, 12, 185)]
    sh_c = shells[style % len(shells)]
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius=max(8, w // 24), fill=sh_c, outline=(90, 95, 105, 255), width=3)
    # Наклейка и прозрачное центральное окно
    lbl_c = (238, 236, 228, 230) if style in (1, 4) else (255, 255, 255, 70)
    d.rounded_rectangle([int(w * 0.08), int(h * 0.16), int(w * 0.92), int(h * 0.76)], radius=8, fill=lbl_c, outline=(70, 75, 82, 255), width=2)
    d.rounded_rectangle([int(w * 0.22), int(h * 0.34), int(w * 0.78), int(h * 0.64)], radius=12, fill=(240, 244, 248, 150), outline=(50, 55, 62, 255), width=2)
    # Левая и правая шестерёнки
    r_hub, r_max = int(w * 0.065), int(w * 0.165)
    rl = int(r_hub + (r_max - r_hub) * tape_ratio)
    rr = int(r_hub + (r_max - r_hub) * (1.0 - tape_ratio))
    _draw_reel(d, int(w * 0.31), int(h * 0.49), r_hub, rl, angle, tooth_col=(245, 245, 245, 255))
    _draw_reel(d, int(w * 0.69), int(h * 0.49), r_hub, rr, angle * 1.12, tooth_col=(245, 245, 245, 255))
    # Нижняя трапеция лентопротяжки + красные ролики
    d.polygon([(int(w * 0.16), h - 3), (int(w * 0.22), int(h * 0.79)), (int(w * 0.78), int(h * 0.79)), (int(w * 0.84), h - 3)], fill=(45, 48, 54, 235))
    for rx in (int(w * 0.12), int(w * 0.88)):
        d.ellipse([rx - 7, int(h * 0.12) - 7, rx + 7, int(h * 0.12) + 7], fill=(220, 38, 38, 255))
    return im

def draw_cassettes_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    total = rng.randint(1, 6)
    p = progress if is_anim else 0.35

    for i in range(total):
        is_vhs = rng.random() > 0.45
        st = rng.randint(0, 4)
        col = rng.choice(colors)
        cw = int(min(w, h) * (rng.uniform(0.55, 0.82) if total == 1 else rng.uniform(0.28, 0.52)))
        dir_sign = rng.choice([-1, 1])
        spin = p * 720.0 * dir_sign + i * 45.0
        tape_r = max(0.12, min(0.88, 0.5 + 0.35 * math.sin(p * math.pi + i) * dir_sign))

        cass = _make_vhs(cw, st, col, spin, tape_r) if is_vhs else _make_audio_cassette(cw, st, col, spin, tape_r)
        rot_deg = rng.choice([0, 0, 180, 90, -90, rng.uniform(-35, 35)])
        cass = cass.rotate(rot_deg, expand=True, resample=Image.Resampling.BICUBIC)

        cx = (w // 2) if total == 1 else rng.randint(int(w * 0.12), int(w * 0.88))
        cy = (h // 2) if total == 1 else rng.randint(int(h * 0.12), int(h * 0.88))
        img.alpha_composite(cass, (int(cx - cass.width // 2), int(cy - cass.height // 2)))
    return img
