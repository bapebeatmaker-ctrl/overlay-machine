import random
from PIL import Image
from textures import draw_corrugated_cardboard, draw_crumpled_paper, draw_film_frames, draw_dust_and_scratches
from paint_fx import draw_paint_and_spray
from abc_fx import draw_abc_overlay
from antika_fx import draw_antika_overlay
from cassette_fx import draw_cassettes_overlay
from glitch_fx import draw_glitch_overlay
from wood_fx import draw_wood_overlay
from grid_fx import draw_grid_overlay
from img_overlay import render_image_overlay

CATEGORIES = [
    "1. АРТ (Маркеры, кисти, валики, аэрозоль)",
    "2. Картон (12 фактур и разные формы)",
    "3. Мятая бумага (Stop-Motion Фон)",
    "4. Плёнка и кадры",
    "5. Пыль и царапины (Киноплёнка)",
    "6. ABC",
    "7. АНТИКА",
    "8. VHS",
    "9. Глитч и помехи",
    "10. КОРА ДЕРЕВА",
    "11. РЕШЁТКА",
    "12. Случайный микс",
    "13. Из моей картинки (Без фона)",
]

def render_single(w, h, cat, seed, colors_rgb, progress=0.5, is_anim=False):
    rng = random.Random(seed)
    colors = list(colors_rgb) or [(255, 255, 255)]
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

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
        img = draw_glitch_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 9:
        img = draw_wood_overlay(w, h, rng)
    elif cat == 10:
        img = draw_grid_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 11:
        for idx, c_i in enumerate(rng.sample([0, 1, 3, 4, 5, 6, 7, 8, 9, 10], rng.randint(3, 4))):
            img = Image.alpha_composite(img, render_single(w, h, c_i, seed + idx * 137, colors, progress, is_anim))
    elif cat == 12:
        img = render_image_overlay(w, h, seed, progress)
    return img

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
