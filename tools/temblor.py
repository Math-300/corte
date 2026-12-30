"""¿El acercamiento lento va liso? Mide el borde derecho y el inferior del texto, con fracción de píxel, cuadro a cuadro.
Uso: python3 -I tools/temblor.py <video.mp4> <desde s> <hasta s> <x> <y> <ancho> <alto>"""
import os, subprocess, sys

F = os.environ.get("FFMPEG", "ffmpeg")
video, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
x, y, w, h = map(int, sys.argv[4:8])
crudo = subprocess.run([F, "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", video, "-vf", f"crop={w}:{h}:{x}:{y},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
n = len(crudo) // (w * h)
centros = []
for i in range(n):
    c = crudo[i * w * h:(i + 1) * w * h]
    fondo = c[0]
    peso = mx = my = 0
    for fila in range(h):
        r = c[fila * w:(fila + 1) * w]
        for col in range(w):
            d = abs(r[col] - fondo)
            if d > 12:
                peso += d; mx += d * col; my += d * fila
    centros.append((mx / peso, my / peso))
for eje, nombre in ((0, "x"), (1, "y")):
    pasos = [centros[i + 1][eje] - centros[i][eje] for i in range(n - 1)]
    media = sum(pasos) / len(pasos)
    print(f"{nombre}: {n} cuadros, avance medio {media:+.3f} px, desvío máximo {max(abs(p - media) for p in pasos):.3f} px")
