
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw
import imageio_ffmpeg


FPS = 24
GIF_FPS = 24
GIF_TRANSPARENT_INDEX = 255


class DiskBackedFrames:
    """Хранит кадры на диске, экономя оперативную память."""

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

        frame.convert("RGBA").save(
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
            raise IndexError("Кадр не найден.")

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


def _build_gif_palette(frames):
    """Создаёт общую палитру для всех кадров GIF."""

    sample_indices = sorted(set([
        0,
        len(frames) // 4,
        len(frames) // 2,
        (len(frames) * 3) // 4,
        len(frames) - 1
    ]))

    samples = []

    for index in sample_indices:
        frame = frames[index].convert("RGBA")
        frame.thumbnail((240, 240), Image.Resampling.LANCZOS)

        background = Image.new(
            "RGB",
            frame.size,
            (0, 0, 0)
        )

        background.paste(
            frame.convert("RGB"),
            mask=frame.getchannel("A")
        )

        samples.append(background)

    width = max(image.width for image in samples)
    height = sum(image.height for image in samples)

    montage = Image.new(
        "RGB",
        (width, height),
        (0, 0, 0)
    )

    y = 0

    for image in samples:
        montage.paste(image, (0, y))
        y += image.height

    palette_source = montage.quantize(
        colors=255,
        method=Image.Quantize.MEDIANCUT
    )

    palette = palette_source.getpalette()[:768]

    if len(palette) < 768:
        palette += [0] * (768 - len(palette))

    palette_image = Image.new("P", (1, 1))
    palette_image.putpalette(palette)

    return palette_image


def _convert_frame_to_gif(frame, palette_image):
    """Переводит RGBA-кадр в GIF с прозрачным индексом."""

    rgba = frame.convert("RGBA")
    alpha = rgba.getchannel("A")

    converted = rgba.convert("RGB").quantize(
        palette=palette_image,
        dither=Image.Dither.NONE
    )

    pixels = converted.load()
    alpha_pixels = alpha.load()

    for y in range(converted.height):
        for x in range(converted.width):
            if alpha_pixels[x, y] < 128:
                pixels[x, y] = GIF_TRANSPARENT_INDEX

    palette = converted.getpalette()

    if palette is None:
        palette = palette_image.getpalette()

    palette = list(palette)
    palette += [0] * (768 - len(palette))

    palette[GIF_TRANSPARENT_INDEX * 3:
            GIF_TRANSPARENT_INDEX * 3 + 3] = [0, 0, 0]

    converted.putpalette(palette)

    converted.info["transparency"] = GIF_TRANSPARENT_INDEX
    converted.info["background"] = GIF_TRANSPARENT_INDEX

    return converted


def export_gif(frames, path):
    """Экспортирует анимацию GIF с прозрачностью."""

    if not frames:
        raise ValueError("Нет кадров для GIF.")

    palette_image = _build_gif_palette(frames)

    gif_frames = []

    for frame in frames:
        gif_frame = _convert_frame_to_gif(
            frame,
            palette_image
        )
        gif_frames.append(gif_frame)

    duration = max(20, round(1000 / GIF_FPS))

    try:
        gif_frames[0].save(
            path,
            format="GIF",
            save_all=True,
            append_images=gif_frames[1:],
            duration=duration,
            loop=0,
            disposal=2,
            transparency=GIF_TRANSPARENT_INDEX,
            optimize=True
        )

    finally:
        for frame in gif_frames:
            frame.close()

    return f"GIF сохранён: {path}"


def _run_ffmpeg(cmd, frames, w, h):
    output_folder = os.path.dirname(
        os.path.abspath(cmd[-1])
    )

    os.makedirs(output_folder, exist_ok=True)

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
                        f"Кадр {index} не является изображением."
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
                    "Ошибка FFmpeg:\n" + error[-5000:]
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
    extension = os.path.splitext(path)[1].lower()

    w, h = frames[0].size

    if w <= 0 or h <= 0:
        raise ValueError("Неправильный размер изображения.")

    if extension == ".png":
        frames[0].save(path, "PNG")
        return f"PNG сохранён: {path}"

    if extension == ".gif":
        return export_gif(frames, path)

    if extension == ".png_seq":
        folder = os.path.splitext(path)[0] + "_PNG_frames"
        os.makedirs(folder, exist_ok=True)

        for index, frame in enumerate(frames):
            frame.save(
                os.path.join(folder, f"frame_{index:05d}.png"),
                "PNG"
            )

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
            "Используй PNG, GIF, PNG Sequence, MOV, WebM или MP4."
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

    return f"Видео экспортировано: {path}"


from generator import compose_frame
