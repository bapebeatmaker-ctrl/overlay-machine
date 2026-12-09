import os, random, threading, tkinter as tk
from tkinter import ttk, filedialog, colorchooser
from PIL import Image, ImageTk
from generator import CATEGORIES, compose_frame
from exporter import make_preview_image, render_animation_frames
from save_helper import run_export_thread
import img_overlay

try: import windnd
except Exception: windnd = None

IMG_TYPES = [("Images", "*.jpg *.jpeg *.png *.webp *.gif *.bmp *.tiff *.psd"), ("All", "*.*")]
def _hex(rgb): return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"

class OverlayMachine:
    def __init__(self, root):
        self.root = root; self.root.title("OVERLAY MACHINE"); self.root.geometry("1160x1040"); self.root.configure(bg="#17191e")
        self.seed = random.randint(1, 999999); self.image, self.frames, self.photo, self.user_path = None, [], None, None
        self.anim_idx, self.anim_run, self.busy = 0, False, False
        self.colors, self.bg_color = [(255, 255, 255), (239, 68, 68), (30, 30, 35)], (20, 20, 20)
        self.ratios = {"9:16 — Вертикальный (1080x1920 Shorts)": (1080, 1920), "16:9 — Горизонтальный (1920x1080)": (1920, 1080), "1:1 — Квадрат (1080x1080)": (1080, 1080), "4:5 — Портрет (1080x1350)": (1080, 1350)}
        self._build_ui()
        if windnd: windnd.hook_dropfiles(self.root, func=lambda f: self._load_user_img(f[0].decode("mbcs", errors="ignore") if isinstance(f[0], bytes) else str(f[0])))

    def _build_ui(self):
        main = tk.Frame(self.root, bg="#17191e"); main.pack(fill="both", expand=True, padx=14, pady=10)
        left = tk.Frame(main, bg="#20232a", width=360); left.pack(side="left", fill="y", padx=(0, 12)); left.pack_propagate(False)
        right = tk.Frame(main, bg="#20232a"); right.pack(side="right", fill="both", expand=True)
        tk.Label(left, text="OVERLAY MACHINE", bg="#20232a", fg="#ef4444", font=("Arial", 14, "bold")).pack(anchor="w", padx=12, pady=(6, 4))
        tk.Label(left, text="1. Категории (Ctrl для нескольких):", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12)
        self.cat_list = tk.Listbox(left, selectmode=tk.EXTENDED, height=20, bg="#14161b", fg="#f0f0f0", selectbackground="#3b82f6", relief="flat", font=("Arial", 9), exportselection=False)
        self.cat_list.pack(fill="x", padx=12); [self.cat_list.insert(tk.END, c) for c in CATEGORIES]; self.cat_list.selection_set(0)
        tk.Label(left, text="2. Цвета элементов и фон MP4:", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(5, 2))
        cf = tk.Frame(left, bg="#20232a"); cf.pack(fill="x", padx=12); self.col_btns = []
        for i in range(3):
            b = tk.Button(cf, text="", command=lambda idx=i: self._pick_col(idx), bg=_hex(self.colors[i]), relief="flat", height=1)
            b.pack(side="left", fill="x", expand=True, padx=2, ipady=4); self.col_btns.append(b)
        self.bg_btn = tk.Button(cf, text="Фон", command=self._pick_bg, bg=_hex(self.bg_color), fg="white", relief="flat", font=("Arial", 8, "bold"))
        self.bg_btn.pack(side="left", fill="x", expand=True, padx=2, ipady=3)
        tk.Label(left, text="3. Размер кадра:", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(4, 1))
        self.ratio_var = tk.StringVar(value="9:16 — Вертикальный (1080x1920 Shorts)")
        ttk.Combobox(left, textvariable=self.ratio_var, values=list(self.ratios.keys()), state="readonly").pack(fill="x", padx=12)
        tk.Label(left, text="4. Тип оверлея:", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(4, 0))
        self.mode_var = tk.StringVar(value="static")
        tk.Radiobutton(left, text="Статичный (PNG)", variable=self.mode_var, value="static", bg="#20232a", fg="white", selectcolor="#14161b", activebackground="#20232a", font=("Arial", 8)).pack(anchor="w", padx=16)
        tk.Radiobutton(left, text="Анимированный (Видео)", variable=self.mode_var, value="anim", bg="#20232a", fg="white", selectcolor="#14161b", activebackground="#20232a", font=("Arial", 8)).pack(anchor="w", padx=16)
        tk.Label(left, text="5. Длительность анимации (сек):", bg="#20232a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", padx=12, pady=(3, 1))
        self.dur_var = tk.StringVar(value="3"); ttk.Combobox(left, textvariable=self.dur_var, values=["3", "5", "10", "15"], state="readonly").pack(fill="x", padx=12)
        tk.Button(left, text="6. GENERATE (Создать)", command=lambda: self._render_static(True), bg="#3b82f6", fg="white", relief="flat", font=("Arial", 9, "bold")).pack(fill="x", padx=12, pady=(6, 3), ipady=4)
        tk.Button(left, text="7. ANIMATE (Анимировать)", command=self.gen_anim, bg="#7c3aed", fg="white", relief="flat", font=("Arial", 9, "bold")).pack(fill="x", padx=12, pady=(0, 3), ipady=4)
        tk.Button(left, text="8. SAVE (Сохранить)", command=self.save_res, bg="#10b981", fg="white", relief="flat", font=("Arial", 9, "bold")).pack(fill="x", padx=12, pady=(0, 3), ipady=4)
        tk.Button(left, text="⚡ RANDOM (Случайный вариант)", command=self.rnd_gen, bg="#dc2626", fg="white", relief="flat", font=("Arial", 8, "bold")).pack(fill="x", padx=12, pady=(0, 2), ipady=2)
        self.status = tk.Label(left, text="Готов к работе.", bg="#20232a", fg="#9ca3af", font=("Arial", 8)); self.status.pack(anchor="w", padx=12)
        drop = tk.Frame(left, bg="#161920", highlightbackground="#334155", highlightthickness=1); drop.pack(fill="both", expand=True, padx=12, pady=(2, 8))
        tk.Button(drop, text="+ КИНЬ КАРТИНКУ (JPG/PNG/PSD/WEBP...)", command=self._load_user_img, bg="#0f766e", fg="white", relief="flat", font=("Arial", 8, "bold")).pack(fill="x", padx=8, pady=(5, 2), ipady=2)
        self.keep_var = tk.BooleanVar(value=False); tk.Checkbutton(drop, text="Исходное положение (иначе — рандом)", variable=self.keep_var, command=self._toggle_keep, bg="#161920", fg="#cbd5e1", selectcolor="#0f172a", activebackground="#161920", font=("Arial", 8)).pack(anchor="w", padx=8)
        self.canvas = tk.Canvas(right, bg="#111317", highlightthickness=0); self.canvas.pack(fill="both", expand=True, padx=14, pady=14); self.root.after(150, lambda: self._render_static(False))

    def _pick_col(self, i):
        c = colorchooser.askcolor(initialcolor=_hex(self.colors[i]))[0]
        if c: rgb = tuple(map(int, c)); self.colors[i] = rgb; self.col_btns[i].configure(bg=_hex(rgb)); self.gen_anim() if self.mode_var.get() == "anim" else self._render_static(False)

    def _pick_bg(self):
        c = colorchooser.askcolor(initialcolor=_hex(self.bg_color))[0]
        if c: rgb = tuple(map(int, c)); self.bg_color = rgb; self.bg_btn.configure(bg=_hex(rgb), fg="black" if sum(rgb) > 380 else "white")

    def _toggle_keep(self):
        img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get()
        if self.user_path: img_overlay.set_user_image(self.user_path); self._render_static(False)

    def _load_user_img(self, path=None):
        if not path: path = filedialog.askopenfilename(filetypes=IMG_TYPES)
        if not path: return
        self.user_path = path; img_overlay.KEEP_ORIGINAL_POS = self.keep_var.get(); img_overlay.set_user_image(path); self.cat_list.selection_clear(0, tk.END); self.cat_list.selection_set(len(CATEGORIES) - 1); self._render_static(True)

    def rnd_gen(self):
        self.cat_list.selection_clear(0, tk.END)
        for idx in random.sample(range(len(CATEGORIES) - 2), random.randint(1, 3)): self.cat_list.selection_set(idx)
        for i in range(3): rgb = (random.randint(25, 255), random.randint(25, 255), random.randint(25, 255)); self.colors[i] = rgb; self.col_btns[i].configure(bg=_hex(rgb))
        self.seed = random.randint(1, 999999); self.gen_anim() if self.mode_var.get() == "anim" else self._render_static(False)

    def _get_params(self):
        sel = list(self.cat_list.curselection()); return (*self.ratios.get(self.ratio_var.get(), (1080, 1920)), sel if sel else list((0,)), int(self.dur_var.get()))

    def _render_static(self, new_seed=True):
        if new_seed: self.seed = random.randint(1, 999999)
        self.anim_run = False; self.mode_var.set("static"); w, h, cats, _ = self._get_params(); self.frames = []; self.image = compose_frame(w, h, cats, self.seed, self.colors, 0.5, False); self._show_img(self.image)

    def gen_anim(self):
        if self.busy: return
        self.busy, self.anim_run = True, False; self.mode_var.set("anim"); self.status.configure(text="Быстрое превью анимации..."); w, h, cats, dur = self._get_params()
        def w_fn():
            fr = render_animation_frames(w // 2, h // 2, cats, self.seed, self.colors, dur); self.frames, self.image, self.busy, self.anim_idx, self.anim_run = fr, None, False, 0, True
            self.root.after(0, lambda: self.status.configure(text=f"Анимация готова ({dur} сек).")); self.root.after(0, self._tick)
        threading.Thread(target=w_fn, daemon=True).start()

    def _tick(self):
        if not self.anim_run or not self.frames: return
        self._show_img(self.frames[self.anim_idx]); self.anim_idx = (self.anim_idx + 1) % len(self.frames); self.root.after(42, self._tick)

    def _show_img(self, pil_im):
        cw, ch = max(240, self.canvas.winfo_width()), max(240, self.canvas.winfo_height()); self.photo = ImageTk.PhotoImage(make_preview_image(pil_im, cw, ch)); self.canvas.delete("all"); self.canvas.create_image(cw // 2, ch // 2, image=self.photo, anchor="center")

    def save_res(self):
        w, h, cats, dur = self._get_params()
        if self.mode_var.get() == "anim":
            p = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[("MOV", "*.mov"), ("MP4", "*.mp4"), ("PNG", "*.png_seq")])
            if p: self.status.configure(text="Рендер HD..."); run_export_thread(self, w, h, cats, dur, p)
        elif self.image is not None:
            p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
if p: self.image.save(p, "PNG"); self.status.configure(text="PNG saved!")
OverlayMachine(tk.Tk()).root.mainloop()    def _render_static(self, new_seed=True):
        if new_seed: self.seed = random.randint(1, 999999)
        self.anim_run = False; self.mode_var.set("static"); w, h, cats, _ = self._get_params(); self.frames = []; self.image = compose_frame(w, h, cats, self.seed, self.colors, 0.5, False); self._show_img(self.image)

    def gen_anim(self):
        if self.busy: return
        self.busy, self.anim_run = True, False; self.mode_var.set("anim"); self.status.configure(text="Быстрое превью анимации..."); w, h, cats, dur = self._get_params()
        def w_fn():
            fr = render_animation_frames(w // 2, h // 2, cats, self.seed, self.colors, dur); self.frames, self.image, self.busy, self.anim_idx, self.anim_run = fr, None, False, 0, True
            self.root.after(0, lambda: self.status.configure(text=f"Анимация готова ({dur} сек).")); self.root.after(0, self._tick)
        threading.Thread(target=w_fn, daemon=True).start()

    def _tick(self):
        if not self.anim_run or not self.frames: return
        self._show_img(self.frames[self.anim_idx]); self.anim_idx = (self.anim_idx + 1) % len(self.frames); self.root.after(42, self._tick)

    def _show_img(self, pil_im):
        cw, ch = max(240, self.canvas.winfo_width()), max(240, self.canvas.winfo_height()); self.photo = ImageTk.PhotoImage(make_preview_image(pil_im, cw, ch)); self.canvas.delete("all"); self.canvas.create_image(cw // 2, ch // 2, image=self.photo, anchor="center")

    def save_res(self):
        w, h, cats, dur = self._get_params()
        if self.mode_var.get() == "anim":
            p = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[("MOV", "*.mov"), ("MP4", "*.mp4"), ("PNG", "*.png_seq")])
            if p: self.status.configure(text="Рендер HD..."); run_export_thread(self, w, h, cats, dur, p)
        elif self.image is not None:
            p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
            if p: self.image.save(p, "PNG"); self.status.configure(text="PNG saved!")

OverlayMachine(tk.Tk()).root.mainloop()     def _render_static(self, new_seed=True):
        if new_seed: self.seed = random.randint(1, 999999)
        self.anim_run = False; self.mode_var.set("static"); w, h, cats, _ = self._get_params(); self.frames = []; self.image = compose_frame(w, h, cats, self.seed, self.colors, 0.5, False); self._show_img(self.image)

    def gen_anim(self):
        if self.busy: return
        self.busy, self.anim_run = True, False; self.mode_var.set("anim"); self.status.configure(text="Быстрое превью анимации..."); w, h, cats, dur = self._get_params()
        def w_fn():
            fr = render_animation_frames(w // 2, h // 2, cats, self.seed, self.colors, dur); self.frames, self.image, self.busy, self.anim_idx, self.anim_run = fr, None, False, 0, True
            self.root.after(0, lambda: self.status.configure(text=f"Анимация готова ({dur} сек).")); self.root.after(0, self._tick)
        threading.Thread(target=w_fn, daemon=True).start()

    def _tick(self):
        if not self.anim_run or not self.frames: return
        self._show_img(self.frames[self.anim_idx]); self.anim_idx = (self.anim_idx + 1) % len(self.frames); self.root.after(42, self._tick)

    def _show_img(self, pil_im):
        cw, ch = max(240, self.canvas.winfo_width()), max(240, self.canvas.winfo_height()); self.photo = ImageTk.PhotoImage(make_preview_image(pil_im, cw, ch)); self.canvas.delete("all"); self.canvas.create_image(cw // 2, ch // 2, image=self.photo, anchor="center")

    def save_res(self):
        w, h, cats, dur = self._get_params()
        if self.mode_var.get() == "anim":
            p = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[("MOV", "*.mov"), ("MP4", "*.mp4"), ("PNG", "*.png_seq")])
            if p: self.status.configure(text="Рендер HD..."); run_export_thread(self, w, h, cats, dur, p)
        elif self.image is not None:
            p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
            if p: self.image.save(p, "PNG"); self.status.configure(text="PNG saved!")

OverlayMachine(tk.Tk()).root.mainloop()


