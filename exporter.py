
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw
import imageio_ffmpeg

from generator import compose_frame


FPS = 24


def make_preview_image(pil_img, cw, ch):
    img_copy = pil_img.copy()
    img_copy.thumbnail(
        (max(180, cw - 24), max(180, ch - 24)),
        Image.Resampling.LANCZOS
    )

    pw, ph = img_copy.size

    checker = Image.new(
        "RGBA",
        (pw, ph),
        (42, 42, 48, 255)
    )

    draw = ImageDraw.Draw(checker)

    tile = 16

    for y in range(0, ph, tile):
        for x in range(0, pw, tile):
            if (x // tile + y // tile) % 2 == 0:
                draw.rectangle(
                    [x, y, x + tile, y + tile],
                    fill=(64, 64, 72, 255)
                )

    return Image.alpha_composite(checker, img_copy)


def render_animation_frames(w, h, cats, seed, colors_rgb, dur):
    total_frames = max(1, int(dur * FPS))

    def render(index):
        progress = index / total_frames

        return compose_frame(
            w, h, cats, seed,
            colors_rgb,
            progress,
            True
        )

    with ThreadPoolExecutor(max_workers=3) as pool:
        frames = list(
            pool.map(render, range(total_frames))
        )

    return frames


def _run_ffmpeg(cmd, frames, w, h):
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        creationflags=(
            subprocess.CREATE_NO_WINDOW
            if os.name == "nt" else 0
        )
    )

    try:
        for frame in frames:
            if frame.size != (w, h):
                frame = frame.resize(
                    (w, h),
                    Image.Resampling.LANCZOS
                )

            frame = frame.convert("RGBA")
            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        error = proc.stderr.read()
        return_code = proc.wait()

        if return_code != 0:
            raise RuntimeError(
                error.decode("utf-8", errors="replace")[-3000:]
            )

    except Exception:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        raise


def export_animation(frames, path):
    if not frames:
        raise ValueError("Нет кадров для экспорта.")

    w, h = frames[0].size
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    extension = os.path.splitext(path)[1].lower()

    if extension == ".png_seq":
        folder = path[:-8] + "_PNG_frames"
        os.makedirs(folder, exist_ok=True)

        for index, frame in enumerate(frames):
            frame.save(
                os.path.join(
                    folder,
                    f"frame_{index:05d}.png"
                ),
                "PNG"
            )

        return f"PNG-кадры сохранены: {folder}"

    common = [
        ffmpeg,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{w}x{h}",
        "-pix_fmt", "rgba",
        "-r", str(FPS),
        "-i", "-"
    ]

    if extension == ".mov":
        codec = [
            "-c:v", "prores_ks",
            "-profile:v", "4",
            "-pix_fmt", "yuva444p10le"
        ]

    elif extension == ".webm":
        codec = [
            "-c:v", "libvpx-vp9",
            "-pix_fmt", "yuva420p",
            "-b:v", "0",
            "-crf", "20",
            "-auto-alt-ref", "0"
        ]

    elif extension == ".mp4":
        codec = [
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "18",
            "-movflags", "+faststart"
        ]

    else:
        raise ValueError(
            "Неподдерживаемый формат экспорта."
        )

    _run_ffmpeg(
        common + codec + [path],
        frames,
        w,
        h
    )

    return f"Видео успешно экспортировано: {path}"
