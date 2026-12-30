"""Compara un video hecho con tomas contra las grabaciones, decodificados los dos por FFmpeg, ajeno a nuestros lectores.
Dice si cada imagen es la que toca, cuánto se desfasa la voz y si los cortes chasquean. Pide numpy.
Uso, desde la raíz: python3 -I tools/arbitro_toma.py <plan.json> <video.mp4>"""
import os, json, subprocess, sys
import numpy as np

D = os.environ.get("FFMPEG_CARPETA", "")   # termina en /; vacía usa el del equipo
W, H = 1080, 1920
LLENA = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=bilinear,crop={W}:{H}"
plan, video = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]


def cuadros(archivo, desde, n, ajusta=False, cerca=1.0):
    filtro = f"select='between(n,{desde},{desde + n - 1})'" + ("," + LLENA if ajusta else "")
    # `cerca` agranda la toma dejando quieto el punto a medio ancho y 40 % de alto.
    if cerca > 1: filtro += f",scale={round(W * cerca)}:{round(H * cerca)}:flags=bilinear,crop={W}:{H}:{round(W * (cerca - 1) * 0.5)}:{round(H * (cerca - 1) * 0.4)}"
    crudo = subprocess.run(["nice", "-n", "19", D + "ffmpeg", "-v", "error", "-i", archivo, "-vf", filtro, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, np.uint8).reshape(-1, W * H * 3 // 2)[:, :W * H].reshape(-1, H, W).astype(float)


def onda(archivo):
    crudo = subprocess.run([D + "ffmpeg", "-v", "error", "-i", archivo, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, np.float32).astype(np.float64)


def dato(archivo, pista, que):
    return subprocess.run([D + "ffprobe", "-v", "error", "-select_streams", pista, "-show_entries", que, "-of", "csv=p=0", archivo], capture_output=True, text=True).stdout.split()


def por_tiempos(archivo):
    """La grabación con cada paquete donde dice el archivo: FFmpeg, al volcar, los pega en fila."""
    pts = [int(x.split(",")[0]) for x in dato(archivo, "a", "packet=pts")]
    fila = onda(archivo)
    if all(b - a == 1024 for a, b in zip(pts, pts[1:])): return fila
    assert dato(archivo, "a", "stream=sample_rate")[0].strip(",") == "48000"
    out = np.zeros(max(pts) + 1024)
    for i, p in enumerate(pts[1:]):
        x = fila[i * 1024:(i + 1) * 1024]
        out[p:p + len(x)] = x
    return out


E = [e for e in plan["escenas"]]
inicios, t = [], 0.0
for e in E: inicios.append(t); t += e["dura"]
fps, suyas = {}, {}
for r in {e["toma"] for e in E if "toma" in e}:
    a, b = dato(r, "v", "stream=r_frame_rate")[0].strip(",").split("/")
    fps[r], suyas[r] = int(a) / int(b), por_tiempos(r)

print("== imagen: PSNR del brillo (franja y 0-640, sin velo) / parecido de la zona baja, con el cuadro que toca (+0) y sus vecinos")
for i, e in enumerate(E):
    if "toma" not in e: continue
    for va in [0.0, e["dura"] * 0.7] + ([e["dura"] - 1 / 30] if i == len(E) - 1 else []):
        # Las duraciones en cuadros exactos vienen redondeadas a 7 cifras: se perdona una milésima de cuadro.
        k = int(np.ceil((inicios[i] + va) * 30 - 1e-3))
        T = e.get("desde", 0) + k / 30 - inicios[i]
        f = fps[e["toma"]]
        n = int(round(T * f))
        mio, d0 = cuadros(video, k, 1)[0], max(n - 3, 0)
        otros = cuadros(e["toma"], d0, 7, True, e.get("cerca", 1.0))
        psnr = [10 * np.log10(255**2 / max(np.mean((mio[:640] - s[:640]) ** 2), 1e-9)) for s in otros]
        # Debajo del velo la imagen es la misma, más oscura: se compara la forma, no el brillo.
        forma = [np.corrcoef(mio[1300:1900:2, ::2].ravel(), s[1300:1900:2, ::2].ravel())[0, 1] for s in otros]
        lista = " ".join(f"{d0 + j - n:+d}:{p:.1f}/{q:.4f}" for j, (p, q) in enumerate(zip(psnr, forma)))
        print(f"cuadro {k} (escena {i + 1}), segundo {T:.3f} de la toma: {lista} -> mejor {d0 + int(np.argmax(psnr)) - n:+d} y {d0 + int(np.argmax(forma)) - n:+d}; imagen {1000 * (n / f - T):+.1f} ms respecto a la voz")

a = onda(video)
print(f"== voz: {len(a) / 48000:.3f} s. Desfase contra la grabación y parecido")
for i, e in enumerate(E):
    if "toma" not in e: continue
    n, b, m = min(48000, int((e["dura"] - 0.2) * 48000)), suyas[e["toma"]], 2400
    for nombre, x in [("al empezar", 0.1), ("al terminar", e["dura"] - 0.1 - n / 48000)]:
        p, q = int(round((inicios[i] + x) * 48000)), int(round((e.get("desde", 0) + x) * 48000))
        u, v = a[p:p + n], b[max(q - m, 0):q + n + m]
        c = np.correlate(v, u, "valid") / (np.sqrt(np.convolve(v**2, np.ones(n), "valid") * np.sum(u**2)) + 1e-12)
        j = int(np.argmax(c))
        print(f"escena {i + 1} {nombre}: {(j - min(q, m)) / 48:+.3f} ms, {c[j]:.4f}")

print("== cortes: mayor salto entre muestras vecinas a 10 ms del corte, contra el mayor en 0,3 s alrededor (los efectos cuentan: mejor con \"sonido\": \"no\")")
d = np.abs(np.diff(a))
for t in inicios[1:]:
    p = int(t * 48000)
    print(f"{t:.2f} s: {d[p - 480:p + 480].max():.4f} contra {d[max(p - 14400, 0):p + 14400].max():.4f}")
