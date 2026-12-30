"""¿En qué cuadro aparece de verdad cada palabra? Decodifica FFmpeg, ajeno a nuestro motor.
Uso: python3 -I tools/horas.py <plan.json> <video.mp4> <índices de palabra separados por coma>. Solo estilo cobalto y palabras que lleven acento.
Se mira el sitio exacto que la palabra pinta de acento cuando ya está quieta (la caja, la palabra, el trazo del óvalo o la tira)
y se busca el primer cuadro con al menos una quinta parte de ese sitio ya pintada."""
import os, json, subprocess, sys
F = os.environ.get('FFMPEG', 'ffmpeg')
plan, video, cuales = json.load(open(sys.argv[1])), sys.argv[2], [int(x) for x in sys.argv[3].split(',')]
ps = json.load(open(plan['palabras']))['palabras']
W, Y0, H = 1080, 1190, 356
ACENTO = {'base': (0xFF, 0xD0, 0x2E), 'inverso': (0x1A, 0x2B, 0xD8)}   # cobalto
def cuadros(k0, n):
    b = subprocess.run(['nice', '-n', '19', F, '-v', 'error', '-i', video, '-vf', f'select=between(n\\,{k0}\\,{k0 + n - 1}),crop={W}:{H}:0:{Y0},format=rgb24', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return [b[i * W * H * 3:(i + 1) * W * H * 3] for i in range(len(b) // (W * H * 3))]
def pintado(q, c, donde): return {i for i in donde if abs(q[i] - c[0]) < 45 and abs(q[i + 1] - c[1]) < 45 and abs(q[i + 2] - c[2]) < 45}
print('| Palabra | Forma | Hora en el video (s) | Cuadro que le toca | Primer cuadro donde se ve o se marca | Diferencia (cuadros) |')
print('|---|---|---|---|---|---|')
detalle, peor = [], 0
for i in cuales:
    p, t = ps[i], 0.0
    for e in plan['escenas']:
        if round(e['desde'] * 1000) <= p['de'] < round((e['desde'] + e['dura']) * 1000): break
        t += e['dura']
    h = t + p['de'] / 1000 - e['desde']
    toca = h * 30
    k0 = int(toca) - 6
    # Se da por quieta 0,13 s después de su hora o, si es corta, dos cuadros antes de que suene la que sigue.
    quieta = int(toca) + min(4, (ps[i + 1]['de'] - p['de']) * 30 // 1000 - 2) - k0
    fs = cuadros(k0, quieta + 1)
    c = ACENTO[e.get('suelo', 'base')]
    sitio = pintado(fs[-1], c, range(0, len(fs[-1]), 9))
    parte = [len(pintado(q, c, sitio)) / len(sitio) for q in fs]
    k = next(j for j, x in enumerate(parte) if x >= 0.2) + k0
    peor = max(peor, abs(k - toca))
    print(f"| {p['t']} | {e.get('subtitulo', plan.get('subtitulo', 'caja'))} | {h:.3f} | {toca:.1f} | {k} | {k - toca:+.1f} |")
    detalle.append(f"{p['t']}: desde el cuadro {k0}, " + ' '.join(f'{x:.2f}' for x in parte))
print(f'\nLa mayor diferencia: {peor:.1f} cuadros')
if len(sys.argv) > 4: print('\n'.join(detalle))
