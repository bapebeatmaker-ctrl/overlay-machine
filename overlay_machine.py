import os
import random
import threading
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from PIL import Image, ImageTk
from generator import CATEGORIES, compose_frame
from exporter import make_preview_image, render_animation_frames, export_animation
from img_overlay import set_user_image

try:
    import windnd
except Exception:
    windnd = None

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
        self.root.geometry("1120x790")
        self.root.configure(bg="#17191e")
        self.seed = random.randint(1, 999999)
        self.image, self.frames, self.photo = None, [], None
        self.anim_idx, self.anim_run, self.busy = 0, False, False
        self.colors = [(255, 255, 255), (255, 70, 70), (30, 30, 30)]
        self.bg_color = (20, 20, 20)
        self.ratios = {"9:16 — вертикальный": (1080, 1920), "16:9 — горизонтальный": (1920, 1080), "1:1 — квадрат": (1080, 1080), "4:5 — портрет": (1080, 1350)}
        self._build_ui()
        if windnd:
            windnd.hook_dropfiles(self.root, func=lambda f: self._load_user_img(f[0].decode("mbcs", errors="ignore") if isinstance(f[0], bytes) else str(f[0])))

    def _build_ui(self):
        hdr = tk.Frame(self.root, bg="#17191e")
        hdr.pack(fill="x", padx=22, pady=(14, 6))
        tk.Label(hdr, text="OVERLAY MACHINE", bg="#17191e", fg="white", font=("Arial", 22, "bold")).pack(side="left")
        tk.Label(hdr, text="PROCEDURAL & IMAGE OVERLAYS", bg="#17191e", fg="#858b98", font=("Arial", 9)).pack(side="right", pady=8)

        main = tk.Frame(self.root, bg="#17191e")
        main.pack(fill="both", expand=True, padx=20, pady=8)
        left = tk.Frame(main, bg="#20232a", width=340)
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)
        right = tk.Frame(main, bg="#20232a")
        right.pack(side="right", fill="both", expand=True)

        tk.Label(left, text="КАТЕГОРИИ", bg="#20232a", fg="#aeb5c2", font=("Arial", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 4))
        self.cat_list = tk.Listbox(left, selectmode=tk.MULTIPLE, height=11, bg="#292d35", fg="#f0f0f0", selectbackground="#586b91", relief="flat", font=("Arial", 10), exportselection=False)
        self.cat_list.pack(fill="x", padx=14)
        for c in CATEGORIES: self.cat_list.insert(tk.END, c)
        self.cat_list.selection_set(0)

        tk.Label(left, text="ФОРМАТ И ДЛИТЕЛЬНОСТЬ", bg="#20232a", fg="#aeb5c2", font=("Arial", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 4))
        self.ratio_var = tk.StringVar(value="9:16 — вертикальный")
        ttk.Combobox(left, textvariable=self.ratio_var, values=list(self.ratios.keys()), state="readonly").pack(fill="x", padx=14)
        self.dur_var = tk.StringVar(value="5 секунд")
        ttk.Combobox(left, textvariable=self.dur_var, values=["3 секунды", "5 секунд", "10 секунд", "15 секунд"], state="readonly").pack(fill="x", padx=14, pady=(6, 0))

        tk.Label(left, text="ЦВЕТА И ФОН MP4", bg="#20232a", fg="#aeb5c2", font=("Arial", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 4))
        cf = tk.Frame(left, bg="#20232a")
        cf.pack(fill="x", padx=14)
        self.c_btns = []
        for i in range(3):
            b = tk.Button(cf, text=f"Цвет {i+1}", command=lambda idx=i: self._pick_col(idx), bg="#343943", fg="white", relief="flat")
            b.pack(side="left", fill="x", expand=True, padx=2)
            self.c_btns.append(b)
        tk.Button(left, text="Цвет фона MP4", command=self._pick_bg, bg="#343943", fg="white", relief="flat").pack(fill="x", padx=14, pady=(6, 0))

        tk.Label(left, text="ГЕНЕРАЦИЯ", bg="#20232a", fg="#aeb5c2", font=("Arial", 10, "bold")).pack(anchor="w", padx=16, pady=(12, 4))
        tk.Button(left, text="+ ЗАГРУЗИТЬ КАРТИНКУ (БЕЗ ФОНА)", command=self._load_user_img, bg="#2f7d5b", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=14, pady=(0, 5))
        tk.Button(left, text="СОЗДАТЬ ОВЕРЛЕЙ (PNG)", command=self.gen_static, bg="#526d9c", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=14, pady=(0, 5))
        tk.Button(left, text="СОЗДАТЬ АНИМАЦИЮ", command=self.gen_anim, bg="#3b82f6", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=14, pady=(0, 5))
        tk.Button(left, text="⚡ RANDOM", command=self.rnd_gen, bg="#dc2626", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=14, pady=(0, 5))
        tk.Button(left, text="СОХРАНИТЬ РЕЗУЛЬТАТ", command=self.save_res, bg="#10b981", fg="white", relief="flat", font=("Arial", 9, "bold"), height=2).pack(fill="x", padx=14)

        self.canvas = tk.Canvas(right, bg="#111317", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=14, pady=14)
        self.status = tk.Label(right, text="Перетащи любую картинку или нажми СОЗДАТЬ.", bg="#20232a", fg="#9ca3af", font=("Arial", 9))
        self.status.pack(fill="x", padx=14, pady=(0, 10))

    def _pick_col(self, i):
        c = colorchooser.askcolor()[0]
        if c: self.colors[i] = tuple(map(int, c))

    def _pick_bg(self):
        c = colorchooser.askcolor()[0]
        if c: self.bg_color = tuple(map(int, c))

    def _load_user_img(self, path=None):
        if not path:
            path = filedialog.askopenfilename(filetypes=[("Картинки", "*.png *.jpg *.jpeg *.webp"), ("Все файлы", "*.*")])
        if not path: return
        set_user_image(path)
        self.cat_list.selection_clear(0, tk.END)
        self.cat_list.selection_set(10)
        self.seed = random.randint(1, 999999)
        self.status.configure(text=f"Загружена картинка: {os.path.basename(path)} (фон удалён)")
        self.gen_static()

    def rnd_gen(self):
        self.seed = random.randint(1, 999999)
        if self.frames: self.gen_anim()
        else: self.gen_static()

    def _get_params(self):
        w, h = self.ratios.get(self.ratio_var.get(), (1080, 1920))
        cats = list(self.cat_list.curselection()) or [0]
        dur = int(self.dur_var.get().split()[0])
        return w, h, cats, dur

    def gen_static(self):
        self.anim_run = False
        w, h, cats, _ = self._get_params()
        self.frames = []
        self.image = compose_frame(w, h, cats, self.seed, self.colors, 0.5, False)
        self._show_img(make_preview_image(self.image))

    def gen_anim(self):
        if self.busy: return
        self.busy, self.anim_run = True, False
        self.status.configure(text="Рендер анимации...")
        w, h, cats, dur = self._get_params()
        def w_fn():
            fr = render_animation_frames(w, h, cats, self.seed, self.colors, dur, 24)
            self.frames, self.image, self.busy, self.anim_idx, self.anim_run = fr, None, False, 0, True
            self.root.after(0, lambda: self.status.configure(text="Анимация готова!"))
            self.root.after(0, self._tick)
        threading.Thread(target=w_fn, daemon=True).start()

    def _tick(self):
        if not self.anim_run or not self.frames: return
        self._show_img(make_preview_image(self.frames[self.anim_idx]))
        self.anim_idx = (self.anim_idx + 1) % len(self.frames)
        self.root.after(42, self._tick)

    def _show_img(self, pil_im):
        cw, ch = max(100, self.canvas.winfo_width()), max(100, self.canvas.winfo_height())
        im = pil_im.copy()
        im.thumbnail((cw - 20, ch - 20), Image.Resampling.BILINEAR)
        self.photo = ImageTk.PhotoImage(im)
        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, image=self.photo, anchor="center")

    def save_res(self):
        if self.frames:
            p = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[("MOV с прозрачностью", "*.mov"), ("MP4", "*.mp4"), ("PNG sequence", "*.png_seq")])
            if not p: return
            self.status.configure(text="Экспорт...")
            fr = CompositeFrames(self.frames, (*self.bg_color, 255)) if p.lower().endswith(".mp4") else self.frames
            threading.Thread(target=lambda: (export_animation(fr, p), self.root.after(0, lambda: self.status.configure(text="Экспорт завершён!"))), daemon=True).start()
        elif self.image is not None:
            p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG с прозрачностью", "*.png")])
            if p: self.image.save(p, "PNG"); self.status.configure(text="PNG сохранён!")

if __name__ == "__main__":
    root = tk.Tk(); app = OverlayMachine(root); root.mainloop()
