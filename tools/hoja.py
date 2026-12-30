"""Hoja de capturas de un plan: por cada escena, la entrada, la mitad y el final. Decodifica FFmpeg, ajeno a nuestro motor.
Uso: python3 -I tools/hoja.py <plan.json> <video.mp4> <hoja.png>"""
import os, json, pathlib, subprocess, sys, tempfile

F = os.environ.get("FFMPEG_CARPETA", "")   # termina en /; vacía usa el del equipo
plan, video, hoja = sys.argv[1:4]
escenas = json.load(open(plan, encoding="utf-8"))["escenas"]

dato = subprocess.run([F + "ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=codec_name,width,height,r_frame_rate,nb_read_frames:format=duration,size", "-of", "default=nw=1", video], capture_output=True, text=True, check=True).stdout
malo = subprocess.run([F + "ffmpeg", "-v", "error", "-i", video, "-f", "null", "-"], capture_output=True, text=True).stderr
print(" ".join(dato.split()), "| errores al decodificar:", len(malo.splitlines()))

desde, tiempos = 0.0, []
for e in escenas:
    tiempos += [desde + 0.2, desde + e["dura"] * 0.5, desde + e["dura"] - 0.1]
    desde += e["dura"]
with tempfile.TemporaryDirectory() as d:
    for i, t in enumerate(tiempos):
        subprocess.run([F + "ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=270:-1", f"{d}/{i:03d}.png"], check=True)
    filas = -(-len(tiempos) // 9)
    subprocess.run([F + "ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", f"{d}/%03d.png", "-vf", f"tile=9x{filas}:padding=8:color=gray", "-frames:v", "1", hoja], check=True)
print(pathlib.Path(hoja).resolve(), len(tiempos), "capturas")
