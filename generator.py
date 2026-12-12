from textures import draw_corrugated_cardboard, draw_film_frames, draw_dust_and_scratches
from paper_fx import draw_crumpled_paper
import random
from PIL import Image
from textures import draw_corrugated_cardboard, draw_film_frames, draw_dust_and_scratches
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

def _transparent(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))

def _normalize_colors(colors_rgb):
    colors = []
    for color in colors_rgb or []:
        if not isinstance(color, (tuple, list)) or len(color) < 3: continue
        try: colors.append(tuple(max(0, min(255, int(v))) for v in color[:3]))
        except (TypeError, ValueError): continue
    return colors or [(255, 255, 255)]

def render_single(w, h, cat, seed, colors_rgb, progress=0.5, is_anim=False):
    rng = random.Random(seed)
    colors = _normalize_colors(colors_rgb)

    if cat == 0: result = draw_paint_and_spray(w, h, rng, colors, progress, is_anim)
    elif cat == 1: result = draw_corrugated_cardboard(w, h, rng, rng.choice(colors), progress, is_anim)
    elif cat == 2: result = draw_crumpled_paper(w, h, rng, rng.choice(colors), progress)
    elif cat == 3: result = draw_film_frames(w, h, rng, rng.choice(colors), progress)
    elif cat == 4: result = draw_dust_and_scratches(w, h, rng, rng.choice(colors), progress)
    elif cat == 5: result = draw_abc_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 6: result = draw_antika_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 7: result = draw_cassettes_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 8: result = draw_glitch_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 9: result = draw_wood_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 10: result = draw_grid_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 11: result = draw_matrix_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 12: result = draw_metal_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 13: result = draw_mosaic_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 14: result = draw_rails_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 15: result = draw_timer_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 16: result = draw_tape_overlay(w, h, rng, colors, progress, is_anim)
    elif cat == 17: result = draw_cam_screen(w, h, rng, colors, progress, is_anim)
    elif cat == 18:
        selected = rng.sample(list(range(18)), rng.randint(3, 4))
        # Бумага — нижний фон, остальные эффекты должны оставаться поверх неё.
        selected.sort(key=lambda value: 0 if value == 2 else 1)
        result = _transparent(w, h)
        for idx, c_idx in enumerate(selected):
            layer = render_single(w, h, c_idx, seed + idx * 137, colors, progress, is_anim)
            if layer.mode != "RGBA": layer = layer.convert("RGBA")
            result = Image.alpha_composite(result, layer)
    elif cat == 19: result = render_image_overlay(w, h, seed, progress, colors)
    else: result = _transparent(w, h)

    if not isinstance(result, Image.Image): raise TypeError(f"Слот {cat + 1}: ожидался PIL.Image")
    if result.size != (w, h): result = result.resize((w, h), Image.Resampling.LANCZOS)
    if result.mode != "RGBA": result = result.convert("RGBA")
    return result

def compose_frame(w, h, cat_indices, seed, colors_rgb, progress=0.5, is_anim=False):
    base = _transparent(w, h)
    if not cat_indices: return base
    # Полноэкранная бумага всегда рисуется первой как фон, а не поверх оверлеев.
    ordered_categories = sorted(
        (cat for cat in cat_indices if isinstance(cat, int) and 0 <= cat < len(CATEGORIES)),
        key=lambda value: 0 if value == 2 else 1
    )
    for idx, cat in enumerate(ordered_categories):
        base = Image.alpha_composite(base, render_single(w, h, cat, seed + idx * 53, colors_rgb, progress, is_anim))
    return base
