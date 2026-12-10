
import os
import math
import random
import tempfile
import subprocess

import numpy as np
from PIL import Image
import imageio_ffmpeg


USER_SOURCE_IMAGE = None
KEEP_ORIGINAL_POS = False


def _open_any_image(path):
    try:
        image = Image.open(path)

        # Для GIF и других анимированных файлов берём первый кадр.
        if getattr(image, "is_animated", False):
            image.seek(0)

        return image.convert("RGBA")

    except Exception:
        # Дополнительная попытка открыть файл через FFmpeg.
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

        fd, tmp = tempfile.mkstemp(suffix=".png")
        os.close(fd)

        try:
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-i",
                    path,
                    "-vframes",
                    "1",
                    tmp
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW
                    if os.name == "nt" else 0
                ),
                check=True
            )

            return Image.open(tmp).convert("RGBA")

        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass


def _remove_simple_background(image):
    """
    Простое автоматическое удаление однотонного фона
    по цвету углов изображения.
    Уже имеющаяся прозрачность сохраняется.
    """

    arr = np.array(image, dtype=np.float32)

    if arr.ndim != 3 or arr.shape[2] != 4:
        return image

    alpha = arr[:, :, 3]

    # Если изображение уже имеет прозрачные участки,
    # не пытаемся повторно удалять фон.
    if np.min(alpha) <= 250:
        return image

    height, width, _ = arr.shape

    corners = np.array([
        arr[0, 0, :3],
        arr[0, width - 1, :3],
        arr[height - 1, 0, :3],
        arr[height - 1, width - 1, :3]
    ])

    background = np.median(corners, axis=0)

    distance = np.sqrt(
        np.sum(
            (arr[:, :, :3] - background) ** 2,
            axis=2
        )
    )

    # Плавный переход прозрачности по сходству с фоном.
    new_alpha = np.clip(
        (distance - 25.0) * 5.0,
        0.0,
        255.0
    )

    arr[:, :, 3] = new_alpha

    return Image.fromarray(
        arr.astype(np.uint8),
        "RGBA"
    )


def set_user_image(path):
    global USER_SOURCE_IMAGE

    image = _open_any_image(path)

    # Удаляем простой однотонный фон.
    image = _remove_simple_background(image)

    # Убираем пустые прозрачные поля вокруг объекта,
    # если не включено сохранение исходного положения.
    if not KEEP_ORIGINAL_POS:
        bbox = image.getbbox()

        if bbox:
            image = image.crop(bbox)

    USER_SOURCE_IMAGE = image


def _fit_image(image, w, h, scale):
    """
    Масштабирует изображение с сохранением пропорций.
    """

    max_w = max(1, int(w * scale))
    max_h = max(1, int(h * scale))

    factor = min(
        max_w / max(1, image.width),
        max_h / max(1, image.height)
    )

    new_w = max(1, int(image.width * factor))
    new_h = max(1, int(image.height * factor))

    return image.resize(
        (new_w, new_h),
        Image.Resampling.LANCZOS
    )


def render_image_overlay(w, h, seed, progress=0.0):
    """
    Создаёт один цельный оверлей из загруженной картинки.

    Никаких копий, разлетающихся частей и случайных обломков.
    RANDOM меняет композицию через seed.
    """

    canvas = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    if USER_SOURCE_IMAGE is None:
        return canvas

    rng = random.Random(seed)

    phase = progress * math.tau

    if KEEP_ORIGINAL_POS:
        # Исходное положение: один объект по центру.
        scale = 0.88

        piece = _fit_image(
            USER_SOURCE_IMAGE,
            w,
            h,
            scale
        )

        # Только лёгкое движение в анимации.
        motion_scale = 1.0 + 0.018 * math.sin(phase)

        if motion_scale != 1.0:
            piece = piece.resize(
                (
                    max(1, int(piece.width * motion_scale)),
                    max(1, int(piece.height * motion_scale))
                ),
                Image.Resampling.LANCZOS
            )

        x = (w - piece.width) // 2
        y = (h - piece.height) // 2

        canvas.alpha_composite(piece, (x, y))

        return canvas

    # Случайная композиция одного цельного изображения.
    scale = rng.uniform(0.48, 0.92)

    piece = _fit_image(
        USER_SOURCE_IMAGE,
        w,
        h,
        scale
    )

    # Небольшой наклон, без сильного вращения.
    angle = rng.uniform(-10.0, 10.0)

    piece = piece.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )

    # Случайное положение, но объект остаётся цельным.
    margin_x = max(0, (w - piece.width) // 2)
    margin_y = max(0, (h - piece.height) // 2)

    center_x = rng.uniform(
        margin_x,
        max(margin_x, w - margin_x)
    )

    center_y = rng.uniform(
        margin_y,
        max(margin_y, h - margin_y)
    )

    # Небольшое плавное движение при анимации.
    move_x = math.sin(phase) * w * 0.008
    move_y = math.cos(phase) * h * 0.008

    x = int(center_x - piece.width / 2 + move_x)
    y = int(center_y - piece.height / 2 + move_y)

    canvas.alpha_composite(
        piece,
        (x, y)
    )

    return canvas
