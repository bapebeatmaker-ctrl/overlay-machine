import math, random
from PIL import Image, ImageDraw

def draw_rails_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    col = rng.choice(colors)
    steel_top = tuple(min(255, int(c * 0.4 + 175)) for c in col) + (255,)
    steel_side = tuple(max(35, int(c * 0.45)) for c in col) + (250,)
    wood_tie = (78, 54, 38, 248)
    wood_hi = (118, 86, 62, 245)

    mode = rng.randint(0, 3)  # 0=прямой, 1=поворот, 2=стрелка, 3=перекрёсток
    turn_dir = rng.choice([-1, 1]) if mode == 1 else 0
    stop_motion = rng.random() > 0.6
    p = (int(progress * 9) / 9.0) if (is_anim and stop_motion) else (progress if is_anim else 0.35)

    hor_y = int(h * rng.uniform(0.32, 0.44))
    vx = w // 2 + int(turn_dir * w * 0.28)
    gauge_bot = w * rng.uniform(0.48, 0.62)

    def path_center(t):
        curve = (turn_dir * (w * 0.34) * ((1.0 - t) ** 2.1)) if mode == 1 else 0.0
        return w // 2 + (vx - w // 2) * (1.0 - t) + curve

    # 1. Массивные 3D-шпалы с фактурой и металлическими креплениями
    ties = 24
    shift = (p * 7.0) % 1.0
    for i in range(ties):
        t = ((i + shift) / ties) ** 1.7
        y = int(hor_y + (h - hor_y) * t)
        cx = path_center(t)
        hw = max(16, int((gauge_bot * 0.78) * t))
        th = max(3, int(22 * t))
        draw.rectangle([int(cx - hw), y - th // 2, int(cx + hw), y + th // 2], fill=wood_tie, outline=(32, 22, 16, 255), width=max(1, int(2 * t)))
        draw.line([(int(cx - hw + 4), y - th // 2 + 2), (int(cx + hw - 4), y - th // 2 + 2)], fill=wood_hi, width=max(1, int(3 * t)))
        # Металлические подкладки-крепления под рельсами
        hg = max(5, (gauge_bot * 0.5) * t)
        pw = max(3, int(14 * t))
        for rx in (int(cx - hg), int(cx + hg)):
            draw.rectangle([rx - pw, y - th // 2 - 2, rx + pw, y + th // 2 + 2], fill=(44, 48, 54, 255))

    # 2. Объёмные двутавровые рельсы (подошва + шейка + зеркальная головка)
    steps = 42
    l_pts, r_pts = [], []
    for s in range(steps + 1):
        t = (s / steps) ** 1.45
        y = int(hor_y + (h - hor_y) * t)
        cx = path_center(t)
        hg = max(5, (gauge_bot * 0.5) * t)
        l_pts.append((int(cx - hg), y))
        r_pts.append((int(cx + hg), y))

    for i in range(steps):
        t = i / steps
        w_base = max(4, int(22 * (t ** 1.25)))
        w_head = max(2, int(10 * (t ** 1.25)))
        draw.line([l_pts[i], l_pts[i + 1]], fill=steel_side, width=w_base)
        draw.line([r_pts[i], r_pts[i + 1]], fill=steel_side, width=w_base)
        draw.line([l_pts[i], l_pts[i + 1]], fill=steel_top, width=w_head)
        draw.line([r_pts[i], r_pts[i + 1]], fill=steel_top, width=w_head)

    if mode == 2:
        b_dir = rng.choice([-1, 1])
        b_pts = [(int(w // 2 + (w * 0.48) * ((s / steps) ** 1.55) * b_dir), int(hor_y + (h - hor_y) * (s / steps))) for s in range(steps + 1)]
        for i in range(steps):
            draw.line([b_pts[i], b_pts[i + 1]], fill=steel_side, width=max(3, int(16 * (i / steps))))
            draw.line([b_pts[i], b_pts[i + 1]], fill=steel_top, width=max(2, int(7 * (i / steps))))
    elif mode == 3:
        cy = int(hor_y + (h - hor_y) * 0.6)
        draw.line([(0, cy - 22), (w, cy + 32)], fill=steel_side, width=16); draw.line([(0, cy - 22), (w, cy + 32)], fill=steel_top, width=7)
        draw.line([(0, cy + 24), (w, cy + 78)], fill=steel_side, width=20); draw.line([(0, cy + 24), (w, cy + 78)], fill=steel_top, width=9)
    return img
