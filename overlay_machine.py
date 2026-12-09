
import os
import random
import threading
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox

from PIL import Image, ImageTk

from generator import CATEGORIES, compose_frame
from exporter import make_preview_image, render_animation_frames, export_animation
import img_overlay

try:
    import windnd
except Exception:
    windnd = None


IMG_TYPES = [
    ("Все картинки", "*.jpg *.jpeg *.png *.webp *.gif *.bmp *.tiff *.tif *.tga *.psd *.ico *.avif *.heic *.heif"),
    ("Все файлы", "*.*")
]


class CompositeFrames:
    def __init__(self, frames, background):
        self.frames = frames
        self.background = background

    def __len__(self):
        return len(self.frames)

    def __getitem__(self, index):
        frame = self.frames[index].convert("RGBA")
        bg = Image.new("RGBA", frame.size, self.background)
        return Image.alpha_composite(bg, frame)


class OverlayMachine:

    def __init__(self, root):
        self.root = root
        self.root.title("OVERLAY MACHINE")
        self.root.geometry("1160x980")
        self.root.configure(bg="#17191e")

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
            (255, 70, 70),
            (30, 30, 30)
        ]

        self.bg_color = (20, 20, 20)

        self.ratios = {
            "9:16 — Вертикальный (1080x1920 Shorts)": (1080, 1920),
            "16:9 — Горизонтальный (1920x1080)": (1920, 1080),
            "1:1 — Квадрат (1080x1080)": (1080, 1080),
            "4:5 — Портрет (1080x1350)": (1080, 1350)
        }

        self._build_ui()

        if windnd:
            try:
                windnd.hook_dropfiles(
                    self.root,
                    func=lambda f: self._load_user_img(
                        f[0].decode("mbcs", errors="ignore")
                        if isinstance(f[0], bytes)
                        else str(f[0])
                    )
                )
            except Exception:
                pass

    def _build_ui(self):

        main = tk.Frame(self.root, bg="#17191e")
        main.pack(fill="both", expand=True, padx=14, pady=10)

        left = tk.Frame(main, bg="#20232a", width=360)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        right = tk.Frame(main, bg="#20232a")
        right.pack(side="right", fill="both", expand=True)

        tk.Label(
            left,
            text="1. Категории (Ctrl для нескольких):",
            bg="#20232a",
            fg="white",
            font=("Arial", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(6, 2))

        self.cat_list = tk.Listbox(
            left,
            selectmode=tk.MULTIPLE,
            height=20,
            bg="#14161b",
            fg="#f0f0f0",
            selectbackground="#3b82f6",
            relief="flat",
            font=("Arial", 9),
            exportselection=False
        )
        self.cat_list.pack(fill="x", padx=12)

        for category in CATEGORIES:
            self.cat_list.insert(tk.END, category)

        self.cat_list.selection_set(0)

        tk.Label(
            left,
            text="2. Цвета элементов и фон MP4:",
            bg="#20232a",
            fg="white",
            font=("Arial", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(6, 2))

        cf = tk.Frame(left, bg="#20232a")
        cf.pack(fill="x", padx=12)

        for i in range(3):
            tk.Button(
                cf,
                text=f"Цвет {i+1}",
                command=lambda idx=i: self._pick_col(idx),
                bg="#343943",
                fg="white",
                relief="flat"
            ).pack(side="left", fill="x", expand=True, padx=2)

        tk.Button(
            cf,
            text="Фон MP4",
            command=self._pick_bg,
            bg="#343943",
            fg="white",
            relief="flat"
        ).pack(side="left", fill="x", expand=True, padx=2)

        tk.Label(
            left,
            text="3. Размер кадра и длительность:",
            bg="#20232a",
            fg="white",
            font=("Arial", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(6, 2))

        self.ratio_var = tk.StringVar(
            value="9:16 — Вертикальный (1080x1920 Shorts)"
        )

        ttk.Combobox(
            left,
            textvariable=self.ratio_var,
            values=list(self.ratios.keys()),
            state="readonly"
        ).pack(fill="x", padx=12)

        self.dur_var = tk.StringVar(value="3")

        ttk.Combobox(
            left,
            textvariable=self.dur_var,
            values=["3", "5", "10", "15"],
            state="readonly"
        ).pack(fill="x", padx=12, pady=(4, 0))

        tk.Button(
            left,
            text="6. GENERATE (Создать)",
            command=self.gen_static,
            bg="#3b82f6",
            fg="white",
            relief="flat",
            font=("Arial", 9, "bold")
        ).pack(fill="x", padx=12, pady=(8, 3), ipady=4)

        tk.Button(
            left,
            text="7. ANIMATE (Анимировать)",
            command=self.gen_anim,
            bg="#7c3aed",
            fg="white",
            relief="flat",
            font=("Arial", 9, "bold")
        ).pack(fill="x", padx=12, pady=(0, 3), ipady=4)

        tk.Button(
            left,
            text="8. SAVE (Сохранить)",
            command=self.save_res,
            bg="#10b981",
            fg="white",
            relief="flat",
            font=("Arial", 9, "bold")
        ).pack(fill="x", padx=12, pady=(0, 3), ipady=4)

        tk.Button(
            left,
            text="⚡ RANDOM (Случайный вариант)",
            command=self.rnd_gen,
            bg="#dc2626",
            fg="white",
            relief="flat",
            font=("Arial", 9, "bold")
        ).pack(fill="x", padx=12, pady=(0, 3), ipady=2)

        self.status = tk.Label(
            left,
            text="Готов к работе.",
            bg="#20232a",
            fg="#9ca3af",
            font=("Arial", 8),
            wraplength=330,
            justify="left"
        )
        self.status.pack(anchor="w", padx=12, pady=(1, 4))

        drop = tk.Frame(
            left,
            bg="#161920",
            highlightbackground="#334155",
            highlightthickness=1
        )
        drop.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        tk.Button(
            drop,
            text="+ КИНЬ КАРТИНКУ (JPG/PNG/PSD/WEBP...)",
            command=self._load_user_img,
            bg="#0f766e",
            fg="white",
            relief="flat",
            font=("Arial", 8, "bold")
        ).pack(fill="x", padx=8, pady=(6, 3), ipady=3)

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
        ).pack(anchor="w", padx=8)

        self.canvas = tk.Canvas(
            right,
            bg="#111317",
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True, padx=14, pady=14)

        self.root.after(150, self.gen_static)

    def _pick_col(self, i):
        c = colorchooser.askcolor()[0]
        if c:
            self.colors[i] = tuple(map(int, c))

    def _pick_bg(self):
        c = colorchooser.askcolor()[0]
        if c:
            self.bg_color = tuple(map(int, c))

    def _toggle_keep(self):
        img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get()

        if self.user_path:
            img_overlay.set_user_image(self.user_path)
            self.gen_static()

    def _load_user_img(self, path=None):

        if self.busy:
            return

        if not path:
            path = filedialog.askopenfilename(filetypes=IMG_TYPES)

        if not path:
            return

        try:
            img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get()
            img_overlay.set_user_image(path)

            self.user_path = path

            self.cat_list.selection_clear(0, tk.END)
            self.cat_list.selection_set(len(CATEGORIES) - 1)

            self.seed = random.randint(1, 999999)

            self.status.configure(
                text=f"Картинка: {os.path.basename(path)}"
            )

            self.gen_static()

        except Exception as e:
            messagebox.showerror("Ошибка изображения", str(e))

    def _get_params(self):

        selected = list(self.cat_list.curselection())

        if not selected:
            selected = [0]

        w, h = self.ratios.get(
            self.ratio_var.get(),
            (1080, 1920)
        )

        duration = int(self.dur_var.get())

        return w, h, selected, duration

    def gen_static(self):

        if self.busy:
            return

        try:
            self.anim_run = False

            w, h, cats, _ = self._get_params()

            self.frames = []

            self.seed = random.randint(1, 999999)

            self.image = compose_frame(
                w, h, cats,
                self.seed,
                self.colors,
                0.5,
                False
            )

            self._show_img(self.image)

            self.status.configure(
                text=f"Статичный оверлей готов: {w}x{h}"
            )

        except Exception as e:
            self.status.configure(text="Ошибка генерации.")
            messagebox.showerror("Ошибка генерации", str(e))

    def gen_anim(self):

        if self.busy:
            return

        try:
            w, h, cats, duration = self._get_params()

            seed = self.seed
            colors = list(self.colors)

            self.busy = True
            self.anim_run = False

            self.status.configure(text="Рендер анимации...")

            threading.Thread(
                target=self._animation_worker,
                args=(w, h, cats, duration, seed, colors),
                daemon=True
            ).start()

        except Exception as e:
            self.busy = False
            messagebox.showerror("Ошибка", str(e))

    def _animation_worker(self, w, h, cats, duration, seed, colors):

        try:
            frames = render_animation_frames(
                w, h, cats, seed, colors, duration
            )

            self.root.after(
                0,
                lambda: self._animation_done(frames, duration)
            )

        except Exception as e:
            error = str(e)

            self.root.after(
                0,
                lambda: self._animation_error(error)
            )

    def _animation_done(self, frames, duration):

        self.frames = frames
        self.image = None
        self.anim_idx = 0
        self.busy = False
        self.anim_run = True

        self.status.configure(
            text=f"Анимация готова! {duration} сек."
        )

        self._tick()

    def _animation_error(self, error):

        self.busy = False
        self.anim_run = False

        self.status.configure(text="Ошибка рендеринга анимации.")

        messagebox.showerror(
            "Ошибка анимации",
            error
        )

    def _tick(self):

        if not self.anim_run or not self.frames:
            return

        self._show_img(self.frames[self.anim_idx])

        self.anim_idx = (
            self.anim_idx + 1
        ) % len(self.frames)

        self.root.after(42, self._tick)

    def _show_img(self, pil_im):

        cw = max(240, self.canvas.winfo_width())
        ch = max(240, self.canvas.winfo_height())

        self.photo = ImageTk.PhotoImage(
            make_preview_image(pil_im, cw, ch)
        )

        self.canvas.delete("all")

        self.canvas.create_image(
            cw // 2,
            ch // 2,
            image=self.photo,
            anchor="center"
        )

    def rnd_gen(self):

        if self.busy:
            return

        self.seed = random.randint(1, 999999)

        if self.frames:
            self.gen_anim()
        else:
            self.gen_static()

    def save_res(self):

        if self.busy:
            return

        if self.frames:

            path = filedialog.asksaveasfilename(
                defaultextension=".mov",
                filetypes=[
                    ("MOV с прозрачностью", "*.mov"),
                    ("WebM с прозрачностью", "*.webm"),
                    ("MP4", "*.mp4"),
                    ("PNG sequence", "*.png_seq")
                ]
            )

            if not path:
                return

            frames = self.frames

            if path.lower().endswith(".mp4"):
                frames = CompositeFrames(
                    frames,
                    (*self.bg_color, 255)
                )

            self.busy = True
            self.status.configure(text="Экспорт видео...")

            threading.Thread(
                target=self._export_worker,
                args=(frames, path),
                daemon=True
            ).start()

        elif self.image is not None:

            path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[
                    ("PNG с прозрачностью", "*.png")
                ]
            )

            if not path:
                return

            try:
                self.image.save(path, "PNG")
                self.status.configure(text="PNG успешно сохранён!")

            except Exception as e:
                messagebox.showerror("Ошибка сохранения", str(e))

    def _export_worker(self, frames, path):

        try:
            result = export_animation(frames, path)

            self.root.after(
                0,
                lambda: self._export_done(result, None)
            )

        except Exception as e:
            error = str(e)

            self.root.after(
                0,
                lambda: self._export_done(None, error)
            )

    def _export_done(self, result, error):

        self.busy = False

        if error:
            self.status.configure(text="Ошибка экспорта.")

            messagebox.showerror(
                "Ошибка экспорта",
                error
            )
        else:
            self.status.configure(text=result)
            messagebox.showinfo("OVERLAY MACHINE", result)


if __name__ == "__main__":

    root = tk.Tk()

    app = OverlayMachine(root)

    root.mainloop()
