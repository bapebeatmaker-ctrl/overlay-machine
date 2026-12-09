import os
import random
from PIL import Image, ImageDraw, ImageFont

EN_WORDS = [
    "the", "a", "an", "be", "have", "do", "go", "get", "make", "know", "think", "see",
    "want", "take", "come", "use", "give", "find", "tell", "ask", "work", "call", "try",
    "leave", "feel", "put", "mean", "keep", "let", "begin", "seem", "help", "talk", "turn",
    "start", "play", "move", "live", "believe", "hold", "bring", "happen", "must", "should",
    "will", "can", "may", "Hello", "Hi", "Good morning", "How are you?", "I'm fine, thanks",
    "Nice to meet you", "Thank you", "You're welcome", "Sorry", "Excuse me", "What's your name?",
    "Where are you from?", "Do you speak English?", "What time is it?", "Where is...?",
    "How much is this?", "Can you help me?", "I'd like...", "The bill, please", "I'm lost",
    "How do I get to...?", "Yes", "No", "Sure", "I don't understand", "Could you repeat that?",
    "Really?", "Sounds good", "I'm not sure", "STOP", "WAY", "ME", "YES"
]
CHARS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789?!,.#*@&%$+=/")

def _get_fonts():
    w_dir = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
    names = ["impact.ttf", "arialbd.ttf", "arial.ttf", "georgiaz.ttf", "georgia.ttf",
             "timesbd.ttf", "times.ttf", "comicbd.ttf", "trebucbd.ttf", "courbd.ttf", "verdanab.ttf"]
    pool = [os.path.join(w_dir, f) for f in names if os.path.exists(os.path.join(w_dir, f))]
    return pool

def _load_f(pool, rng, size):
    if pool:
        try: return ImageFont.truetype(rng.choice(pool), max(14, size))
        except Exception: pass
    return ImageFont.load_default()

def _draw_multifont_word(word, pool, rng, base_sz, col):
    tiles = []
    for ch in word:
        f = _load_f(pool, rng, int(base_sz * rng.uniform(0.85, 1.22)))
        tmp = Image.new("RGBA", (base_sz * 2, base_sz * 2), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp, "RGBA")
        bb = td.textbbox((0, 0), ch, font=f)
        tw, th = max(8, bb[2] - bb[0] + 8), max(12, bb[3] - bb[1] + 8)
        glyph = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(glyph, "RGBA").text((4 - bb[0], 4 - bb[1]), ch, font=f, fill=col)
        glyph = glyph.rotate(rng.uniform(-8, 8), expand=True, resample=Image.Resampling.BICUBIC)
        tiles.append(glyph)
    tot_w = sum(t.width + 2 for t in tiles)
    max_h = max((t.height for t in tiles), default=base_sz) + 10
    res = Image.new("RGBA", (max(10, tot_w), max(10, max_h)), (0, 0, 0, 0))
    cx = 0
    for t in tiles:
        res.alpha_composite(t, (cx, (max_h - t.height) // 2 + rng.randint(-4, 4)))
        cx += t.width + 2
    return res

def draw_abc_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    step_seed = int(rng.randint(1, 99999) + (int(progress * 6) * 1013 if is_anim else 0))
    r = random.Random(step_seed)
    pool = _get_fonts()
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mode = r.randint(0, 3)

    if mode == 0:
        # 1. Случайные буквы, цифры и символы разными шрифтами по всему экрану
        for _ in range(r.randint(8, 20)):
            ch = r.choice(CHARS)
            sz = r.randint(max(28, min(w, h) // 16), max(75, min(w, h) // 5))
            f = _load_f(pool, r, sz)
            blk = Image.new("RGBA", (sz * 2, sz * 2), (0, 0, 0, 0))
            ImageDraw.Draw(blk, "RGBA").text((sz // 3, sz // 3), ch, font=f, fill=r.choice(colors) + (255,))
            rot = blk.rotate(r.uniform(-35, 35), expand=True, resample=Image.Resampling.BICUBIC)
            img.alpha_composite(rot, (r.randint(-rot.width // 4, max(1, w - rot.width // 2)), r.randint(-rot.height // 4, max(1, h - rot.height // 2))))
    elif mode == 1:
        # 2. Мульти-шрифтовые слова (каждая буква слова своим шрифтом)
        for _ in range(r.randint(2, 4)):
            word = r.choice(EN_WORDS)
            sz = r.randint(max(26, min(w, h) // 18), max(54, min(w, h) // 8))
            w_im = _draw_multifont_word(word, pool, r, sz, r.choice(colors) + (255,))
            w_im = w_im.rotate(r.uniform(-14, 14), expand=True, resample=Image.Resampling.BICUBIC)
            img.alpha_composite(w_im, (r.randint(10, max(12, w - w_im.width - 10)), r.randint(10, max(12, h - w_im.height - 10))))
    elif mode == 2:
        # 3. Чередование: слово сверху + цифра/знак снизу
        top_w = _draw_multifont_word(r.choice(EN_WORDS), pool, r, max(32, min(w, h) // 10), r.choice(colors) + (255,))
        bot_c = _draw_multifont_word(r.choice(CHARS) + r.choice(CHARS), pool, r, max(42, min(w, h) // 7), r.choice(colors) + (255,))
        img.alpha_composite(top_w, (max(10, (w - top_w.width) // 2 + r.randint(-w // 8, w // 8)), int(h * r.uniform(0.12, 0.35))))
        img.alpha_composite(bot_c, (max(10, (w - bot_c.width) // 2 + r.randint(-w // 8, w // 8)), int(h * r.uniform(0.55, 0.78))))
    else:
        # 4. Плотный микс слов, цифр и знаков по экрану
        for _ in range(r.randint(4, 8)):
            token = r.choice(EN_WORDS) if r.random() > 0.5 else r.choice(CHARS)
            sz = r.randint(max(22, min(w, h) // 20), max(48, min(w, h) // 9))
            t_im = _draw_multifont_word(token, pool, r, sz, r.choice(colors) + (255,))
            t_im = t_im.rotate(r.choice([-90, -15, 0, 15, 90]), expand=True, resample=Image.Resampling.BICUBIC)
            img.alpha_composite(t_im, (r.randint(0, max(1, w - t_im.width)), r.randint(0, max(1, h - t_im.height))))
    return img
