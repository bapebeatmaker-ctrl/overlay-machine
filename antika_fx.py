
import math
import random
from PIL import Image, ImageDraw, ImageFilter


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color[:3]
    )


def _light(color, amount):
    return tuple(
        max(0, min(255, int(v + amount)))
        for v in color[:3]
    )


def _paste_clipped(base, layer, xy):
    x, y = map(int, xy)

    left = max(0, x)
    top = max(0, y)
    right = min(base.width, x + layer.width)
    bottom = min(base.height, y + layer.height)

    if right <= left or bottom <= top:
        return

    crop = layer.crop((
        left - x,
        top - y,
        right - x,
        bottom - y
    ))

    base.alpha_composite(crop, (left, top))


def _draw_pattern_strip(length, thick, pattern_id, color, rng,
                        mirror_y=False, mirror_x=False):

    tile_w = max(48, int(thick * 1.45))
    tile = Image.new("RGBA", (tile_w, thick), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile, "RGBA")

    base = tuple(color[:3])
    dark = _shade(base, 0.38)
    mid = _shade(base, 0.76)
    bright = _light(base, 65)

    lw = max(2, thick // 17)
    m = lw + 3

    d.rectangle(
        (0, 0, tile_w-1, thick-1),
        fill=(*_shade(base, 0.48), 255)
    )

    d.rectangle(
        (m, m, tile_w-m, thick-m),
        fill=(*_shade(base, 0.78), 255),
        outline=(*bright, 245),
        width=max(1, lw//2)
    )

    # 0. Греческий меандр.
    if pattern_id == 0:
        pts = [
            (0, thick-m),
            (tile_w*.25, thick-m),
            (tile_w*.25, m),
            (tile_w*.85, m),
            (tile_w*.85, thick*.65),
            (tile_w*.48, thick*.65),
            (tile_w*.48, thick*.38),
            (tile_w*.68, thick*.38),
            (tile_w*.68, thick-m),
            (tile_w, thick-m)
        ]
        d.line(
            [(int(x), int(y)) for x, y in pts],
            fill=(*bright, 255),
            width=lw,
            joint="curve"
        )

    # 1. Волны и завитки.
    elif pattern_id == 1:
        d.arc(
            [-tile_w*.2, m, tile_w*.9, thick*1.35],
            185, 355,
            fill=(*bright, 255),
            width=lw
        )
        d.arc(
            [tile_w*.35, thick*.28,
             tile_w*.78, thick*.72],
            0, 290,
            fill=(*bright, 255),
            width=lw
        )
        d.arc(
            [tile_w*.55, thick*.1,
             tile_w*1.1, thick*.9],
            180, 350,
            fill=(*mid, 255),
            width=max(1, lw//2)
        )

    # 2. Зубчатый орнамент.
    elif pattern_id == 2:
        pts = [
            (0, int(thick*.35)),
            (int(tile_w*.25), int(thick*.35)),
            (tile_w//2, thick-m),
            (int(tile_w*.75), int(thick*.35)),
            (tile_w, int(thick*.35))
        ]
        d.line(pts, fill=(*bright, 255), width=lw)
        d.line(
            (0, m, tile_w, m),
            fill=(*bright, 255),
            width=lw
        )

    # 3. Ступенчатый орнамент.
    elif pattern_id == 3:
        pts = [
            (0, int(thick*.62)),
            (int(tile_w*.25), int(thick*.62)),
            (int(tile_w*.25), m),
            (int(tile_w*.75), m),
            (int(tile_w*.75), int(thick*.62)),
            (tile_w, int(thick*.62))
        ]
        d.line(pts, fill=(*bright, 255), width=lw)
        d.line(
            (0, thick-m, tile_w, thick-m),
            fill=(*dark, 255),
            width=lw
        )

    # 4. Ромбовидная решётка.
    elif pattern_id == 4:
        for x in range(-tile_w, tile_w*2, tile_w//2):
            d.line(
                (x, m, x+tile_w//2, thick-m),
                fill=(*bright, 255),
                width=lw
            )
            d.line(
                (x, thick-m, x+tile_w//2, m),
                fill=(*mid, 255),
                width=lw
            )

    # 5. Двойная молния.
    elif pattern_id == 5:
        for off in (0, int(thick*.24)):
            pts = [
                (0, thick-m-off),
                (tile_w//2, m+int(thick*.24)-off),
                (tile_w, thick-m-off)
            ]
            d.line(pts, fill=(*bright, 255), width=lw)

    # 6. Пирамидальная ступенчатая лента.
    elif pattern_id == 6:
        pts = [
            (0, thick-m),
            (int(tile_w*.2), thick-m),
            (int(tile_w*.2), int(thick*.55)),
            (int(tile_w*.4), int(thick*.55)),
            (int(tile_w*.4), m),
            (int(tile_w*.6), m),
            (int(tile_w*.6), int(thick*.55)),
            (int(tile_w*.8), int(thick*.55)),
            (int(tile_w*.8), thick-m),
            (tile_w, thick-m)
        ]
        d.line(pts, fill=(*bright, 255), width=lw)

    # 7. Геометрическая цепь.
    else:
        d.rectangle(
            [m, m, int(tile_w*.65), thick-m],
            outline=(*bright, 255),
            width=lw
        )
        d.rectangle(
            [
                int(tile_w*.35),
                int(thick*.26),
                tile_w-m,
                int(thick*.74)
            ],
            outline=(*bright, 255),
            width=lw
        )
        d.ellipse(
            (
                tile_w*.35, thick*.25,
                tile_w*.65, thick*.75
            ),
            outline=(*mid, 255),
            width=lw
        )

    # Тёмные углубления под рельефными линиями.
    relief = Image.new("RGBA", tile.size, (0, 0, 0, 0))
    relief_draw = ImageDraw.Draw(relief)
    relief_draw.line(
        (0, thick-2, tile_w, thick-2),
        fill=(0, 0, 0, 115),
        width=max(2, lw)
    )
    tile.alpha_composite(relief)

    # Верхние металлические блики.
    d = ImageDraw.Draw(tile, "RGBA")
    d.line(
        (0, 1, tile_w, 1),
        fill=(*bright, 150),
        width=1
    )

    # Микрорельеф, царапины и потёртости.
    for _ in range(max(20, thick//2)):
        x = rng.randint(0, tile_w-1)
        y = rng.randint(0, thick-1)

        if rng.random() < 0.5:
            c = (*bright, rng.randint(20, 85))
        else:
            c = (*dark, rng.randint(25, 115))

        d.point((x, y), fill=c)

    for _ in range(max(3, thick//12)):
        x = rng.randint(0, tile_w-1)
        y = rng.randint(2, thick-3)
        d.line(
            (x, y, min(tile_w-1, x+rng.randint(2, 9)), y-1),
            fill=(*bright, rng.randint(35, 100)),
            width=1
        )

    if mirror_x:
        tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    if mirror_y:
        tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    strip = Image.new(
        "RGBA",
        (length + tile_w*2, thick),
        (0, 0, 0, 0)
    )

    for x in range(0, length + tile_w*2, tile_w):
        strip.alpha_composite(tile, (x, 0))

    return strip, tile_w


def _place_strip(img, strip, x, y, blur=4):
    alpha = strip.getchannel("A")

    shadow = Image.new(
        "RGBA", strip.size, (0, 0, 0, 0)
    )
    shadow.putalpha(
        alpha.point(lambda a: int(a*.52))
    )
    shadow = shadow.filter(
        ImageFilter.GaussianBlur(max(2, blur))
    )

    _paste_clipped(img, shadow, (x+5, y+6))
    _paste_clipped(img, strip, (x, y))


def draw_antika_overlay(w, h, rng, colors,
                        progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA", (w, h), (0, 0, 0, 0)
    )

    palette = []

    for color in colors or []:
        try:
            palette.append(tuple(
                max(0, min(255, int(v)))
                for v in color[:3]
            ))
        except (TypeError, ValueError):
            pass

    if not palette:
        palette = [(190, 160, 105)]

    # Все элементы композиции фиксируются одним seed.
    local_rng = random.Random(rng.randint(1, 999999))

    layout = local_rng.randint(0, 5)

    thick = max(
        28,
        int(min(w, h)*local_rng.uniform(.035, .065))
    )

    color1 = local_rng.choice(palette)
    color2 = local_rng.choice(palette)

    pattern1 = local_rng.randint(0, 7)
    pattern2 = local_rng.randint(0, 7)

    # Скорость движения орнамента.
    p = max(0.0, min(1.0, float(progress)))
    movement = p if is_anim else 0.0

    def place_horiz(y_pos, pat_id, direction, mirror=False):
        strip, tile_w = _draw_pattern_strip(
            w, thick, pat_id, color1,
            local_rng,
            mirror_y=mirror
        )

        shift = int(
            (movement*tile_w*2*direction) % tile_w
        ) - tile_w

        _place_strip(img, strip, shift, int(y_pos))

    def place_vert(x_pos, pat_id, direction, mirror=False):
        strip, tile_w = _draw_pattern_strip(
            h, thick, pat_id, color2,
            local_rng,
            mirror_y=mirror
        )

        strip = strip.rotate(
            90,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        shift = int(
            (movement*tile_w*2*direction) % tile_w
        ) - tile_w

        _place_strip(img, strip, int(x_pos), shift)

    if layout == 0:
        # Полная античная рамка.
        place_horiz(8, pattern1, 1)
        place_horiz(h-thick-8, pattern1, -1, True)
        place_vert(8, pattern2, -1)
        place_vert(w-thick-8, pattern2, 1, True)

    elif layout == 1:
        # Верхняя и нижняя ленты.
        place_horiz(int(h*.045), pattern1, 1)
        place_horiz(int(h*.955)-thick, pattern2, -1, True)

    elif layout == 2:
        # Левая и правая ленты.
        place_vert(int(w*.045), pattern1, 1)
        place_vert(int(w*.955)-thick, pattern2, -1, True)

    elif layout == 3:
        # Только верхний декоративный элемент.
        place_horiz(
            int(h*.08),
            pattern1,
            1
        )

    elif layout == 4:
        # Только нижний декоративный элемент.
        place_horiz(
            int(h*.88)-thick,
            pattern2,
            -1,
            True
        )

    else:
        # Одна самостоятельная орнаментальная полоса.
        if local_rng.random() > .45:
            y = local_rng.choice([
                int(h*.10),
                (h-thick)//2,
                int(h*.86)-thick
            ])
            place_horiz(
                y, pattern1,
                local_rng.choice([-1, 1]),
                local_rng.random() > .5
            )
        else:
            x = local_rng.choice([
                int(w*.10),
                (w-thick)//2,
                int(w*.86)-thick
            ])
            place_vert(
                x, pattern1,
                local_rng.choice([-1, 1]),
                local_rng.random() > .5
            )

    return img
