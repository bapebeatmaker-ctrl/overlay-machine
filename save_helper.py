
import threading
from PIL import Image

from exporter import render_animation_frames, export_animation


class CompositeFrames:
    """Добавляет фон к прозрачным кадрам только для MP4."""

    def __init__(self, frames, background):
        self.frames = frames
        self.background = background

    def __len__(self):
        return len(self.frames)

    def __bool__(self):
        return len(self.frames) > 0

    def __getitem__(self, index):
        frame = self.frames[index].convert("RGBA")

        bg = Image.new(
            "RGBA",
            frame.size,
            self.background
        )

        return Image.alpha_composite(bg, frame)


def run_export_thread(app, w, h, cats, dur, path):

    def update_status(message):
        try:
            app.root.after(
                0,
                lambda: app.status.configure(text=message)
            )
        except Exception:
            pass

    def task():
        frames = None

        try:
            update_status("Подготовка кадров...")

            frames = render_animation_frames(
                w,
                h,
                cats,
                app.seed,
                app.colors,
                dur
            )

            if path.lower().endswith(".mp4"):
                output_frames = CompositeFrames(
                    frames,
                    (*app.bg_color, 255)
                )
            else:
                output_frames = frames

            update_status("Сохранение видео...")

            result = export_animation(
                output_frames,
                path
            )

            update_status("Экспорт завершён!")

        except Exception as error:
            update_status(
                "Ошибка экспорта: " + str(error)[:180]
            )

        finally:
            if frames is not None:
                try:
                    frames.close()
                except Exception:
                    pass

    thread = threading.Thread(
        target=task,
        daemon=True
    )

    thread.start()
