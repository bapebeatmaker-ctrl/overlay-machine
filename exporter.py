import os, subprocess, tempfile
from PIL import Image, ImageDraw
import imageio_ffmpeg
from generator import compose_frame

FPS = 24
GIF_FPS = 24
GIF_TRANSPARENT_INDEX = 255

class DiskBackedFrames:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="OVERLAY_MACHINE_")
        self.folder = self.temp.name
        self.count = 0

    def append(self, frame):
        fn = os.path.join(self.folder, f"frame_{self.count:06d}.png")
        frame.convert("RGBA").save(fn, format="PNG", compress_level=1)
        self.count += 1

    def __len__(self): return self.count
    def __bool__(self): return self.count > 0

    def __getitem__(self, index):
        if index < 0: index += self.count
        fn = os.path.join(self.folder, f"frame_{index:06d}.png")
        with Image.open(fn) as im: return im.convert("RGBA")

    def __iter__(self):
        for i in range(self.count): yield self[i]

    def close(self):
        if self.temp is not None:
            self.temp.cleanup()
            self.temp = None

    def __del__(self):
        try: self.close()
        except Exception: pass

def make_preview_image(pil_img, cw, ch):
    im = pil_img.copy()
    im.thumbnail((max(180, cw - 24), max(180, ch - 24)), Image.Resampling.LANCZOS)
    pw, ph = im.size
    chk = Image.new("RGBA", (pw, ph), (42, 42, 48, 255))
    draw = ImageDraw.Draw(chk)
    for y in range(0, ph, 16):
        for x in range(0, pw, 16):
            if (x // 16 + y // 16) % 2 == 0:
                draw.rectangle([x, y, x + 16, y + 16], fill=(64, 64, 72, 255))
    return Image.alpha_composite(chk, im)

def render_animation_frames(w, h, cats, seed, colors_rgb, dur):
    tot = max(1, int(dur * FPS))
    frames = DiskBackedFrames()
    try:
        for i in range(tot):
            fr = compose_frame(w, h, cats, seed, colors_rgb, i / tot, True)
            frames.append(fr)
            del fr
        return frames
    except Exception:
        frames.close()
        raise
def export_gif(frames, path):
    if not frames: raise ValueError("Нет кадров")
    idxs = sorted(set([0, len(frames)//4, len(frames)//2, (len(frames)*3)//4, len(frames)-1]))
    samples = []
    for i in idxs:
        f = frames[i].convert("RGBA")
        f.thumbnail((240, 240), Image.Resampling.LANCZOS)
        bg = Image.new("RGB", f.size, (0, 0, 0))
        bg.paste(f.convert("RGB"), mask=f.getchannel("A"))
        samples.append(bg)
    mont = Image.new("RGB", (max(s.width for s in samples), sum(s.height for s in samples)), (0, 0, 0))
    y = 0
    for s in samples:
        mont.paste(s, (0, y)); y += s.height
    pal = mont.quantize(colors=255, method=Image.Quantize.MEDIANCUT).getpalette()[:768]
    pal += [0] * (768 - len(pal))
    p_im = Image.new("P", (1, 1)); p_im.putpalette(pal)
    g_frames = []
    for f in frames:
        rgba = f.convert("RGBA"); alpha = rgba.getchannel("A")
        conv = rgba.convert("RGB").quantize(palette=p_im, dither=Image.Dither.NONE)
        px, apx = conv.load(), alpha.load()
        for yy in range(conv.height):
            for xx in range(conv.width):
                if apx[xx, yy] < 128: px[xx, yy] = GIF_TRANSPARENT_INDEX
        cp = list(conv.getpalette() or pal) + [0] * 768
        cp[GIF_TRANSPARENT_INDEX*3 : GIF_TRANSPARENT_INDEX*3+3] = [0, 0, 0]
        conv.putpalette(cp[:768])
        conv.info["transparency"] = GIF_TRANSPARENT_INDEX
        g_frames.append(conv)
    try:
        g_frames[0].save(path, format="GIF", save_all=True, append_images=g_frames[1:], duration=max(20, round(1000/GIF_FPS)), loop=0, disposal=2, transparency=GIF_TRANSPARENT_INDEX, optimize=True)
    finally:
        for gf in g_frames: gf.close()

def _run_ffmpeg(cmd, frames, w, h):
    os.makedirs(os.path.dirname(os.path.abspath(cmd[-1])), exist_ok=True)
    with tempfile.TemporaryFile() as elog:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=elog, creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0))
        try:
            for fr in frames:
                f = fr.convert("RGBA")
                if f.size != (w, h): f = f.resize((w, h), Image.Resampling.LANCZOS)
                proc.stdin.write(f.tobytes()); del f
            proc.stdin.close()
            if proc.wait() != 0:
                elog.seek(0)
                raise RuntimeError("FFmpeg error:\n" + elog.read().decode("utf-8", errors="replace")[-3000:])
        finally:
            if proc.stdin and not proc.stdin.closed:
                try: proc.stdin.close()
                except Exception: pass

def export_animation(frames, path, bg_color=(20, 20, 20)):
    if not frames or not path: raise ValueError("Ошибка параметров экспорта")
    path = os.path.abspath(path)
    ext = os.path.splitext(path)[1].lower()
    w, h = frames[0].size
    if ext == ".gif": return export_gif(frames, path)
    if ext == ".png_seq":
        folder = os.path.splitext(path)[0] + "_frames"
        os.makedirs(folder, exist_ok=True)
        for i, fr in enumerate(frames): fr.convert("RGBA").save(os.path.join(folder, f"frame_{i:04d}.png"))
        return folder
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    base_cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"]
    if ext == ".mov":
        cmd = base_cmd + ["-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", path]
    elif ext == ".webm":
        cmd = base_cmd + ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "4M", "-auto-alt-ref", "0", path]
    else:
        bg_hex = f"#{bg_color[0]:02x}{bg_color[1]:02x}{bg_color[2]:02x}"
        cmd = [ffmpeg, "-y", "-f", "lavfi", "-i", f"color=c={bg_hex}:s={w}x{h}:r={FPS}", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path]
    _run_ffmpeg(cmd, frames, w, h)
    return path
