import random
from PIL import Image, ImageDraw, ImageFont

STREET_FONTS = ["impact.ttf", "arialbd.ttf", "ariblk.ttf", "consolab.ttf", "courbd.ttf", "seguibl.ttf"]
WORDS = ["RAW", "CUT", "NOISE", "BEAT", "TAPE", "REC", "STOP", "PLAY", "BOOM", "KICK", "BASS", "LOOP",
         "VIBE", "DROP", "HARD", "DARK", "WAVE", "ZONE", "LIVE", "REAL", "1999", "2026", "404", "808"]
CHARS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#&%$?!@+*/=")

def _font(sz, rng):
    for name in rng.sample(STREET_FONTS, len(STREET_FONTS)):
        try: return ImageFont.truetype(name, max(24, sz))
        except Exception: pass
    return ImageFont.load_default()

def draw_abc_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    step_seed = int(rng.randint(1, 99999) + (int(progress * 9.0) * 3571 if is_anim else 0))
    r = random.Random(step_seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mode = r.randint(0, 3)  # 0=крупные трафаретные буквы, 1=вырезки слов/тегов, 2=вертикальный столб, 3=плотный разброс
    count = r.randint(5, 11) if mode in (0, 1) else r.randint(14, 26)

    for i in range(count):
        col = r.choice(colors)
        txt = r.choice(WORDS) if (mode == 1 or (mode == 3 and r.random() > 0.55)) else r.choice(CHARS)
        sz = r.randint(max(58, min(w, h) // 11), max(145, min(w, h) // 4)) if len(txt) <= 2 else r.randint(max(44, min(w, h) // 15), max(105, min(w, h) // 6))
        f = _font(sz, r)
        bb = ImageDraw.Draw(img).textbbox((0, 0), txt, font=f)
        tw, th = max(20, bb[2] - bb[0] + 28), max(20, bb[3] - bb[1] + 24)
        tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile, "RGBA")

        # Уличный стиль: трафаретная плашка (ransom cutout) или жёсткий контур с тенью
        if r.random() > 0.45:
            bg_c = (15, 17, 20, 240) if sum(col) > 380 else (242, 242, 238, 240)
            td.rectangle([2, 2, tw - 3, th - 3], fill=bg_c, outline=(*col, 255), width=3)
            td.text((14 - bb[0], 10 - bb[1]), txt, font=f, fill=(*col, 255))
        else:
            td.text((18 - bb[0], 14 - bb[1]), txt, font=f, fill=(12, 14, 18, 225))
            td.text((14 - bb[0], 10 - bb[1]), txt, font=f, fill=(*col, 255))

        ang = r.choice([0, 0, -90, 90, r.randint(-28, 28)])
        rot = tile.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
        if mode == 2:
            cx = int(w * (0.18 if i % 2 == 0 else 0.82)) + r.randint(-30, 30)
            cy = int((h / max(1, count)) * i + 40)
        else:
            cx = r.randint(int(w * 0.08), int(w * 0.92))
            cy = r.randint(int(h * 0.08), int(h * 0.92))
        img.alpha_composite(rot, (int(cx - rot.width // 2), int(cy - rot.height // 2)))
    return img
