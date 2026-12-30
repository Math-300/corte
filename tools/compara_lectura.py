"""Compara lo que lee el programa en Blood con lo que lee FFmpeg: cada cuadro por su suma y el sonido muestra a muestra.
uso: python3 -I compara.py <carpeta con clips> <carpeta con .txt y .f32>"""
import os, array, pathlib, subprocess, sys

FF = os.environ.get('FFMPEG', 'ffmpeg')
clips, sal = map(pathlib.Path, sys.argv[1:3])


def ff(*a):
    return subprocess.run(['nice', '-n', '19', FF, '-v', 'error', '-threads', '1', *a], capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout


mal = 0
for c in sorted(clips.glob('*.mp4')):
    t = sal / f'{c.stem}.txt'
    if not t.exists() or not t.stat().st_size:
        print(f'{c.stem}: SIN SALIDA'); mal += 1; continue
    mio = [int(l.split()[1]) for l in t.read_text().splitlines()]
    h = ff('-ignore_editlist', '1', '-i', str(c), '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'framehash', '-hash', 'crc32', '-')
    suyo = [int(l.split(',')[-1], 16) for l in h.decode().splitlines() if l and l[0] != '#']
    iguales = sum(a == b for a, b in zip(mio, suyo))
    primero = next((i for i, (a, b) in enumerate(zip(mio, suyo)) if a != b), None)
    bien = len(mio) == len(suyo) == iguales
    linea = f'{c.stem}: cuadros {len(mio)} de {len(suyo)}, idénticos {iguales}' + ('' if primero is None else f', primero distinto {primero}')
    f = sal / f'{c.stem}.f32'
    if f.exists():
        a = array.array('f'); a.frombytes(f.read_bytes())
        b = array.array('f'); b.frombytes(ff('-ignore_editlist', '1', '-i', str(c), '-map', '0:a:0', '-f', 'f32le', '-c:a', 'pcm_f32le', '-'))
        # El arranque puede correrse uno o más paquetes; se prueba cada corrimiento posible y se queda el mejor.
        mejor = None
        for k in range(-4, 5):
            d = k * 2048
            x, y = (a[d:], b) if d >= 0 else (a, b[-d:])
            n = min(len(x), len(y))
            if not n: continue
            e = max(abs(x[i] - y[i]) for i in range(0, n, 37))
            if mejor is None or e < mejor[0]: mejor = (e, k, n)
        e, k, n = mejor
        x, y = (a[k * 2048:], b) if k >= 0 else (a, b[-k * 2048:])
        e = max(abs(p - q) for p, q in zip(x, y))
        linea += f' | sonido {len(a)} de {len(b)} muestras, corrimiento {k}, error máximo {e:.6f}'
        bien = bien and e < 0.001
    else:
        linea += ' | sin sonido leído'
    mal += not bien
    print(('BIEN ' if bien else 'MAL  ') + linea, flush=True)
print('fallan', mal)
