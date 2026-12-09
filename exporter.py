
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw
import imageio_ffmpeg

from generator import compose_frame


FPS = 24


class DiskBackedFrames:
    """
    Хранит кадры анимации во временной папке,
    а не держит все изображения в оперативной памяти.
    """

    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(
            prefix="OVERLAY_MACHINE_"
        )
        self.folder = self.temp.name
        self.count = 0

    def append(self, frame):
        if not isinstance(frame, Image.Image):
            raise TypeError("Кадр должен быть изображением PIL.")

        filename = os.path.join(
            self.folder,
            f"frame_{self.count:06d}.png"
        )

        frame.save(
            filename,
            format="PNG",
            compress_level=1
        )

        self.count += 1

    def __len__(self):
        return self.count

    def __bool__(self):
        return self.count > 0

    def __getitem__(self, index):
        if index < 0:
            index += self.count

        if index < 0 or index >= self.count:
            raise IndexError("Индекс кадра вне диапазона.")

        filename = os.path.join(
            self.folder,
            f"frame_{index:06d}.png"
        )

        with Image.open(filename) as image:
            return image.convert("RGBA")

    def __iter__(self):
        for index in range(self.count):
            yield self[index]

    def close(self):
        if self.temp is not None:
            self.temp.cleanup()
            self.temp = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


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

    frames = DiskBackedFrames()

    try:
        for index in range(total_frames):
            progress = index / total_frames

            frame = compose_frame(
                w,
                h,
                cats,
                seed,
                colors_rgb,
                progress,
                True
            )

            frames.append(frame)

            del frame

        return frames

    except Exception:
        frames.close()
        raise


def _run_ffmpeg(cmd, frames, w, h):
    output_folder = os.path.dirname(
        os.path.abspath(cmd[-1])
    )

    if not os.path.isdir(output_folder):
        raise ValueError("Папка для сохранения не существует.")

    with tempfile.TemporaryFile() as error_log:

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=error_log,
            creationflags=(
                subprocess.CREATE_NO_WINDOW
                if os.name == "nt" else 0
            )
        )

        try:
            for index, frame in enumerate(frames):

                if not isinstance(frame, Image.Image):
                    raise TypeError(
                        f"Кадр {index} не является изображением PIL."
                    )

                frame = frame.convert("RGBA")

                if frame.size != (w, h):
                    frame = frame.resize(
                        (w, h),
                        Image.Resampling.LANCZOS
                    )

                proc.stdin.write(frame.tobytes())

                del frame

            proc.stdin.close()
            return_code = proc.wait()

            error_log.seek(0)
            error = error_log.read().decode(
                "utf-8",
                errors="replace"
            )

            if return_code != 0:
                raise RuntimeError(
                    "FFmpeg не смог создать видео.\n\n"
                    + error[-5000:]
                )

        except Exception:
            if proc.poll() is None:
                try:
                    proc.stdin.close()
                except Exception:
                    pass

                proc.kill()
                proc.wait()

            raise

        finally:
            if proc.stdin and not proc.stdin.closed:
                try:
                    proc.stdin.close()
                except Exception:
                    pass


def export_animation(frames, path):
    if not frames:
        raise ValueError("Нет кадров для экспорта.")

    if not path:
        raise ValueError("Не указан путь сохранения.")

    path = os.path.abspath(path)

    w, h = frames[0].size

    if w <= 0 or h <= 0:
        raise ValueError("Неправильный размер кадров.")

    extension = os.path.splitext(path)[1].lower()

    if extension == ".png_seq":

        folder = os.path.splitext(path)[0] + "_PNG_frames"

        os.makedirs(folder, exist_ok=True)

        for index, frame in enumerate(frames):

            if not isinstance(frame, Image.Image):
                raise TypeError(
                    f"Кадр {index} не является изображением PIL."
                )

            frame.save(
                os.path.join(
                    folder,
                    f"frame_{index:05d}.png"
                ),
                "PNG"
            )

            del frame

        return f"PNG-кадры сохранены: {folder}"

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    common = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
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
            "-an",
            "-c:v", "prores_ks",
            "-profile:v", "4",
            "-pix_fmt", "yuva444p10le",
            "-alpha_bits", "16"
        ]

    elif extension == ".webm":

        codec = [
            "-an",
            "-c:v", "libvpx-vp9",
            "-pix_fmt", "yuva420p",
            "-b:v", "0",
            "-crf", "20",
            "-auto-alt-ref", "0"
        ]

    elif extension == ".mp4":

        codec = [
            "-an",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "18",
            "-movflags", "+faststart"
        ]

    else:
        raise ValueError(
            "Неподдерживаемый формат. "
            "Используй MOV, WebM, MP4 или PNG Sequence."
        )

    try:
        _run_ffmpeg(
            common + codec + [path],
            frames,
            w,
            h
        )

    except Exception:
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

        raise

    return f"Видео успешно экспортировано: {path}"
