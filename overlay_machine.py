import os
import random
import threading
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser
from PIL import Image, ImageTk
from generator import CATEGORIES, compose_frame
from exporter import make_preview_image, render_animation_frames, export_animation
import img_overlay

try:
    import windnd
except Exception:
    windnd = None

IMG_TYPES = [("Все картинки", "*.jpg *.jpeg *.png *.webp *.gif *.bmp *.tiff *.tif *.tga *.psd *.ico *.avif *.heic *.heif"), ("Все файлы", "*.*")]

class CompositeFrames:
    def __init__(self, frames, background):
        self.frames, self.background = frames, background
    def __len__(self): return len(self.frames)
    def __getitem__(self, index):
        frame = self.frames[index].convert("RGBA")
        return Image.alpha_composite(Image.new("RGBA", frame.size, self.background), frame)

class OverlayMachine:
    def __init__(self, root):
        self.root = root
        self.root.title("OVERLAY MACHINE")
        self.root.geometry("1120x820")
        self.root.configure(bg="#17191e")
        self.seed = random.randint(1, 999999)
        self.image, self.frames, self.photo, self.user_path = None, [], None, None
        self.anim_idx, self.anim_run, self.busy = 0, False, False
        self.colors, self.bg_color = [(255, 255, 255), (255, 70, 70), (30, 30, 30)], (20, 20, 20)
        self.ratios = {"9:16 — Вертикальный (1080x1920 Shorts)": (1080, 1920), "16:9 — Горизонтальный (1920x1080)": (1920, 1080), "1:1 — Квадрат (1080x1080)": (1080, 1080), "4:5 — Портрет (1080x1350)": (1080, 1350)}
        self._build_ui()
        if windnd:
            windnd.hook_dropfiles(self.root, func=lambda f: self._load_user_img(f[0].decode("mbcs", errors="ignore") if isinstance(f[0], bytes) else str(f[0])))

    def _build_ui(self):
        main = tk.Frame(self.root, bg="#17191e"); main.pack(fill="both", expand=True, padx=16, pady=12)
        left = tk.Frame(main, bg="#20232a", width=350); left.pack(side="left", fill="y", padx=(0, 14)); left.pack_propagate(False)
        right = tk.Frame(main, bg="#20232a"); right.pack(side="right", fill="both", expand=True)

        tk.Label(left, text="1. Категории (Ctrl для нескольких):", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        self.cat_list = tk.Listbox(left, selectmode=tk.MULTIPLE, height=9, bg="#14161b", fg="#f0f0f0", selectbackground="#3b82f6", relief="flat", font=("Arial", 9), exportselection=False)
        self.cat_list.pack(fill="x", padx=12)
        for c in CATEGORIES: self.cat_list.insert(tk.END, c)
        self.cat_list.selection_set(0)

        tk.Label(left, text="2. Цвета элементов и фон MP4:", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        cf = tk.Frame(left, bg="#20232a"); cf.pack(fill="x", padx=12)
        for i in range(3):
            tk.Button(cf, text=f"Цвет {i+1}", command=lambda idx=i: self._pick_col(idx), bg="#343943", fg="white", relief="flat").pack(side="left", fill="x", expand=True, padx=2)
        tk.Button(cf, text="Фон MP4", command=self._pick_bg, bg="#343943", fg="white", relief="flat").pack(side="left", fill="x", expand=True, padx=2)

        tk.Label(left, text="3. Размер кадра и длительность:", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        self.ratio_var = tk.StringVar(value="9:16 — Вертикальный (1080x1920 Shorts)")
        ttk.Combobox(left, textvariable=self.ratio_var, values=list(self.ratios.keys()), state="readonly").pack(fill="x", padx=12)
        self.dur_var = tk.StringVar(value="3")
        ttk.Combobox(left, textvariable=self.dur_var, values=["3", "5", "10", "15"], state="readonly").pack(fill="x", padx=12, pady=(4, 0))

        tk.Button(left, text="6. GENERATE (Создать)", command=self.gen_static, bg="#3b82f6", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=12, pady=(10, 4))
        tk.Button(left, text="7. ANIMATE (Анимировать)", command=self.gen_anim, bg="#7c3aed", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=12, pady=(0, 4))
        tk.Button(left, text="8. SAVE (Сохранить)", command=self.save_res, bg="#10b981", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=12, pady=(0, 4))
        tk.Button(left, text="⚡ RANDOM (Случайный вариант)", command=self.rnd_gen, bg="#dc2626", fg="white", relief="flat", font=("Arial", 9, "bold")).pack(fill="x", padx=12, pady=(0, 4))
        self.status = tk.Label(left, text="Готов к работе.", bg="#20232a", fg="#9ca3af", font=("Arial", 8)); self.status.pack(anchor="w", padx=12, pady=(2, 6))

        drop = tk.Frame(left, bg="#161920", highlightbackground="#334155", highlightthickness=1); drop.pack(fill="both", expand=True, padx=12, pady=(2, 10))
        tk.Button(drop, text="+ КИНЬ КАРТИНКУ (JPG/PNG/PSD/WEBP...)", command=self._load_user_img, bg="#0f766e", fg="white", relief="flat", font=("Arial", 8, "bold"), height=2).pack(fill="x", padx=8, pady=(8, 4))
        self.keep_var = tk.BooleanVar(value=False)
        tk.Checkbutton(drop, text="Исходное положение (иначе — рандомное движение)", variable=self.keep_var, command=self._toggle_keep, bg="#161920", fg="#cbd5e1", selectcolor="#0f172a", activebackground="#161920", font=("Arial", 8)).pack(anchor="w", padx=8)
        tk.Label(drop, text="Поддержка Drag & Drop любых картинок в окно", bg="#161920", fg="#64748b", font=("Arial", 7)).pack(anchor="w", padx=8, pady=(2, 0))

        self.canvas = tk.Canvas(right, bg="#111317", highlightthickness=0); self.canvas.pack(fill="both", expand=True, padx=14, pady=14)

    def _pick_col(self, i):
        c = colorchooser.askcolor()[0]
        if c: self.colors[i] = tuple(map(int, c))

    def _pick_bg(self):
        c = colorchooser.askcolor()[0]
        if c: self.bg_color = tuple(map(int, c))

    def _toggle_keep(self):
        img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get()
        if self.user_path: img_overlay.set_user_image(self.user_path); self.gen_static()

    def _load_user_img(self, path=None):
        if not path: path = filedialog.askopenfilename(filetypes=IMG_TYPES)
        if not path: return
        self.user_path = path; img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get(); img_overlay.set_user_image(path)
        self.cat_list.selection_clear(0, tk.END); self.cat_list.selection_set(len(CATEGORIES) - 1); self.seed = random.randint(1, 999999)
        self.status.configure(text=f"Картинка: {os.path.basename(path)} (фон удалён)"); self.gen_static()

    def rnd_gen(self):
        self.seed = random.randint(1, 999999)
        if self.frames: self.gen_anim()
        else: self.gen_static()

    def _get_params(self):
        sel = list(self.cat_list.curselection())
        return (*self.ratios.get(self.ratio_var.get(), (1080, 1920)), sel if sel else list((0,)), int(self.dur_var.get()))

    def gen_static(self):
        self.anim_run = False; w, h, cats, _ = self._get_params(); self.frames = []
        self.image = compose_frame(w, h, cats, self.seed, self.colors, 0.5, False); self._show_img(make_preview_image(self.image))

    def gen_anim(self):
        if self.busy: return
        self.busy, self.anim_run = True, False; self.status.configure(text="Рендер анимации..."); w, h, cats, dur = self._get_params()
        def w_fn():
            fr = render_animation_frames(w, h, cats, self.seed, self.colors, dur, 24)
            self.frames, self.image, self.busy, self.anim_idx, self.anim_run = fr, None, False, 0, True
            self.root.after(0, lambda: self.status.configure(text="Анимация готова!")); self.root.after(0, self._tick)
        threading.Thread(target=w_fn, daemon=True).start()

    def _tick(self):
        if not self.anim_run or not self.frames: return
        self._show_img(make_preview_image(self.frames[self.anim_idx])); self.anim_idx = (self.anim_idx + 1) % len(self.frames); self.root.after(42, self._tick)

    def _show_img(self, pil_im):
        cw, ch = max(100, self.canvas.winfo_width()), max(100, self.canvas.winfo_height()); im = pil_im.copy(); im.thumbnail((cw - 20, ch - 20), Image.Resampling.BILINEAR)
        self.photo = ImageTk.PhotoImage(im); self.canvas.delete("all"); self.canvas.create_image(cw // 2, ch // 2, image=self.photo, anchor="center")

    def save_res(self):
        if self.frames:
            p = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[("MOV с прозрачностью", "*.mov"), ("MP4", "*.mp4"), ("PNG sequence", "*.png_seq")])
            if not p: return
            self.status.configure(text="Экспорт..."); fr = CompositeFrames(self.frames, (*self.bg_color, 255)) if p.lower().endswith(".mp4") else self.frames
            threading.Thread(target=lambda: (export_animation(fr, p), self.root.after(0, lambda: self.status.configure(text="Экспорт завершён!"))), daemon=True).start()
        elif self.image is not None:
            p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG с прозрачностью", "*.png")])
            if p: self.image.save(p, "PNG"); self.status.configure(text="PNG сохранён!")

if __name__ == "__main__":
    root = tk.Tk(); OverlayMachine(root); root.mainloop()
