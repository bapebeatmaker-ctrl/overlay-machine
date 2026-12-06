import random
import threading
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox
from PIL import ImageTk
from generator import CATEGORIES, compose_frame
from exporter import make_preview_image, render_animation_frames, export_animation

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
        self.colors = [(255, 255, 255), (255, 255, 255), (255, 255, 255)]
        self.img = None
        self.frames = []
        self.playing = False
        self.f_idx = 0
        self.seed = random.randint(1, 999999)
        self.busy = False
        self._ui()

    def _ui(self):
        ttk.Style().theme_use("clam")
        left = tk.Frame(self.root, bg="#27272a", width=360, padx=15, pady=10)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)
        tk.Label(left, text="OVERLAY MACHINE", font=("Arial", 15, "bold"), bg="#27272a", fg="#f43f5e").pack(anchor="w", pady=(0, 6))
        tk.Label(left, text="1. Категории (можно выбрать несколько):", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        self.cat_box = tk.Listbox(left, selectmode=tk.MULTIPLE, height=9, bg="#18181b", fg="white", selectbackground="#3b82f6", borderwidth=1, highlightthickness=0, exportselection=False)
        for cat in CATEGORIES:
            self.cat_box.insert(tk.END, cat)
        self.cat_box.selection_set(0)
        self.cat_box.pack(fill=tk.X, pady=(2, 6))
        tk.Label(left, text="2. Цвета элементов:", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        cf = tk.Frame(left, bg="#27272a")
        cf.pack(fill=tk.X, pady=(2, 6))
        self.c_btns = [tk.Button(cf, bg="#ffffff", width=7, command=lambda i=i: self._pick_col(i)) for i in range(3)]
        for b in self.c_btns:
            b.pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(left, text="3. Размер кадра:", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        self.res_var = tk.StringVar(value=list(RESOLUTIONS.keys())[0])
        rcb = ttk.Combobox(left, textvariable=self.res_var, values=list(RESOLUTIONS.keys()), state="readonly")
        rcb.pack(fill=tk.X, pady=(2, 4))
        rcb.bind("<<ComboboxSelected>>", lambda e: self.c_frame.pack(fill=tk.X, pady=4) if self.res_var.get() == "Пользовательский размер" else self.c_frame.pack_forget())
        self.c_frame = tk.Frame(left, bg="#27272a")
        tk.Label(self.c_frame, text="Ш:", bg="#27272a", fg="#a1a1aa").pack(side=tk.LEFT)
        self.cw = tk.Entry(self.c_frame, width=6); self.cw.insert(0, "1080"); self.cw.pack(side=tk.LEFT, padx=4)
        tk.Label(self.c_frame, text="В:", bg="#27272a", fg="#a1a1aa").pack(side=tk.LEFT)
        self.ch = tk.Entry(self.c_frame, width=6); self.ch.insert(0, "1920"); self.ch.pack(side=tk.LEFT, padx=4)
        tk.Label(left, text="4. Тип оверлея:", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", pady=(4, 0))
        self.mode_var = tk.StringVar(value="static")
        tk.Radiobutton(left, text="Статичный (PNG)", variable=self.mode_var, value="static", bg="#27272a", fg="white", selectcolor="#3f3f46").pack(anchor="w")
        tk.Radiobutton(left, text="Анимированный (Видео)", variable=self.mode_var, value="anim", bg="#27272a", fg="white", selectcolor="#3f3f46").pack(anchor="w")
        tk.Label(left, text="5. Длительность анимации (сек):", bg="#27272a", fg="white", font=("Arial", 9, "bold")).pack(anchor="w", pady=(4, 0))
        self.dur_var = tk.StringVar(value="3")
        ttk.Combobox(left, textvariable=self.dur_var, values=["3", "5", "10", "15"], state="readonly").pack(fill=tk.X, pady=(2, 8))
        tk.Button(left, text="6. GENERATE (Создать)", bg="#3b82f6", fg="white", font=("Arial", 10, "bold"), height=2, command=self.gen_static).pack(fill=tk.X, pady=2)
        tk.Button(left, text="7. ANIMATE (Анимировать)", bg="#8b5cf6", fg="white", font=("Arial", 10, "bold"), height=2, command=self.gen_anim).pack(fill=tk.X, pady=2)
        tk.Button(left, text="8. SAVE (Сохранить)", bg="#10b981", fg="white", font=("Arial", 10, "bold"), height=2, command=self.save_res).pack(fill=tk.X, pady=2)
        self.status = tk.Label(left, text="Готов к работе.", bg="#27272a", fg="#a1a1aa", wraplength=320, justify="left", font=("Arial", 9))
        self.status.pack(anchor="w", pady=(6, 0))
        right = tk.Frame(self.root, bg="#18181b"); right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=15, pady=15)
        self.canvas = tk.Canvas(right, bg="#121214", highlightthickness=1, highlightbackground="#3f3f46"); self.canvas.pack(fill=tk.BOTH, expand=True)

    def _pick_col(self, idx):
        c = colorchooser.askcolor(initialcolor="#%02x%02x%02x" % self.colors[idx])[0]
        if c:
            self.colors[idx] = (int(c[0]), int(c[1]), int(c[2]))
            self.c_btns[idx].configure(bg="#%02x%02x%02x" % self.colors[idx])

    def _get_res(self):
        p = RESOLUTIONS[self.res_var.get()]
        if p: return p
        try:
            w, h = max(128, min(3840, int(self.cw.get()))), max(128, min(3840, int(self.ch.get())))
            return (w - (w % 2), h - (h % 2))
        except ValueError: return (1080, 1920)

    def _show(self, pil_img):
        cw, ch = max(220, self.canvas.winfo_width()), max(220, self.canvas.winfo_height())
        self.tk_img = ImageTk.PhotoImage(make_preview_image(pil_img, cw, ch))
        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, image=self.tk_img, anchor="center")

    def gen_static(self):
        if self.busy: return
        self.playing = False; self.frames = []
        w, h = self._get_res()
        cats = list(self.cat_box.curselection()) or list(range(1))
        self.seed = random.randint(1, 999999)
        self.img = compose_frame(w, h, cats, self.seed, self.colors, 0.5, False)
        self._show(self.img)
        self.status.configure(text=f"Кадр {w}x{h} готов.")

    def gen_anim(self):
        if self.busy: return
        self.busy = True; self.playing = False
        w, h = self._get_res()
        cats = list(self.cat_box.curselection()) or list(range(1))
        dur = int(self.dur_var.get())
        self.status.configure(text=f"Лёгкий рендер ({dur} сек)...")
        threading.Thread(target=self._anim_w, args=(w, h, cats, dur), daemon=True).start()

    def _anim_w(self, w, h, cats, dur):
        self.frames = render_animation_frames(w, h, cats, self.seed, self.colors, dur)
        self.img = self.frames[0]; self.f_idx = 0; self.playing = True; self.busy = False
        self.root.after(0, self._loop)
        self.root.after(0, lambda: self.status.configure(text=f"Анимация готова ({dur} сек)."))

    def _loop(self):
        if not self.playing or not self.frames: return
        self._show(self.frames[self.f_idx]); self.f_idx = (self.f_idx + 1) % len(self.frames)
        self.root.after(42, self._loop)

    def save_res(self):
        if self.busy or (not self.img and not self.frames): return
        if not self.frames:
            p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
            if p: self.img.save(p, "PNG"); self.status.configure(text="PNG сохранён!")
            return
        p = filedialog.asksaveasfilename(defaultextension=".mov", filetypes=[("MOV Alpha", "*.mov"), ("WebM Alpha", "*.webm"), ("MP4", "*.mp4"), ("PNG Sequence", "*.png_seq")])
        if p:
            self.busy = True; self.status.configure(text="Экспорт видео...")
            threading.Thread(target=self._save_w, args=(p,), daemon=True).start()

    def _save_w(self, p):
        msg = export_animation(self.frames, p); self.busy = False
        self.root.after(0, lambda: self.status.configure(text=msg))

if __name__ == "__main__":
    root = tk.Tk(); app = OverlayMachineApp(root); root.mainloop()
