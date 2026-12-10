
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


def _draw_pattern_strip(length, thick, pattern_id, color,
                        mirror_y=False, mirror_x=False):

    tile_w = max(48, int(thick * 1.45))
    tile = Image.new(
        "RGBA", (tile_w, thick), (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(tile, "RGBA")

    base = tuple(color[:3])
    dark = _shade(base, 0.43)
    mid = _shade(base, 0.78)
    bright = _light(base, 55)

    lw = max(2, thick // 17)
    m = lw + 3

    # Подложка орнаментальной ленты.
    d.rectangle(
        (0, 0, tile_w - 1, thick - 1),
        fill=(*_shade(base, 0.55), 235)
    )

    d.rectangle(
        (m, m, tile_w - m, thick - m),
        fill=(*_shade(base, 0.83), 235),
        outline=(*bright, 230),
        width=max(1, lw // 2)
    )

    # Восемь видов орнамента.
    if pattern_id == 0:
        # Греческий меандр.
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

    elif pattern_id == 1:
        # Волны и завитки.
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
        d.line(
            (0, thick-m, int(tile_w*.22), thick-m),
            fill=(*bright, 255),
            width=lw
        )

    elif pattern_id == 2:
        # Зубцы.
        d.line(
            (0, m, tile_w, m),
            fill=(*bright, 255),
            width=lw
        )
        pts = [
            (0, int(thick*.35)),
            (int(tile_w*.25), int(thick*.35)),
            (tile_w//2, thick-m),
            (int(tile_w*.75), int(thick*.35)),
            (tile_w, int(thick*.35))
        ]
        d.line(
            pts,
            fill=(*bright, 255),
            width=lw
        )

    elif pattern_id == 3:
        # Ступенчатые зубцы.
        d.line(
            (0, thick-m, tile_w, thick-m),
            fill=(*bright, 255),
            width=lw
        )
        pts = [
            (0, int(thick*.62)),
            (int(tile_w*.25), int(thick*.62)),
            (int(tile_w*.25), m),
            (int(tile_w*.75), m),
            (int(tile_w*.75), int(thick*.62)),
            (tile_w, int(thick*.62))
        ]
        d.line(
            pts,
            fill=(*bright, 255),
            width=lw
        )

    elif pattern_id == 4:
        # Ромбовидная решётка.
        d.line(
            (0, m, tile_w, m),
            fill=(*bright, 255),
            width=lw
        )
        d.line(
            (0, thick-m, tile_w, thick-m),
            fill=(*bright, 255),
            width=lw
        )
        d.polygon(
            [
                (0, m),
                (tile_w//2, m),
                (tile_w//4, thick//2)
            ],
            fill=(*mid, 255)
        )
        d.polygon(
            [
                (tile_w//2, thick-m),
                (tile_w, thick-m),
                (tile_w*3//4, thick//2)
            ],
            fill=(*mid, 255)
        )
        d.line(
            [
                (0, thick-m),
                (tile_w//2, m),
                (tile_w, thick-m)
            ],
            fill=(*bright, 255),
            width=lw
        )
        d.line(
            [
                (0, m),
                (tile_w//2, thick-m),
                (tile_w, m)
            ],
            fill=(*bright, 255),
            width=lw
        )

    elif pattern_id == 5:
        # Двойная молния.
        for off in (0, int(thick*.24)):
            pts = [
                (0, thick-m-off),
                (tile_w//2, m+int(thick*.24)-off),
                (tile_w, thick-m-off)
            ]
            d.line(
                pts,
                fill=(*bright, 255),
                width=lw
            )

    elif pattern_id == 6:
        # Пирамидальная ступенчатая лента.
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
        d.line(
            pts,
            fill=(*bright, 255),
            width=lw
        )

    else:
        # Геометрическая цепь.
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

    # Объёмная тень под линиями орнамента.
    shadow = Image.new(
        "RGBA", tile.size, (0, 0, 0, 0)
    )
    shadow_draw = ImageDraw.Draw(shadow)

    alpha = tile.getchannel("A")
    shadow_draw.bitmap(
        (2, 3),
        alpha,
        fill=(0, 0, 0, 100)
    )

    # Микрорельеф и сколы.
    td = ImageDraw.Draw(tile, "RGBA")

    for _ in range(max(15, thick//2)):
        x = random.randint(0, tile_w-1)
        y = random.randint(0, thick-1)

        if random.random() < 0.5:
            c = (*bright, random.randint(20, 80))
        else:
            c = (*dark, random.randint(25, 100))

        td.point((x, y), fill=c)

    # Верхний и нижний металлический блик.
    td.line(
        (0, 1, tile_w, 1),
        fill=(*bright, 130),
        width=1
    )
    td.line(
        (0, thick-2, tile_w, thick-2),
        fill=(*dark, 180),
        width=max(1, lw//2)
    )

    if mirror_x:
        tile = tile.transpose(
            Image.Transpose.FLIP_LEFT_RIGHT
        )

    if mirror_y:
        tile = tile.transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )

    strip = Image.new(
        "RGBA",
        (length + tile_w*2, thick),
        (0, 0, 0, 0)
    )

    for x in range(0, length + tile_w*2, tile_w):
        strip.alpha_composite(tile, (x, 0))

    return strip, tile_w


def _place_strip(img, strip, x, y):
    # Мягкая тень.
    alpha = strip.getchannel("A")
    shadow = Image.new(
        "RGBA", strip.size, (0, 0, 0, 0)
    )
    shadow.putalpha(
        alpha.point(lambda a: int(a*.48))
    )
    shadow = shadow.filter(
        ImageFilter.GaussianBlur(4)
    )

    img.alpha_composite(shadow, (x+4, y+5))
    img.alpha_composite(strip, (x, y))


def draw_antika_overlay(w, h, rng, colors,
                        progress=0.5, is_anim=False):

    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA", (w, h), (0, 0, 0, 0)
    )

    if not colors:
        colors = [(190, 160, 105)]

    # Фиксируем орнамент на всю анимацию.
    local_rng = random.Random(
        rng.randint(1, 999999)
    )

    layout = local_rng.randint(0, 3)

    # Более тонкие полосы, чтобы не перекрывать видео.
    thick = max(
        28,
        int(min(w, h) * local_rng.uniform(0.035, 0.065))
    )

    p = max(0.0, min(1.0, float(progress)))

    if not is_anim:
        p = 0.25

    color1 = tuple(local_rng.choice(colors)[:3])
    color2 = tuple(local_rng.choice(colors)[:3])

    pattern1 = local_rng.randint(0, 7)
    pattern2 = (
        pattern1 if local_rng.random() > 0.35
        else local_rng.randint(0, 7)
    )

    def place_horiz(y_pos, pat_id, direction, mirror=False):
        strip, tile_w = _draw_pattern_strip(
            w, thick, pat_id, color1,
            mirror_y=mirror
        )

        shift = int(
            (p * tile_w * 4 * direction) % tile_w
        ) - tile_w

        _place_strip(
            img, strip, shift, int(y_pos)
        )

    def place_vert(x_pos, pat_id, direction, mirror=False):
        strip, tile_w = _draw_pattern_strip(
            h, thick, pat_id, color2,
            mirror_y=mirror
        )

        strip = strip.rotate(
            90,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        shift = int(
            (p * tile_w * 4 * direction) % tile_w
        ) - tile_w

        _place_strip(
            img, strip, int(x_pos), shift
        )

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

    else:
        # Одна самостоятельная орнаментальная полоса.
        if local_rng.random() > 0.45:
            y = local_rng.choice([
                int(h*.10),
                (h-thick)//2,
                int(h*.86)-thick
            ])
            place_horiz(
                y, pattern1,
                local_rng.choice([-1, 1]),
                local_rng.random() > 0.5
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
                local_rng.random() > 0.5
            )

    return img
