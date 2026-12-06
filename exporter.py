import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
import imageio_ffmpeg
from generator import compose_frame

def make_preview_image(pil_img, cw, ch):
    img_copy = pil_img.copy()
    img_copy.thumbnail((max(180, cw - 24), max(180, ch - 24)), Image.Resampling.BILINEAR)
    pw, ph = img_copy.size
    checker = Image.new("RGBA", (pw, ph), (42, 42, 48, 255))
    cdraw = ImageDraw.Draw(checker)
    for y in range(0, ph, 16):
        for x in range(0, pw, 16):
            if (x // 16 + y // 16) % 2 == 0:
                cdraw.rectangle([x, y, x + 16, y + 16], fill=(64, 64, 72, 255))
    return Image.alpha_composite(checker, img_copy)

def render_animation_frames(w, h, cats, seed, colors_rgb, dur):
    total_frames = dur * 24
    key_count = 16
    with ThreadPoolExecutor(max_workers=3) as pool:
        key_frames = list(pool.map(
            lambda k: compose_frame(w, h, cats, seed, colors_rgb, k / key_count, True),
            range(key_count)
        ))
    return [key_frames[int((i / max(1, total_frames - 1)) * (key_count - 1))] for i in range(total_frames)]

def export_animation(frames, path):
    w, h = frames[0].size
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    if path.endswith(".png_seq"):
        folder = path.replace(".png_seq", "_PNG_frames")
        os.makedirs(folder, exist_ok=True)
        for idx, frame in enumerate(frames):
            frame.save(os.path.join(folder, f"frame_{idx:04d}.png"), "PNG")
        return "PNG-кадры сохранены в папку!"
    if path.endswith(".mov"):
        cmd = [ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgba", "-r", "24", "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", path]
    elif path.endswith(".webm"):
        cmd = [ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgba", "-r", "24", "-i", "-", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "4M", path]
    else:
        cmd = [ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgba", "-r", "24", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    for frame in frames:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    return "Видео успешно экспортировано!"
