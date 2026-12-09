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
from matrix_fx import draw_matrix_overlay
from metal_fx import draw_metal_overlay
from mosaic_fx import draw_mosaic_overlay
from rails_fx import draw_rails_overlay
from timer_fx import draw_timer_overlay
from tape_fx import draw_tape_overlay
from cam_fx import draw_cam_screen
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
    "12. МАТРИЦА",
    "13. МЕТАЛЛ",
    "14. МОЗАИКА",
    "15. РЕЛЬСЫ",
    "16. ТАЙМЕР",
    "17. СКОТЧ",
    "18. CAM SCREEN",
    "19. Случайный микс",
    "20. Из моей картинки (Без фона)",
]

def render_single(w, h, cat, seed, colors_rgb, progress=0.5, is_anim=False):
    rng = random.Random(seed)
    colors = list(colors_rgb) or [(255, 255, 255)]
    if cat == 0: return draw_paint_and_spray(w, h, rng, colors, progress, is_anim)
    if cat == 1: return draw_corrugated_cardboard(w, h, rng, rng.choice(colors), progress, is_anim)
    if cat == 2: return draw_crumpled_paper(w, h, rng, rng.choice(colors), progress)
    if cat == 3: return draw_film_frames(w, h, rng, rng.choice(colors), progress)
    if cat == 4: return draw_dust_and_scratches(w, h, rng, rng.choice(colors), progress)
    if cat == 5: return draw_abc_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 6: return draw_antika_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 7: return draw_cassettes_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 8: return draw_glitch_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 9: return draw_wood_overlay(w, h, rng, progress, is_anim)
    if cat == 10: return draw_grid_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 11: return draw_matrix_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 12: return draw_metal_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 13: return draw_mosaic_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 14: return draw_rails_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 15: return draw_timer_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 16: return draw_tape_overlay(w, h, rng, colors, progress, is_anim)
    if cat == 17: return draw_cam_screen(w, h, rng, colors, progress, is_anim)
    if cat == 18:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for idx, c_i in enumerate(rng.sample([0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17], rng.randint(3, 4))):
            img = Image.alpha_composite(img, render_single(w, h, c_i, seed + idx * 137, colors, progress, is_anim))
        return img
    if cat == 19: return render_image_overlay(w, h, seed, progress)
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for idx, cat in enumerate(cat_indices):
        base = Image.alpha_composite(base, render_single(w, h, cat, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
