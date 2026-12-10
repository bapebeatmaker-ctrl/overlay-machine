
import random
import threading
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox

from PIL import Image, ImageTk

from generator import CATEGORIES, compose_frame
from exporter import make_preview_image, render_animation_frames
from save_helper import run_export_thread
import img_overlay

try:
    import windnd
except Exception:
    windnd = None


IMG_TYPES = [
    ("Изображения", "*.jpg *.jpeg *.png *.webp *.gif *.bmp *.tiff *.psd"),
    ("Все файлы", "*.*"),
]

BG = "#17191e"
PANEL = "#20232a"
FIELD = "#14161b"
TEXT = "#f0f0f0"
MUTED = "#9ca3af"


def _hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*rgb)


class OverlayMachine:
    def __init__(self, root):
        self.root = root
        self.root.title("OVERLAY MACHINE")
        self.root.geometry("1180x740")
        self.root.minsize(900, 620)
        self.root.configure(bg=BG)
        self.root.maxsize(1800, 760)

        self.seed = random.randint(1, 999999)
        self.image = None
        self.frames = []
        self.photo = None
        self.user_path = None

        self.anim_idx = 0
        self.anim_run = False
        self.busy = False

        self.colors = [
            (255, 255, 255),
            (239, 68, 68),
            (30, 30, 35),
        ]

        self.bg_color = (20, 20, 20)

        self.ratios = {
            "9:16 — Shorts (1080×1920)": (1080, 1920),
            "16:9 — Видео (1920×1080)": (1920, 1080),
            "1:1 — Квадрат (1080×1080)": (1080, 1080),
            "4:5 — Портрет (1080×1350)": (1080, 1350),
        }

        self._build_ui()

        if windnd:
            try:
                windnd.hook_dropfiles(
                    self.root,
                    func=self._drop_files
                )
            except Exception:
                pass

        self.root.after(
            200,
            lambda: self._render_static(False)
        )

    def _close_frames(self):
        """Освобождает временные кадры анимации."""

        old_frames = self.frames
        self.frames = []

        if hasattr(old_frames, "close"):
            try:
                old_frames.close()
            except Exception:
                pass

    def _drop_files(self, files):
        if not files:
            return

        path = files[0]

        if isinstance(path, bytes):
            path = path.decode("mbcs", errors="ignore")

        self.root.after(
            0,
            lambda p=str(path): self._load_user_img(p)
        )

    def _build_ui(self):
        main = tk.Frame(self.root, bg=BG)
        main.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=10
        )

        left = tk.Frame(
            main,
            bg=PANEL,
            width=410
        )
        left.pack(
            side="left",
            fill="y",
            padx=(0, 12)
        )
        left.pack_propagate(False)

        right = tk.Frame(main, bg=PANEL)
        right.pack(
            side="right",
            fill="both",
            expand=True
        )

        tk.Label(
            left,
            text="OVERLAY MACHINE",
            bg=PANEL,
            fg="#ef4444",
            font=("Arial", 15, "bold")
        ).pack(
            anchor="w",
            padx=12,
            pady=(9, 5)
        )

        tk.Label(
            left,
            text="1. КАТЕГОРИИ — выбери один или несколько слотов",
            bg=PANEL,
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).pack(
            anchor="w",
            padx=12,
            pady=(3, 5)
        )

        categories = tk.Frame(left, bg=PANEL)
        categories.pack(fill="x", padx=12)

        self.cat_lists = []

        for column in range(2):
            lb = tk.Listbox(
                categories,
                selectmode=tk.EXTENDED,
                height=10,
                bg=FIELD,
                fg=TEXT,
                selectbackground="#2563eb",
                selectforeground="white",
                relief="flat",
                borderwidth=0,
                font=("Arial", 8),
                exportselection=False,
                activestyle="none"
            )

            lb.pack(
                side="left",
                fill="both",
                expand=True,
                padx=(0, 4) if column == 0 else (4, 0)
            )

            start = column * 10
            end = min(start + 10, len(CATEGORIES))

            for category in CATEGORIES[start:end]:
                lb.insert(tk.END, category)

            lb.bind(
                "<ButtonRelease-1>",
                lambda event, side=column: self._category_click(
                    event,
                    side
                ),
                add="+"
            )

            self.cat_lists.append(lb)

        if self.cat_lists[0].size():
            self.cat_lists[0].selection_set(0)

        tk.Label(
            left,
            text="2. ЦВЕТА ЭЛЕМЕНТОВ И ФОН MP4",
            bg=PANEL,
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).pack(
            anchor="w",
            padx=12,
            pady=(9, 4)
        )

        color_row = tk.Frame(left, bg=PANEL)
        color_row.pack(fill="x", padx=10)

        self.col_btns = []

        for i in range(3):
            btn = tk.Button(
                color_row,
                text=f"Цвет {i + 1}",
                command=lambda idx=i: self._pick_col(idx),
                bg=_hex(self.colors[i]),
                fg="black" if sum(self.colors[i]) > 380 else "white",
                relief="flat",
                font=("Arial", 8, "bold")
            )

            btn.pack(
                side="left",
                fill="x",
                expand=True,
                padx=2,
                ipady=5
            )

            self.col_btns.append(btn)

        self.bg_btn = tk.Button(
            color_row,
            text="Фон MP4",
            command=self._pick_bg,
            bg=_hex(self.bg_color),
            fg="white",
            relief="flat",
            font=("Arial", 8, "bold")
        )

        self.bg_btn.pack(
            side="left",
            fill="x",
            expand=True,
            padx=2,
            ipady=5
        )

        tk.Label(
            left,
            text="3. ФОРМАТ КАДРА",
            bg=PANEL,
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).pack(
            anchor="w",
            padx=12,
            pady=(9, 3)
        )

        self.ratio_var = tk.StringVar(
            value="9:16 — Shorts (1080×1920)"
        )

        ttk.Combobox(
            left,
            textvariable=self.ratio_var,
            values=list(self.ratios.keys()),
            state="readonly"
        ).pack(fill="x", padx=12)

        tk.Label(
            left,
            text="4. РЕЖИМ",
            bg=PANEL,
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).pack(
            anchor="w",
            padx=12,
            pady=(8, 2)
        )

        self.mode_var = tk.StringVar(value="static")

        mode_row = tk.Frame(left, bg=PANEL)
        mode_row.pack(fill="x", padx=12)

        tk.Radiobutton(
            mode_row,
            text="Статичный PNG",
            variable=self.mode_var,
            value="static",
            bg=PANEL,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=PANEL,
            font=("Arial", 8)
        ).pack(side="left")

        tk.Radiobutton(
            mode_row,
            text="Анимация",
            variable=self.mode_var,
            value="anim",
            bg=PANEL,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=PANEL,
            font=("Arial", 8)
        ).pack(
            side="left",
            padx=(12, 0)
        )

        tk.Label(
            left,
            text="5. ДЛИТЕЛЬНОСТЬ АНИМАЦИИ",
            bg=PANEL,
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).pack(
            anchor="w",
            padx=12,
            pady=(7, 2)
        )

        self.dur_var = tk.StringVar(value="3")

        ttk.Combobox(
            left,
            textvariable=self.dur_var,
            values=["3", "5", "10", "15"],
            state="readonly"
        ).pack(fill="x", padx=12)

        self._action_button(
            left,
            "GENERATE — НОВАЯ КОМПОЗИЦИЯ",
            self.generate,
            "#2563eb"
        )

        self._action_button(
            left,
            "ANIMATE — ОЖИВИТЬ ЭТУ КОМПОЗИЦИЮ",
            self.gen_anim,
            "#7c3aed"
        )

        self._action_button(
            left,
            "SAVE — СОХРАНИТЬ",
            self.save_res,
            "#059669"
        )

        self._action_button(
            left,
            "RANDOM — СЛУЧАЙНЫЙ МИКС",
            self.rnd_gen,
            "#dc2626"
        )

        self.status = tk.Label(
            left,
            text="Готов к работе.",
            bg=PANEL,
            fg=MUTED,
            font=("Arial", 8),
            anchor="w"
        )

        self.status.pack(
            fill="x",
            padx=12,
            pady=(5, 3)
        )

        drop = tk.Frame(
            left,
            bg="#161920",
            highlightbackground="#334155",
            highlightthickness=1
        )

        drop.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=(4, 10)
        )

        tk.Label(
            drop,
            text="6. ТВОЯ КАРТИНКА",
            bg="#161920",
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).pack(
            anchor="w",
            padx=9,
            pady=(7, 2)
        )

        tk.Button(
            drop,
            text="ОТКРЫТЬ JPG / PNG / WEBP / PSD",
            command=self._load_user_img,
            bg="#0f766e",
            fg="white",
            relief="flat",
            font=("Arial", 8, "bold")
        ).pack(
            fill="x",
            padx=8,
            pady=4,
            ipady=4
        )

        self.keep_var = tk.BooleanVar(value=False)

        tk.Checkbutton(
            drop,
            text="Исходное положение (иначе — рандом)",
            variable=self.keep_var,
            command=self._toggle_keep,
            bg="#161920",
            fg="#cbd5e1",
            selectcolor="#0f172a",
            activebackground="#161920",
            font=("Arial", 8)
        ).pack(
            anchor="w",
            padx=8
        )

        self.image_label = tk.Label(
            drop,
            text="Файл не выбран",
            bg="#161920",
            fg=MUTED,
            font=("Arial", 8)
        )

        self.image_label.pack(
            anchor="w",
            padx=9,
            pady=4
        )

        self.canvas = tk.Canvas(
            right,
            bg="#111317",
            highlightthickness=0
        )

        self.canvas.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

    def _action_button(self, parent, label, command, color):
        tk.Button(
            parent,
            text=label,
            command=command,
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief="flat",
            font=("Arial", 8, "bold")
        ).pack(
            fill="x",
            padx=12,
            pady=(5, 0),
            ipady=5
        )

    def _category_click(self, event, side):
        if not (event.state & 0x0004):
            other = 1 - side
            self.cat_lists[other].selection_clear(0, tk.END)

    def _selected_categories(self):
        selected = []

        for column, lb in enumerate(self.cat_lists):
            offset = column * 10

            for index in lb.curselection():
                absolute = offset + index

                if absolute < len(CATEGORIES):
                    selected.append(absolute)

        return sorted(set(selected))

    def _get_params(self):
        selected = self._selected_categories()

        if not selected:
            selected = [0]

        w, h = self.ratios.get(
            self.ratio_var.get(),
            (1080, 1920)
        )

        try:
            duration = int(self.dur_var.get())
        except ValueError:
            duration = 3

        return w, h, selected, duration

    def _pick_col(self, index):
        chosen = colorchooser.askcolor(
            initialcolor=_hex(self.colors[index]),
            title=f"Цвет {index + 1}"
        )[0]

        if chosen:
            rgb = tuple(int(v) for v in chosen)
            self.colors[index] = rgb

            self.col_btns[index].configure(
                bg=_hex(rgb),
                fg="black" if sum(rgb) > 380 else "white"
            )

            self._refresh_current()

    def _pick_bg(self):
        chosen = colorchooser.askcolor(
            initialcolor=_hex(self.bg_color),
            title="Цвет фона MP4"
        )[0]

        if chosen:
            self.bg_color = tuple(int(v) for v in chosen)

            self.bg_btn.configure(
                bg=_hex(self.bg_color),
                fg="black" if sum(self.bg_color) > 380 else "white"
            )

    def _refresh_current(self):
        if self.mode_var.get() == "anim":
            self.gen_anim()
        else:
            self._render_static(False)

    def _toggle_keep(self):
        img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get()

        if self.user_path:
            try:
                img_overlay.set_user_image(self.user_path)
                self._refresh_current()
            except Exception as exc:
                messagebox.showerror(
                    "Ошибка изображения",
                    str(exc)
                )

    def _load_user_img(self, path=None):
        if not path:
            path = filedialog.askopenfilename(
                filetypes=IMG_TYPES
            )

        if not path:
            return

        try:
            img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get()
            img_overlay.set_user_image(path)

            self.user_path = path

            self.image_label.configure(
                text="Загружено: " + path.split("/")[-1].split("\\")[-1]
            )

            self._clear_categories()

            image_category = min(19, len(CATEGORIES) - 1)
            self._select_category(image_category)

            self._render_static(True)

            self.status.configure(
                text="Картинка загружена."
            )

        except Exception as exc:
            messagebox.showerror(
                "Не удалось загрузить изображение",
                str(exc)
            )

    def _clear_categories(self):
        for lb in self.cat_lists:
            lb.selection_clear(0, tk.END)

    def _select_category(self, category):
        column = category // 10
        local_index = category % 10

        if column < len(self.cat_lists):
            self.cat_lists[column].selection_set(local_index)

    def generate(self):
        if self.busy:
            return

        self._render_static(True)

    def rnd_gen(self):
        if self.busy:
            return

        self._clear_categories()

        if self.user_path:
            available = list(range(min(19, len(CATEGORIES))))
            count = random.randint(0, 2)

            selected = random.sample(
                available,
                min(count, len(available))
            )

            selected.append(19)

        else:
            available = list(range(min(19, len(CATEGORIES))))
            count = random.randint(1, 3)

            selected = random.sample(
                available,
                count
            )

        for category in selected:
            self._select_category(category)

        for i in range(3):
            rgb = (
                random.randint(25, 255),
                random.randint(25, 255),
                random.randint(25, 255)
            )

            self.colors[i] = rgb

            self.col_btns[i].configure(
                bg=_hex(rgb),
                fg="black" if sum(rgb) > 380 else "white"
            )

        self.seed = random.randint(1, 999999)

        if self.mode_var.get() == "anim":
            self.gen_anim()
        else:
            self._render_static(False)

    def _render_static(self, new_seed=True):
        if self.busy:
            return

        if new_seed:
            self.seed = random.randint(1, 999999)

        self.anim_run = False
        self.mode_var.set("static")

        w, h, categories, _ = self._get_params()

        try:
            self._close_frames()

            self.image = compose_frame(
                w,
                h,
                categories,
                self.seed,
                self.colors,
                0.5,
                False
            )

            self._show_img(self.image)

            self.status.configure(
                text=f"Готово. Seed: {self.seed}"
            )

        except Exception as exc:
            self.image = None
            self.status.configure(
                text="Ошибка генерации."
            )

            messagebox.showerror(
                "Ошибка генерации",
                str(exc)
            )

    def gen_anim(self):
        if self.busy:
            return

        self.anim_run = False
        self.mode_var.set("anim")
        self.busy = True

        self._close_frames()

        self.status.configure(
            text="Создаю превью анимации..."
        )

        w, h, categories, duration = self._get_params()
        seed = self.seed
        colors = list(self.colors)

        def worker():
            try:
                frames = render_animation_frames(
                    max(1, w // 2),
                    max(1, h // 2),
                    categories,
                    seed,
                    colors,
                    duration
                )

                def finish():
                    self.frames = frames
                    self.image = None
                    self.anim_idx = 0
                    self.busy = False
                    self.anim_run = True

                    self.status.configure(
                        text=f"Анимация готова: {duration} сек."
                    )

                    self._tick()

                self.root.after(0, finish)

            except Exception as exc:
                def fail(error=str(exc)):
                    self.busy = False
                    self.anim_run = False

                    self.status.configure(
                        text="Ошибка анимации."
                    )

                    messagebox.showerror(
                        "Ошибка анимации",
                        error
                    )

                self.root.after(0, fail)

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def _tick(self):
        if not self.anim_run or not self.frames:
            return

        try:
            self._show_img(
                self.frames[self.anim_idx]
            )

            self.anim_idx = (
                self.anim_idx + 1
            ) % len(self.frames)

            self.root.after(
                42,
                self._tick
            )

        except Exception as exc:
            self.anim_run = False

            self.status.configure(
                text="Ошибка воспроизведения."
            )

            messagebox.showerror(
                "Ошибка превью",
                str(exc)
            )

    def _show_img(self, pil_image):
        self.root.update_idletasks()

        cw = max(240, self.canvas.winfo_width())
        ch = max(240, self.canvas.winfo_height())

        preview = make_preview_image(
            pil_image,
            cw,
            ch
        )

        self.photo = ImageTk.PhotoImage(preview)

        self.canvas.delete("all")

        self.canvas.create_image(
            cw // 2,
            ch // 2,
            image=self.photo,
            anchor="center"
        )

    def save_res(self):
        if self.busy:
            messagebox.showinfo(
                "Подождите",
                "Дождитесь окончания создания анимации."
            )
            return

        w, h, categories, duration = self._get_params()

        if self.mode_var.get() == "anim":
            path = filedialog.asksaveasfilename(
                defaultextension=".gif",
                filetypes=[
                    ("GIF — анимация", "*.gif"),
                    ("MOV — ProRes 4444 alpha", "*.mov"),
                    ("WebM — VP9 alpha", "*.webm"),
                    ("MP4", "*.mp4"),
                    ("PNG Sequence", "*.png_seq"),
                ]
            )

            if not path:
                return

            self.status.configure(
                text="Подготовка HD-экспорта..."
            )

            try:
                run_export_thread(
                    self,
                    w,
                    h,
                    categories,
                    duration,
                    path
                )

            except Exception as exc:
                messagebox.showerror(
                    "Ошибка экспорта",
                    str(exc)
                )

        else:
            path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[
                    ("PNG", "*.png")
                ]
            )

            if not path:
                return

            try:
                self.anim_run = False
                self._close_frames()

                self.status.configure(
                    text="Создаю PNG..."
                )

                # Создаём актуальное изображение в полном разрешении.
                self.image = compose_frame(
                    w,
                    h,
                    categories,
                    self.seed,
                    self.colors,
                    0.5,
                    False
                )

                self._show_img(self.image)
                self.image.save(path, format="PNG")

                self.status.configure(
                    text="PNG сохранён."
                )

            except Exception as exc:
                messagebox.showerror(
                    "Ошибка сохранения",
                    str(exc)
                )

                self.status.configure(
                    text="Ошибка сохранения PNG."
                )


if __name__ == "__main__":
    root = tk.Tk()
    app = OverlayMachine(root)
    root.mainloop()
