import random
import threading
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk
from generator import CATEGORIES, compose_frame
from exporter import render_animation_frames, export_animation

RESOLUTIONS = {
    "9:16 — Вертикальный (1080x1920 Shorts)": (1080, 1920),
    "16:9 — Горизонтальный (1920x1080 FullHD)": (1920, 1080),
    "1:1 — Квадратный (1080x1080)": (1080, 1080),
    "4:5 — Вертикальный (1080x1350)": (1080, 1350),
    "Пользовательский размер": None
}

class OverlayMachineApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OVERLAY MACHINE")
        self.root.geometry("1040x790")
        self.root.configure(bg="#18181b")
        self.selected_colors = [(255, 255, 255), (255, 255, 255), (255, 255, 255)]
        self.current_image = None
        self.animation_frames = []
        self.preview_anim_running = False
        self.preview_frame_idx = 0
        self.last_seed = random.randint(1, 999999)
        self.is_busy = False
        self._build_ui()

    def _build_ui(self):
        ttk.Style().theme_use("clam")
        left = tk.Frame(self.root, bg="#27272a", width=360, padx=15, pady=10)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)

        tk.Label(left, text="OVERLAY MACHINE", font=("Arial", 15, "bold"), bg="#27272a", fg="#f43f5e").pack(anchor="w", pady=(0, 6))
        tk.Label(left, text="1. Категории (можно выбрать несколько):", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w")

        self.cat_listbox = tk.Listbox(left, selectmode=tk.MULTIPLE, height=9, bg="#18181b", fg="white",
                                      selectbackground="#3b82f6", borderwidth=1, highlightthickness=0, exportselection=False)
        for cat in CATEGORIES:
            self.cat_listbox.insert(tk.END, cat)
        self.cat_listbox.selection_set(0)
        self.cat_listbox.pack(fill=tk.X, pady=(2, 6))

        tk.Label(left, text="2. Цвета элементов:", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        c_frame = tk.Frame(left, bg="#27272a")
        c_frame.pack(fill=tk.X, pady=(2, 6))
        self.color_buttons = []
        for i in range(3):
            btn = tk.Button(c_frame, bg="#%02x%02x%02x" % self.selected_colors[i], width=7, command=lambda idx=i: self._pick_color(idx))
            btn.pack(side=tk.LEFT, padx=(0, 6))
            self.color_buttons.append(btn)

        tk.Label(left, text="3. Размер кадра:", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        self.res_var = tk.StringVar(value=list(RESOLUTIONS.keys())[0])
        res_cb = ttk.Combobox(left, textvariable=self.res_var, values=list(RESOLUTIONS.keys()), state="readonly")
        res_cb.pack(fill=tk.X, pady=(2, 4))
        res_cb.bind("<<ComboboxSelected>>", self._toggle_custom_res)

        self.custom_frame = tk.Frame(left, bg="#27272a")
        tk.Label(self.custom_frame, text="Ш:", bg="#27272a", fg="#a1a1aa").pack(side=tk.LEFT)
        self.custom_w = tk.Entry(self.custom_frame, width=6)
        self.custom_w.insert(0, "1080")
        self.custom_w.pack(side=tk.LEFT, padx=4)
        tk.Label(self.custom_frame, text="В:", bg="#27272a", fg="#a1a1aa").pack(side=tk.LEFT)
        self.custom_h = tk.Entry(self.custom_frame, width=6)
        self.custom_h.insert(0, "1920")
        self.custom_h.pack(side=tk.LEFT, padx=4)

        tk.Label(left, text="4. Тип оверлея:", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", pady=(4, 0))
        self.mode_var = tk.StringVar(value="static")
        tk.Radiobutton(left, text="Статичный (PNG)", variable=self.mode_var, value="static", bg="#27272a", fg="white", selectcolor="#3f3f46").pack(anchor="w")
        tk.Radiobutton(left, text="Анимированный (Видео)", variable=self.mode_var, value="anim", bg="#27272a", fg="white", selectcolor="#3f3f46").pack(anchor="w")

        tk.Label(left, text="5. Длительность анимации (сек):", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", pady=(4, 0))
        self.dur_var = tk.StringVar(value="3")
        ttk.Combobox(left, textvariable=self.dur_var, values=["3", "5", "10", "15"], state="readonly").pack(fill=tk.X, pady=(2, 8))

        tk.Button(left, text="6. GENERATE (Создать)", bg="#3b82f6", fg="white", font=("Arial", 10, "bold"), height=2, command=self.generate_static).pack(fill=tk.X, pady=2)
        tk.Button(left, text="7. ANIMATE (Анимировать)", bg="#8b5cf6", fg="white", font=("Arial", 10, "bold"), height=2, command=self.generate_animation).pack(fill=tk.X, pady=2)
        tk.Button(left, text="8. SAVE (Сохранить)", bg="#10b981", fg="white", font=("Arial", 10, "bold"), height=2, command=self.save_result).pack(fill=tk.X, pady=2)

        self.status = tk.Label(left, text="Готов к работе.", bg="#27272a", fg="#a1a1aa", wraplength=320, justify="left", font=("Arial", 9))
        self.status.pack(anchor="w", pady=(6, 0))

        right = tk.Frame(self.root, bg="#18181b")
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=15, pady=15)
        self.canvas = tk.Canvas(right, bg="#121214", highlightthickness=1, highlightbackground="#3f3f46")
        self.canvas.pack(fill=tk.BOTH, expand=True)

    def _pick_color(self, idx):
        c = colorchooser.askcolor(initialcolor="#%02x%02x%02x" % self.selected_colors[idx])[0]
        if c:
            rgb = (int(c[0]), int(c[1]), int(c[2]))
            self.selected_colors[idx] = rgb
            self.color_buttons[idx].configure(bg="#%02x%02x%02x" % rgb)

    def _toggle_custom_res(self, event=None):
        if self.res_var.get() == "Пользовательский размер":
            self.custom_frame.pack(fill=tk.X, pady=4)
        else:
            self.custom_frame.pack_forget()

    def _get_resolution(self):
        preset = RESOLUTIONS[self.res_var.get()]
        if preset:
            return preset
        try:
            w, h = max(128, min(3840, int(self.custom_w.get()))), max(128, min(3840, int(self.custom_h.get())))
            return (w - (w % 2), h - (h % 2))
        except ValueError:
            return (1080, 1920)

    def _show_preview(self, pil_img):
        cw, ch = max(220, self.canvas.winfo_width()), max(220, self.canvas.winfo_height())
        img_copy = pil_img.copy()
        img_copy.thumbnail((cw - 24, ch - 24), Image.Resampling.BILINEAR)
        pw, ph = img_copy.size
        checker = Image.new("RGBA", (pw, ph), (42, 42, 48, 255))
        cdraw = ImageDraw.Draw(checker)
        for y in range(0, ph, 16):
            for x in range(0, pw, 16):
                if (x // 16 + y // 16) % 2 == 0:
                    cdraw.rectangle([x, y, x + 16, y + 16], fill=(64, 64, 72, 255))
        self.tk_img = ImageTk.PhotoImage(Image.alpha_composite(checker, img_copy))
        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, image=self.tk_img, anchor="center")

    def generate_static(self):
        if self.is_busy:
            return
        self.preview_anim_running = False
        self.animation_frames = []
        w, h = self._get_resolution()
        cats = list(self.cat_listbox.curselection()) or [0]
        self.last_seed = random.randint(1, 999999)
        self.current_image = compose_frame(w, h, cats, self.last_seed, self.selected_colors, 0.5, False)
        self._show_preview(self.current_image)
        self.status.configure(text=f"Кадр {w}x{h} готов. Нажмите SAVE или ANIMATE.")

    def generate_animation(self):
        if self.is_busy:
            return
        self.is_busy = True
        self.preview_anim_running = False
        w, h = self._get_resolution()
        cats = list(self.cat_listbox.curselection()) or [0]
        dur = int(self.dur_var.get())
        seed = self.last_seed if self.current_image else random.randint(1, 999999)
        self.status.configure(text=f"Лёгкий рендер ({dur} сек)...")
        threading.Thread(target=self._anim_worker, args=(w, h, cats, seed, dur), daemon=True).start()

    def _anim_worker(self, w, h, cats, seed, dur):
        frames = render_animation_frames(w, h, cats, seed, self.selected_colors, dur)
        self.animation_frames = frames
        self.current_image = frames[0]
        self.preview_frame_idx = 0
        self.preview_anim_running = True
        self.is_busy = False
        self.root.after(0, self._play_loop)
        self.root.after(0, lambda: self.status.configure(text=f"Анимация готова ({dur} сек). Нажмите SAVE."))

    def _play_loop(self):
        if not self.preview_anim_running or not self.animation_frames:
            return
        self._show_preview(self.animation_frames[self.preview_frame_idx])
        self.preview_frame_idx = (self.preview_frame_idx + 1) % len(self.animation_frames)
        self.root.after(42, self._play_loop)

    def save_result(self):
        if self.is_busy:
            return
        if not self.current_image and not self.animation_frames:
            messagebox.showwarning("Нет данных", "Сначала нажмите GENERATE или ANIMATE.")
            return
        if not self.animation_frames:
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG с прозрачностью", "*.png")])
            if path:
                self.current_image.save(path, "PNG")
                self.status.configure(text="PNG сохранён!")
            return
        path = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[
            ("MOV с альфа-каналом", "*.mov"), ("WebM с альфа-каналом", "*.webm"),
            ("MP4 без прозрачности", "*.mp4"), ("Последовательность PNG", "*.png_seq")
        ])
        if path:
            self.is_busy = True
            self.status.configure(text="Экспорт видео... Подождите.")
            threading.Thread(target=self._save_worker, args=(path,), daemon=True).start()

    def _save_worker(self, path):
        msg = export_animation(self.animation_frames, path)
        self.is_busy = False
