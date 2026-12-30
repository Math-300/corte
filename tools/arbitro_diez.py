"""Compara la lectura de HEVC de 8 a 10 bits con FFmpeg, cuadro por cuadro y antes de pasar nada a 8 bits.
uso: FFMPEG=ruta python3 -I tools/arbitro_diez.py <programa corte> <video.mp4|carpeta>...
Los videos que se llamen `nueve-*` se fabrican aquí mismo: ningún codificador a mano hace 9 bits, así que a uno de 10 sin SAO
se le cambia la profundidad en su cabecera. La imagen sale rara, pero los dos lectores tienen que ver exactamente la misma."""
import os, pathlib, subprocess, sys, tempfile, time

FF = os.environ.get('FFMPEG', 'ffmpeg')


def suyo(v):
    o = subprocess.run([FF, '-v', 'error', '-threads', '2', '-noautorotate', '-ignore_editlist', '1', '-i', v, '-map', '0:v:0', '-fps_mode', 'passthrough',
                        '-f', 'framehash', '-hash', 'crc32', '-'], capture_output=True, stdin=subprocess.DEVNULL)
    return [int(l.split(',')[-1], 16) for l in o.stdout.decode().splitlines() if l and l[0] != '#']


def mio(corte, v):
    t = time.time()
    o = subprocess.run([corte, 'huella', v, '/dev/null'], capture_output=True, stdin=subprocess.DEVNULL)
    s = time.time() - t
    return [int(l.split()[1]) for l in o.stdout.decode().splitlines()], s, o.stderr.decode().strip().splitlines()


def a_nueve(de, a):
    """Cambia `bit_depth_*_minus8` de 2 a 1 en el SPS del `hvcC`: «011» pasa a «010», así que nada se corre."""
    d = bytearray(pathlib.Path(de).read_bytes())
    c = d.index(b'hvcC') + 4
    d[c + 17] = d[c + 17] & 0xf8 | 1
    d[c + 18] = d[c + 18] & 0xf8 | 1
    i = c + 23
    for _ in range(d[c + 22]):
        n = d[i + 1] << 8 | d[i + 2]
        clase = d[i] & 63
        i += 3
        for _ in range(n):
            largo = d[i] << 8 | d[i + 1]
            if clase == 33: parte(d, i + 2, largo)
            i += 2 + largo
    pathlib.Path(a).write_bytes(d)


def parte(d, en, largo):
    # Dónde está cada bit del SPS en el archivo, saltando los bytes de relleno (0, 0, 3).
    sitios, ceros = [], 0
    for k in range(en + 2, en + largo):
        if ceros >= 2 and d[k] == 3: ceros = 0; continue
        ceros = ceros + 1 if d[k] == 0 else 0
        sitios += [(k, 7 - b) for b in range(8)]
    p = 0

    def toma(n):
        nonlocal p
        v = 0
        for k, b in sitios[p:p + n]: v = v << 1 | d[k] >> b & 1
        p += n
        return v

    def ue():
        z = 0
        while toma(1) == 0: z += 1
        return (1 << z) - 1 + toma(z)

    toma(4); capas = toma(3); toma(1 + 96)
    assert capas == 0
    ue(); ue(); ue(); ue()
    if toma(1): ue(); ue(); ue(); ue()
    for _ in range(2):
        aqui = p
        assert ue() == 2
        k, b = sitios[aqui + 2]
        d[k] &= ~(1 << b)


corte, *que = sys.argv[1:]
videos = [v for q in map(pathlib.Path, que) for v in (sorted(q.glob('*.mp4')) if q.is_dir() else [q])]
mal = 0
with tempfile.TemporaryDirectory() as tmp:
    for v in list(videos):
        if v.stem.startswith('base9'):
            n = pathlib.Path(tmp) / f'nueve-{v.stem}.mp4'
            a_nueve(v, n)
            videos.append(n)
    for v in videos:
        a, s, dicho = mio(corte, str(v))
        if v.stem.startswith('no-'):
            print(f'{v.stem}: {dicho[-1] if dicho else "¡lo leyó!"}'); mal += not dicho or bool(a); continue
        b = suyo(str(v))
        iguales = sum(x == y for x, y in zip(a, b))
        bien = len(a) == len(b) == iguales > 0
        mal += not bien
        print(('BIEN ' if bien else 'MAL  ') + f'{v.stem}: {iguales} de {len(b)} cuadros idénticos, {s:.1f} s' + ('' if a else f' | {dicho[-1:]}'), flush=True)
print('fallan', mal)
sys.exit(mal > 0)
