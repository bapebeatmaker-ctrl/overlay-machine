import math
import random
from PIL import Image, ImageDraw

def _draw_pattern_strip(length, thick, pattern_id, col, mirror_y=False, mirror_x=False):
    tile_w = max(48, int(thick * 1.45))
    tile = Image.new("RGBA", (tile_w, thick), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile, "RGBA")
    lw = max(3, thick // 14)
    m = lw + 2

    if pattern_id == 0:
        # 1. Греческий меандр (эскиз 1)
        pts = [(0, thick - m), (tile_w * 0.25, thick - m), (tile_w * 0.25, m), (tile_w * 0.85, m),
               (tile_w * 0.85, thick * 0.65), (tile_w * 0.48, thick * 0.65), (tile_w * 0.48, thick * 0.38),
               (tile_w * 0.68, thick * 0.38), (tile_w * 0.68, thick - m), (tile_w, thick - m)]
        td.line([(int(x), int(y)) for x, y in pts], fill=col, width=lw, joint="miter")
    elif pattern_id == 1:
        # 2. Античная бегущая волна с завитком (эскиз 2)
        td.arc([-tile_w * 0.2, m, tile_w * 0.9, thick * 1.35], start=185, end=355, fill=col, width=lw)
        td.arc([tile_w * 0.35, thick * 0.28, tile_w * 0.78, thick * 0.72], start=0, end=290, fill=col, width=lw)
        td.line([(0, thick - m), (int(tile_w * 0.22), thick - m)], fill=col, width=lw)
    elif pattern_id == 2:
        # 3. Острые зубцы / волчий зуб (эскиз 3)
        td.line([(0, m), (tile_w, m)], fill=col, width=lw)
        pts = [(0, int(thick * 0.35)), (int(tile_w * 0.25), int(thick * 0.35)),
               (int(tile_w * 0.5), thick - m), (int(tile_w * 0.75), int(thick * 0.35)), (tile_w, int(thick * 0.35))]
        td.line(pts, fill=col, width=lw)
    elif pattern_id == 3:
        # 4. Крепостные зубцы / дентикулы (эскиз 4)
        td.line([(0, thick - m), (tile_w, thick - m)], fill=col, width=lw)
        pts = [(0, int(thick * 0.62)), (int(tile_w * 0.25), int(thick * 0.62)), (int(tile_w * 0.25), m),
               (int(tile_w * 0.75), m), (int(tile_w * 0.75), int(thick * 0.62)), (tile_w, int(thick * 0.62))]
        td.line(pts, fill=col, width=lw)
    elif pattern_id == 4:
        # 5. Ромбовидная решётка с закрашенными треугольниками (эскиз 5)
        td.line([(0, m), (tile_w, m)], fill=col, width=lw)
        td.line([(0, thick - m), (tile_w, thick - m)], fill=col, width=lw)
        td.polygon([(0, m), (tile_w // 2, m), (tile_w // 4, thick // 2)], fill=col)
        td.polygon([(tile_w // 2, thick - m), (tile_w, thick - m), (tile_w * 3 // 4, thick // 2)], fill=col)
        td.line([(0, thick - m), (tile_w // 2, m), (tile_w, thick - m)], fill=col, width=lw)
        td.line([(0, m), (tile_w // 2, thick - m), (tile_w, m)], fill=col, width=lw)
    elif pattern_id == 5:
        # 6. Двойной египетский зигзаг-молния
        for off in (0, int(thick * 0.24)):
            pts = [(0, thick - m - off), (tile_w // 2, m + int(thick * 0.24) - off), (tile_w, thick - m - off)]
            td.line(pts, fill=col, width=lw)
    elif pattern_id == 6:
        # 7. Ступенчатая пирамидальная лента
        pts = [(0, thick - m), (tile_w * 0.2, thick - m), (tile_w * 0.2, thick * 0.55), (tile_w * 0.4, thick * 0.55),
               (tile_w * 0.4, m), (tile_w * 0.6, m), (tile_w * 0.6, thick * 0.55), (tile_w * 0.8, thick * 0.55),
               (tile_w * 0.8, thick - m), (tile_w, thick - m)]
        td.line([(int(x), int(y)) for x, y in pts], fill=col, width=lw)
    else:
        # 8. Греческая геометрическая цепь звеньев
        td.rectangle([m, m, int(tile_w * 0.65), thick - m], outline=col, width=lw)
        td.rectangle([int(tile_w * 0.35), int(thick * 0.26), tile_w - m, int(thick * 0.74)], outline=col, width=lw)

    if mirror_x: tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if mirror_y: tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    strip = Image.new("RGBA", (length + tile_w * 2, thick), (0, 0, 0, 0))
    for x in range(0, length + tile_w * 2, tile_w):
        strip.alpha_composite(tile, (x, 0))
    return strip, tile_w

def draw_antika_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layout = rng.randint(0, 3)
    thick = max(44, int(min(w, h) * rng.uniform(0.065, 0.11)))
    p = progress if is_anim else 0.25

    def place_horiz(y_pos, pat_id, dir_sign, my=False, mx=False):
        st, tw = _draw_pattern_strip(w, thick, pat_id, rng.choice(colors) + (255,), my, mx)
        shift = int((p * tw * 4.0 * dir_sign) % tw) - tw
        img.alpha_composite(st, (shift, int(y_pos)))

    def place_vert(x_pos, pat_id, dir_sign, my=False, mx=False):
        st, tw = _draw_pattern_strip(h, thick, pat_id, rng.choice(colors) + (255,), my, mx)
        st = st.rotate(90, expand=True)
        shift = int((p * tw * 4.0 * dir_sign) % tw) - tw
        img.alpha_composite(st, (int(x_pos), shift))

    p1, p2 = rng.randint(0, 7), rng.randint(0, 7)
    same_pat = rng.random() > 0.35
    if same_pat: p2 = p1

    if layout == 0:
        # Полная живая рамка по всем 4 сторонам кадра (строго по горизонтали и вертикали)
        place_horiz(14, p1, 1, my=False)
        place_horiz(h - thick - 14, p1, -1, my=True)
        place_vert(14, p2, -1, my=False)
        place_vert(w - thick - 14, p2, 1, my=True)
    elif layout == 1:
        # Двойная горизонтальная лента (сверху и снизу)
        place_horiz(int(h * 0.06), p1, 1, my=False)
        place_horiz(int(h * 0.94) - thick, p2, -1, my=True)
    elif layout == 2:
        # Двойная вертикальная лента (слева и справа)
        place_vert(int(w * 0.05), p1, 1, my=False)
        place_vert(int(w * 0.95) - thick, p2, -1, my=True)
    else:
        # Одиночная полоса в случайной позиции (сверху, в центре или снизу / сбоку)
        if rng.random() > 0.45:
            place_horiz(rng.choice([int(h * 0.12), (h - thick) // 2, int(h * 0.84) - thick]), p1, rng.choice([-1, 1]), my=rng.random() > 0.5)
        else:
            place_vert(rng.choice([int(w * 0.1), (w - thick) // 2, int(w * 0.86) - thick]), p1, rng.choice([-1, 1]), my=rng.random() > 0.5)
    return img
