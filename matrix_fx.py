import math
import random
from PIL import Image, ImageDraw, ImageFont

KATAKANA = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ@#$%&*+=<>?")
FORMULAS = ["x² + y² = r²", "√(a²+b²)", "∑(n=1→∞)", "Δx / Δt", "∫ f(x)dx", "E = mc²", "sin(α)+cos(β)",
            "lim x→0", "π ≈ 3.14159", "a/b ÷ c/d", "100% × 0.5", "f'(x) = 2x", "x₁,₂ = (-b±√D)/2a", "∞ ≠ 0"]

def _font(sz):
    for name in ["msgothic.ttc", "YuGothM.ttc", "consolab.ttf", "courbd.ttf", "arialbd.ttf"]:
        try: return ImageFont.truetype(name, max(12, sz))
        except Exception: pass
    return ImageFont.load_default()

def draw_matrix_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    mode = rng.randint(0, 2)
    base_col = rng.choice(colors)
    bright_col = tuple(min(255, int(c * 0.45 + 165)) for c in base_col)

    if mode == 0:
        # 1. Классический цифровой дождь Матрицы на весь экран
        cell = max(20, min(w, h) // 36)
        f = _font(int(cell * 0.88))
        cols, rows = w // cell + 1, h // cell + 1
        for cx in range(cols):
            c_rng = random.Random(rng.randint(1, 99999) + cx * 131)
            speed = c_rng.uniform(0.6, 1.8)
            tail = c_rng.randint(max(6, rows // 3), max(12, rows))
            head = int((c_rng.randint(0, rows * 2) + (progress * rows * 2.2 * speed if is_anim else 0)) % (rows + tail))
            for ry in range(rows):
                dist = head - ry
                if 0 <= dist < tail:
                    ch_seed = int(cx * 97 + ry * 31 + (int(progress * 14) if c_rng.random() > 0.7 else 0))
                    ch = random.Random(ch_seed).choice(KATAKANA)
                    if dist == 0:
                        col = (*bright_col, 255)
                    else:
                        alpha = int(245 * ((1.0 - dist / tail) ** 1.3))
                        col = (*base_col, max(25, alpha))
                    draw.text((cx * cell, ry * cell), ch, font=f, fill=col)
    elif mode == 1:
        # 2. Математическая матрица: плотный ковёр из формул, корней, дробей и уравнений
        step_x, step_y = max(135, w // 7), max(38, h // 26)
        f = _font(max(16, step_y // 2))
        tick = int(progress * 8) if is_anim else 0
        for row, y in enumerate(range(8, h, step_y)):
            shift = int((progress * w * 0.35 * (-1 if row % 2 else 1)) % step_x) if is_anim else 0
            for col_i, x in enumerate(range(-step_x + shift, w + step_x, step_x)):
                r_loc = random.Random(rng.randint(1, 99999) + row * 53 + col_i * 19 + tick)
                txt = r_loc.choice(FORMULAS)
                draw.text((x, y), txt, font=f, fill=(*rng.choice(colors), r_loc.randint(150, 250)))
    else:
        # 3. Сплошной мерцающий массив символов и цифр от края до края
        cell = max(24, min(w, h) // 28)
        f = _font(int(cell * 0.85))
        tick = int(progress * 14) if is_anim else 0
        for ry in range(0, h, cell):
            for cx in range(0, w, cell):
                r_loc = random.Random(rng.randint(1, 99999) + cx * 17 + ry * 43 + tick)
                if r_loc.random() > 0.12:
                    draw.text((cx, ry), r_loc.choice(KATAKANA), font=f, fill=(*rng.choice(colors), r_loc.randint(90, 250)))
    return img
