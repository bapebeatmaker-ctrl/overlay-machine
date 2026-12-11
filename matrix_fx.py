import random
from PIL import Image, ImageDraw, ImageFont

KATAKANA = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ@#$%&*+=<>?")
FORMULAS = ["x²+y²=r²", "√(a²+b²)", "∑(n=1→∞)", "Δx / Δt", "∫ f(x)dx", "E = mc²", "sin(α)+cos(β)",
            "lim x→0", "π≈3.1415", "a/b÷c/d", "100%×0.5", "f'(x)=2x", "∞ ≠ 0"]

def _font(sz):
    for name in ["msgothic.ttc", "YuGothM.ttc", "consolab.ttf", "courbd.ttf", "arialbd.ttf"]:
        try: return ImageFont.truetype(name, max(18, sz))
        except Exception: pass
    return ImageFont.load_default()

def draw_matrix_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    mode = rng.randint(0, 2)
    base_col = rng.choice(colors)
    bright_col = tuple(min(255, int(c * 0.45 + 165)) for c in base_col)

    if mode == 0:
        cell = max(32, min(w, h) // 22)
        f = _font(int(cell * 0.9))
        cols, rows = w // cell + 1, h // cell + 1
        for cx in range(cols):
            c_rng = random.Random(rng.randint(1, 99999) + cx * 131)
            speed, tail = c_rng.uniform(0.6, 1.8), c_rng.randint(max(5, rows // 3), max(10, rows))
            head = int((c_rng.randint(0, rows * 2) + (progress * rows * 2.2 * speed if is_anim else 0)) % (rows + tail))
            for ry in range(rows):
                dist = head - ry
                if 0 <= dist < tail:
                    ch = random.Random(int(cx * 97 + ry * 31 + (int(progress * 14) if c_rng.random() > 0.7 else 0))).choice(KATAKANA)
                    col = (*bright_col, 255) if dist == 0 else (*base_col, max(35, int(248 * ((1.0 - dist / tail) ** 1.3))))
                    draw.text((cx * cell, ry * cell), ch, font=f, fill=col)
    elif mode == 1:
        step_x, step_y = max(185, w // 5), max(54, h // 18)
        f = _font(max(24, int(step_y * 0.55)))
        tick = int(progress * 8) if is_anim else 0
        for row, y in enumerate(range(10, h, step_y)):
            shift = int((progress * w * 0.35 * (-1 if row % 2 else 1)) % step_x) if is_anim else 0
            for col_i, x in enumerate(range(-step_x + shift, w + step_x, step_x)):
                r_loc = random.Random(rng.randint(1, 99999) + row * 53 + col_i * 19 + tick)
                draw.text((x, y), r_loc.choice(FORMULAS), font=f, fill=(*rng.choice(colors), r_loc.randint(165, 255)))
    else:
        cell = max(36, min(w, h) // 18)
        f = _font(int(cell * 0.88))
        tick = int(progress * 14) if is_anim else 0
        for ry in range(0, h, cell):
            for cx in range(0, w, cell):
                r_loc = random.Random(rng.randint(1, 99999) + cx * 17 + ry * 43 + tick)
                if r_loc.random() > 0.14: draw.text((cx, ry), r_loc.choice(KATAKANA), font=f, fill=(*rng.choice(colors), r_loc.randint(110, 255)))
    return img

