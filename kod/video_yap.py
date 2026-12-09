"""Kareleri MP4 (H.264, 12 kare/sn) ve kucuk GIF'e cevirir. Kullanim: <imageio_ffmpeg olan python, orn. robotik venv> video_yap.py KARE_KLASORU"""
import subprocess, sys
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
K = Path(sys.argv[1]); W = Path(__file__).resolve().parents[1] / "web"
subprocess.run([FF, "-y", "-framerate", "12", "-i", str(K / "k%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22",
                "-movflags", "+faststart", str(W / "sehir-agaclari.mp4")], check=True)
subprocess.run([FF, "-y", "-framerate", "12", "-i", str(K / "k%04d.png"), "-vf",
                "fps=8,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                str(W / "sehir-agaclari.gif")], check=True)
for f in ("sehir-agaclari.mp4", "sehir-agaclari.gif"): print(f, round((W / f).stat().st_size / 1e6, 1), "MB")
