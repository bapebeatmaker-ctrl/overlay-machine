import math
import random
from PIL import Image, ImageDraw

def draw_rails_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    col = rng.choice(colors)
    rail_col = tuple(min(255, int(c * 0.6 + 115)) for c in col) + (248,)
    tie_col = tuple(max(25, int(c * 0.45)) for c in col) + (235,)

    # Режимы пути: 0 = прямой, 1 = поворот налево/направо, 2 = стрелка/разветвление, 3 = перекрёсток
    mode = rng.randint(0, 3)
    turn_dir = rng.choice([-1, 1]) if mode == 1 else 0
    stop_motion = rng.random() > 0.55
    p = (int(progress * 8) / 8.0) if (is_anim and stop_motion) else (progress if is_anim else 0.35)

    hor_y = int(h * rng.uniform(0.32, 0.45))
    vx = w // 2 + int(turn_dir * w * 0.28)
    gauge_bot = w * rng.uniform(0.46, 0.62)

    def path_center(t):
        curve = (turn_dir * (w * 0.32) * ((1.0 - t) ** 2.1)) if mode == 1 else 0.0
        return w // 2 + (vx - w // 2) * (1.0 - t) + curve

    # 1. Поперечные шпалы с перспективой и бегущим таймлапсом
    ties = 26
    shift = (p * 6.0) % 1.0
    for i in range(ties):
        raw_t = (i + shift) / ties
        t = raw_t ** 1.65
        y = int(hor_y + (h - hor_y) * t)
        cx = path_center(t)
        hw = max(12, int((gauge_bot * 0.72) * t))
        th = max(2, int(14 * t))
        draw.rectangle([int(cx - hw), y - th // 2, int(cx + hw), y + th // 2], fill=tie_col)

    # 2. Две стальные рельсы к горизонту
    steps = 40
    left_pts, right_pts = [], []
    for s in range(steps + 1):
        t = (s / steps) ** 1.4
        y = int(hor_y + (h - hor_y) * t)
        cx = path_center(t)
        half_g = max(4, (gauge_bot * 0.5) * t)
        left_pts.append((int(cx - half_g), y))
        right_pts.append((int(cx + half_g), y))

    for i in range(steps):
        w_r = max(2, int(11 * ((i / steps) ** 1.2)))
        draw.line([left_pts[i], left_pts[i + 1]], fill=rail_col, width=w_r)
        draw.line([right_pts[i], right_pts[i + 1]], fill=rail_col, width=w_r)

    # 3. Дополнительные пути для стрелочного перевода или крестовины
    if mode == 2:
        branch_pts = [(int(w // 2 + (w * 0.45) * ((s / steps) ** 1.5) * rng.choice([-1, 1])), int(hor_y + (h - hor_y) * (s / steps))) for s in range(steps + 1)]
        for i in range(steps):
            draw.line([branch_pts[i], branch_pts[i + 1]], fill=rail_col, width=max(2, int(8 * (i / steps))))
    elif mode == 3:
        cy = int(hor_y + (h - hor_y) * 0.58)
        draw.line([(0, cy - 18), (w, cy + 28)], fill=rail_col, width=7)
        draw.line([(0, cy + 16), (w, cy + 62)], fill=rail_col, width=9)

    return img
