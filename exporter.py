import os
import subprocess
import imageio_ffmpeg


def export_animation(frames, path):
    w, h = frames[0].size
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    if path.endswith(".png_seq"):
        folder = path.replace(".png_seq", "_PNG_frames")
        os.makedirs(folder, exist_ok=True)
        for idx, frame in enumerate(frames):
            frame.save(os.path.join(folder, f"frame_{idx:04d}.png"), "PNG")
        return "PNG-кадры сохранены в папку!"

    if path.endswith(".mov"):
        cmd = [ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}",
               "-pix_fmt", "rgba", "-r", "24", "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444",
               "-pix_fmt", "yuva444p10le", path]
    elif path.endswith(".webm"):
        cmd = [ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}",
               "-pix_fmt", "rgba", "-r", "24", "-i", "-", "-c:v", "libvpx-vp9",
               "-pix_fmt", "yuva420p", "-b:v", "4M", path]
    else:
        cmd = [ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}",
               "-pix_fmt", "rgba", "-r", "24", "-i", "-", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-crf", "18", path]

    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    )
    for frame in frames:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    return "Видео успешно экспортировано!"
