
import os
import random
import threading
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox

from PIL import Image, ImageTk

from generator import CATEGORIES, compose_frame
from exporter import (
    make_preview_image,
    render_animation_frames,
    export_animation,
)


class CompositeFrames:
    """Накладывает выбранный фон на кадры MP4 без копирования всей последовательности."""

    def __init__(self, frames, background):
        self.frames = frames
        self.background = background

    def __len__(self):
        return len(self.frames)

    def __getitem__(self, index):
        frame = self.frames[index].convert("RGBA")
        bg = Image.new("RGBA", frame.size, self.background)
        return Image.alpha_composite(bg, frame)

    def __iter__(self):
        for frame in self.frames:
            yield self[ self.frames.index(frame) ]


class OverlayMachine:
    def __init__(self, root):
        self.root = root
        self.root.title("OVERLAY MACHINE")
        self.root.geometry("1120x790")
        self.root.minsize(900, 650)
        self.root.configure(bg="#17191e")

        self.seed = random.randint(1, 999999)
        self.image = None
        self.frames = []
        self.photo = None
        self.animation_index = 0
        self.animation_running = False
        self.busy = False

        self.colors = [
            (255, 255, 255),
            (255, 70, 70),
            (30, 30, 30),
        ]

        self.background_color = (20, 20, 20)

        self.ratios = {
            "9:16 — вертикальный": (1080, 1920),
            "16:9 — горизонтальный": (1920, 1080),
            "1:1 — квадрат": (1080, 1080),
            "4:5 — портрет": (1080, 1350),
            "Свой размер": None,
        }

        self._build_interface()
        self._update_color_buttons()

    def _build_interface(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TCombobox",
            fieldbackground="#292d35",
            background="#292d35",
            foreground="white",
            arrowcolor="white"
        )

        style.configure(
            "TEntry",
            fieldbackground="#292d35",
            foreground="white"
        )

        header = tk.Frame(self.root, bg="#17191e")
        header.pack(fill="x", padx=22, pady=(16, 8))

        tk.Label(
            header,
            text="OVERLAY MACHINE",
            bg="#17191e",
            fg="white",
            font=("Arial", 23, "bold")
        ).pack(side="left")

        tk.Label(
            header,
            text="PROCEDURAL VIDEO OVERLAYS",
            bg="#17191e",
            fg="#858b98",
            font=("Arial", 9)
        ).pack(side="right", pady=10)

        main = tk.Frame(self.root, bg="#17191e")
        main.pack(fill="both", expand=True, padx=20, pady=10)

        left = tk.Frame(main, bg="#20232a", width=340)
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)

        right = tk.Frame(main, bg="#20232a")
        right.pack(side="right", fill="both", expand=True)

        self._build_categories(left)
        self._build_settings(left)
        self._build_colors(left)
        self._build_actions(left)
        self._build_preview(right)

    def _section(self, parent, title):
        tk.Label(
            parent,
            text=title,
            bg="#20232a",
            fg="#aeb5c2",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", padx=16, pady=(13, 6))

    def _build_categories(self, parent):
        self._section(parent, "КАТЕГОРИИ")

        frame = tk.Frame(parent, bg="#20232a")
        frame.pack(fill="x", padx=14)

        self.category_list = tk.Listbox(
            frame,
            selectmode=tk.MULTIPLE,
            height=10,
            bg="#292d35",
            fg="#f0f0f0",
            selectbackground="#586b91",
            selectforeground="white",
            relief="flat",
            borderwidth=0,
            font=("Arial", 10),
            activestyle="none",
            exportselection=False
        )
        self.category_list.pack(fill="x")

        for category in CATEGORIES:
            self.category_list.insert(tk.END, category)

        if CATEGORIES:
            self.category_list.selection_set(0)

        buttons = tk.Frame(parent, bg="#20232a")
        buttons.pack(fill="x", padx=14, pady=(5, 0))

        tk.Button(
            buttons,
            text="Выбрать все",
            command=self._select_all,
            bg="#343943",
            fg="white",
            relief="flat"
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        tk.Button(
            buttons,
            text="Снять выбор",
            command=self._clear_selection,
            bg="#343943",
            fg="white",
            relief="flat"
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

    def _build_settings(self, parent):
        self._section(parent, "ФОРМАТ И РАЗМЕР")

        self.ratio_var = tk.StringVar(
            value="9:16 — вертикальный"
        )

        self.ratio_box = ttk.Combobox(
            parent,
            textvariable=self.ratio_var,
            values=list(self.ratios.keys()),
            state="readonly"
        )
        self.ratio_box.pack(fill="x", padx=14)
        self.ratio_box.bind(
            "<<ComboboxSelected>>",
            self._ratio_changed
        )

        custom = tk.Frame(parent, bg="#20232a")
        custom.pack(fill="x", padx=14, pady=6)

        tk.Label(
            custom,
            text="Ширина",
            bg="#20232a",
            fg="#aeb5c2"
        ).pack(side="left")

        self.width_entry = tk.Entry(
            custom,
            width=7,
            bg="#292d35",
            fg="white",
            insertbackground="white",
            relief="flat"
        )
        self.width_entry.insert(0, "1080")
        self.width_entry.pack(side="left", padx=(6, 12))

        tk.Label(
            custom,
            text="Высота",
            bg="#20232a",
            fg="#aeb5c2"
        ).pack(side="left")

        self.height_entry = tk.Entry(
            custom,
            width=7,
            bg="#292d35",
            fg="white",
            insertbackground="white",
            relief="flat"
        )
        self.height_entry.insert(0, "1920")
        self.height_entry.pack(side="left", padx=6)

        self._section(parent, "ДЛИТЕЛЬНОСТЬ")

        self.duration_var = tk.StringVar(value="5 секунд")

        self.duration_box = ttk.Combobox(
            parent,
            textvariable=self.duration_var,
            values=[
                "3 секунды",
                "5 секунд",
                "10 секунд",
                "15 секунд"
            ],
            state="readonly"
        )
        self.duration_box.pack(fill="x", padx=14)

    def _build_colors(self, parent):
        self._section(parent, "ЦВЕТА ТЕКСТУР")

        self.color_buttons = []

        color_frame = tk.Frame(parent, bg="#20232a")
        color_frame.pack(fill="x", padx=14)

        for index in range(3):
            button = tk.Button(
                color_frame,
                text=f"Цвет {index + 1}",
                command=lambda i=index: self._choose_color(i),
                relief="flat",
                fg="white",
                height=2
            )
            button.pack(
                side="left",
                fill="x",
                expand=True,
                padx=3
            )
            self.color_buttons.append(button)

        self._section(parent, "ФОН ДЛЯ MP4")

        bg_button = tk.Button(
            parent,
            text="Выбрать цвет фона",
            command=self._choose_background,
            bg="#343943",
            fg="white",
            relief="flat"
        )
        bg_button.pack(fill="x", padx=14)

    def _build_actions(self, parent):
        self._section(parent, "ГЕНЕРАЦИЯ")

        self.generate_button = tk.Button(
            parent,
            text="СОЗДАТЬ ОВЕРЛЕЙ",
            command=self.generate_static,
            bg="#526d9c",
            fg="white",
            activebackground="#647fae",
            relief="flat",
            font=("Arial", 11, "bold"),
            height=2
        )
        self.generate_button.pack(fill="x", padx=14, pady=4)

        self.animate_button = tk.Button(
            parent,
            text="СОЗДАТЬ АНИМАЦИЮ",
            command=self.generate_animation,
            bg="#765b9d",
            fg="white",
            activebackground="#8b70b2",
            relief="flat",
            font=("Arial", 11, "bold"),
            height=2
        )
        self.animate_button.pack(fill="x", padx=14, pady=4)

        self.save_button = tk.Button(
            parent,
            text="СОХРАНИТЬ",
            command=self.save_result,
            bg="#3e805f",
            fg="white",
            activebackground="#4c9870",
            relief="flat",
            font=("Arial", 11, "bold"),
            height=2,
            state="disabled"
        )
        self.save_button.pack(fill="x", padx=14, pady=4)

        self.status = tk.Label(
            parent,
            text="Готов к работе",
            bg="#20232a",
            fg="#aeb5c2",
            font=("Arial", 9),
            wraplength=300
        )
        self.status.pack(anchor="w", padx=16, pady=8)

    def _build_preview(self, parent):
        tk.Label(
            parent,
            text="ПРЕДПРОСМОТР",
            bg="#20232a",
            fg="#aeb5c2",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", padx=16, pady=14)

        self.preview = tk.Canvas(
            parent,
            bg="#111318",
            highlightthickness=0
        )
        self.preview.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=(0, 14)
        )

        self.preview.bind(
            "<Configure>",
            lambda event: self._show_preview()
        )

    def _select_all(self):
        self.category_list.selection_set(
            0, tk.END
        )

    def _clear_selection(self):
        self.category_list.selection_clear(
            0, tk.END
        )

    def _choose_color(self, index):
        result = colorchooser.askcolor(
            color="#%02x%02x%02x" % self.colors[index],
            title=f"Цвет {index + 1}"
        )

        if result and result[0]:
            self.colors[index] = tuple(
                int(value) for value in result[0]
            )
            self._update_color_buttons()

    def _choose_background(self):
        result = colorchooser.askcolor(
            color="#%02x%02x%02x" % self.background_color,
            title="Фон для MP4"
        )

        if result and result[0]:
            self.background_color = tuple(
                int(value) for value in result[0]
            )

    def _update_color_buttons(self):
        for index, button in enumerate(self.color_buttons):
            color = self.colors[index]
            hex_color = "#%02x%02x%02x" % color

            button.configure(
                bg=hex_color,
                activebackground=hex_color
            )

    def _ratio_changed(self, event=None):
        size = self.ratios.get(self.ratio_var.get())

        if size:
            self.width_entry.delete(0, tk.END)
            self.width_entry.insert(0, str(size[0]))

            self.height_entry.delete(0, tk.END)
            self.height_entry.insert(0, str(size[1]))

    def _get_dimensions(self):
        try:
            w = int(self.width_entry.get())
            h = int(self.height_entry.get())
        except ValueError:
            raise ValueError("Укажи ширину и высоту числами.")

        if w < 64 or h < 64:
            raise ValueError("Минимальный размер — 64 × 64.")

        if w > 4096 or h > 4096:
            raise ValueError("Максимальный размер — 4096 × 4096.")

        return w, h

    def _get_duration(self):
        value = self.duration_var.get()
        return int(value.split()[0])

    def _get_categories(self):
        selected = list(
            self.category_list.curselection()
        )

        if not selected:
            raise ValueError(
                "Выбери хотя бы одну категорию."
            )

        return selected

    def _set_busy(self, busy, message):
        self.busy = busy

        state = "disabled" if busy else "normal"

        self.generate_button.configure(state=state)
        self.animate_button.configure(state=state)

        if not busy and self.image is not None:
            self.save_button.configure(state="normal")

        self.status.configure(text=message)

    def _show_preview(self):
        if self.image is None:
            return

        cw = max(100, self.preview.winfo_width() - 24)
        ch = max(100, self.preview.winfo_height() - 24)

        preview_image = make_preview_image(
            self.image,
            cw,
            ch
        )

        self.photo = ImageTk.PhotoImage(preview_image)

        self.preview.delete("all")

        self.preview.create_image(
            self.preview.winfo_width() // 2,
            self.preview.winfo_height() // 2,
            image=self.photo,
            anchor="center"
        )

    def _finish_generation(self, image, message):
        self.image = image
        self.frames = []
        self.animation_running = False

        self._show_preview()
        self._set_busy(False, message)

        self.save_button.configure(state="normal")

    def generate_static(self):
        if self.busy:
            return

        try:
            w, h = self._get_dimensions()
            cats = self._get_categories()
        except ValueError as error:
            messagebox.showwarning(
                "Настройки",
                str(error)
            )
            return

        self.seed = random.randint(1, 999999)
        colors = list(self.colors)

        self._set_busy(True, "Создаю изображение...")

        def worker():
            try:
                image = compose_frame(
                    w,
                    h,
                    cats,
                    self.seed,
                    colors,
                    0.5,
                    False
                )

                self.root.after(
                    0,
                    lambda: self._finish_generation(
                        image,
                        "Оверлей готов"
                    )
                )

            except Exception as error:
                self.root.after(
                    0,
                    lambda: self._generation_error(error)
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def generate_animation(self):
        if self.busy:
            return

        try:
            w, h = self._get_dimensions()
            cats = self._get_categories()
            duration = self._get_duration()
        except ValueError as error:
            messagebox.showwarning(
                "Настройки",
                str(error)
            )
            return

        self.seed = random.randint(1, 999999)
        colors = list(self.colors)

        self._set_busy(
            True,
            "Создаю кадры анимации..."
        )

        def worker():
            try:
                frames = render_animation_frames(
                    w,
                    h,
                    cats,
                    self.seed,
                    colors,
                    duration
                )

                self.root.after(
                    0,
                    lambda: self._finish_animation(frames)
                )

            except Exception as error:
                self.root.after(
                    0,
                    lambda: self._generation_error(error)
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def _finish_animation(self, frames):
        self.frames = frames
        self.image = frames[0]
        self.animation_index = 0
        self.animation_running = True

        self._show_preview()
        self._set_busy(False, "Анимация готова")
        self.save_button.configure(state="normal")

        self._play_animation()

    def _play_animation(self):
        if not self.animation_running or not self.frames:
            return

        self.image = self.frames[self.animation_index]
        self._show_preview()

        self.animation_index = (
            self.animation_index + 1
        ) % len(self.frames)

        self.root.after(42, self._play_animation)

    def _generation_error(self, error):
        self._set_busy(False, "Ошибка генерации")

        messagebox.showerror(
            "Ошибка",
            str(error)
        )

    def save_result(self):
        if self.busy:
            return

        if self.frames:
            file_path = filedialog.asksaveasfilename(
                title="Сохранить анимацию",
                defaultextension=".mov",
                filetypes=[
                    ("MOV с прозрачностью", "*.mov"),
                    ("WebM с прозрачностью", "*.webm"),
                    ("MP4", "*.mp4"),
                    ("PNG sequence", "*.png_seq")
                ]
            )

            if not file_path:
                return

            self._set_busy(True, "Экспортирую видео...")

            def worker():
                try:
                    frames_to_export = self.frames

                    if file_path.lower().endswith(".mp4"):
                        rgb = self.background_color
                        background = (*rgb, 255)

                        frames_to_export = CompositeFrames(
                            self.frames,
                            background
                        )

                    result = export_animation(
                        frames_to_export,
                        file_path
                    )

                    self.root.after(
                        0,
                        lambda: self._export_finished(result)
                    )

                except Exception as error:
                    self.root.after(
                        0,
                        lambda: self._export_error(error)
                    )

            threading.Thread(
                target=worker,
                daemon=True
            ).start()

        elif self.image is not None:
            file_path = filedialog.asksaveasfilename(
                title="Сохранить изображение",
                defaultextension=".png",
                filetypes=[
                    ("PNG с прозрачностью", "*.png")
                ]
            )

            if not file_path:
                return

            try:
                self.image.save(file_path, "PNG")
                self.status.configure(
                    text=f"Изображение сохранено: {os.path.basename(file_path)}"
                )

            except Exception as error:
                messagebox.showerror(
                    "Ошибка сохранения",
                    str(error)
                )

    def _export_finished(self, result):
        self._set_busy(False, str(result))

        messagebox.showinfo(
            "Экспорт завершён",
            str(result)
        )

    def _export_error(self, error):
        self._set_busy(False, "Ошибка экспорта")

        messagebox.showerror(
            "Ошибка экспорта",
            str(error)
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = OverlayMachine(root)
    root.mainloop()
