import random
from PIL import Image, ImageDraw
from textures import draw_corrugated_cardboard, draw_crumpled_paper, draw_film_frames, draw_dust_and_scratches
from paint_fx import draw_paint_and_spray
from abc_fx import draw_abc_overlay
from antika_fx import draw_antika_overlay
from cassette_fx import draw_cassettes_overlay
from img_overlay import render_image_overlay

CATEGORIES = [
    "1. АРТ (Маркеры, кисти, валики, аэрозоль)",
    "2. Картон (12 фактур и разные формы)",
    "3. Мятая бумага (Stop-Motion Фон)",
    "4. Плёнка и кадры",
    "5. Пыль и царапины (Киноплёнка)",
    "6. ABC",
    "7. АНТИКА",
    "8. VHS & КАССЕТЫ",
    "9. Глитч и помехи",
    "10. Случайный микс",
    "11. Из моей картинки (Без фона)",
]

def _col(rng, colors):
    return rng.choice(colors) + (255,)

def render_single(w, h, cat, seed, colors_rgb, progress=0.5, is_anim=False):
    rng = random.Random(seed)
    colors = list(colors_rgb) or [(255, 255, 255)]
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    if cat == 0:
        img = draw_paint_and_spray(w, h, rng, colors, progress, is_anim)
    elif cat == 1:
        img = draw_corrugated_cardboard(w, h, rng, rng.choice(colors))
    elif cat == 2:
        img = draw_crumpled_paper(w, h, rng, rng.choice(colors), progress)
    elif cat == 3:
        img = draw_film_frames(w, h, rng, rng.choice(colors), progress)
    elif cat == 4:
        img = draw_dust_and_scratches(w, h, rng, rng.choice(colors), progress)
    elif cat == 5:
        img = draw_abc_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 6:
        img = draw_antika_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 7:
        img = draw_cassettes_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 8:
        for _ in range(rng.randint(12, 28)):
            bw, bh = rng.randint(20, w // 4), rng.randint(4, max(8, h // 20))
            x, y = rng.randint(0, max(1, w - bw)), rng.randint(0, max(1, h - bh))
            draw.rectangle([x, y, x + bw, y + bh], fill=_col(rng, colors))
    elif cat == 9:
        for idx, c_i in enumerate(rng.sample([0, 1, 3, 4, 5, 6, 7, 8], rng.randint(3, 4))):
            img = Image.alpha_composite(img, render_single(w, h, c_i, seed + idx * 137, colors, progress, is_anim))
    elif cat == 10:
        img = render_image_overlay(w, h, seed, progress)
    return img

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
