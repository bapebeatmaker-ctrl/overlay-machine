import threading
from PIL import Image
from exporter import render_animation_frames, export_animation

class CompositeFrames:
    def __init__(self, frames, background): self.frames, self.background = frames, background
    def __len__(self): return len(self.frames)
    def __getitem__(self, index):
        frame = self.frames[index].convert("RGBA")
        return Image.alpha_composite(Image.new("RGBA", frame.size, self.background), frame)

def run_export_thread(app, w, h, cats, dur, path):
    def task():
        hq_fr = render_animation_frames(w, h, cats, app.seed, app.colors, dur)
        out_fr = CompositeFrames(hq_fr, (*app.bg_color, 255)) if path.lower().endswith(".mp4") else hq_fr
        export_animation(out_fr, path)
        app.root.after(0, lambda: app.status.configure(text="Экспорт завершён!"))
    threading.Thread(target=task, daemon=True).start()
