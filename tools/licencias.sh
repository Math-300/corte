#!/bin/bash
# Junta en corte/LICENCIAS.md las licencias de todo lo ajeno que va dentro del plugin: al instalarlo solo viaja corte/.
# Uso: BLOOD=<carpeta de Blood 0.0.26, tal como se descarga> tools/licencias.sh
set -euo pipefail
cd "$(dirname "$0")/.."
B=${BLOOD:-${TALLER:-$HOME/.cache/corte-taller}/blood}
pega() { printf '\n## %s\n\n%s\n\n~~~~text\n' "$1" "$2"; sed 's/[[:space:]]*$//' "$3"; printf "~~~~\n"; }
{
  echo '# Obras de otros dentro de Corte'
  echo
  echo 'Las fuentes de letra llevan su licencia (SIL OFL 1.1) al lado, en `fuentes/`.'
  pega 'bloodmotion' 'El dibujante. Copyright 2026 Ginanjar Noviawan. Tomado de https://github.com/bikinmotion/bloodmotion y **modificado**: los cambios están en `motor/ORIGEN` y `LEEME.md` del repositorio.' motor/LICENSE
  printf '\n## bloodmotion: partes de otros\n\nDe su aviso (`motor/NOTICE-bloodmotion.md`), lo que entra en Corte:\n\n'
  echo '- El ajuste de letra (`font/hint*.blood`) sigue a `skrifa` 0.48, de Fontations (Google), Apache-2.0 o MIT, que a su vez sigue el de FreeType.'
  echo '- El dibujo sigue el comportamiento publicado de Skia y Blink; está escrito de cero en Blood.'
  echo '- Las tablas de sonido son los números de ISO/IEC 14496-3, leídos de las fuentes de minimp3 (CC0 1.0) y FFmpeg.'
  pega 'FreeType (ajuste de letra)' 'Portions of this software are copyright © The FreeType Project (www.freetype.org). All rights reserved.' motor/font/FTL.TXT
  pega 'Lector de H.264' 'Derived from the H.264 decoder in BloodNVR. Copyright 2026 Ruben J. Jongejan.' motor/lee_h264/LICENSE
  pega 'Lector de H.264: avisos' 'Tablas tomadas en parte de OpenH264, de Cisco.' motor/lee_h264/NOTICE
  pega 'Lector de HEVC' 'Modificado: 9 bits, color y HDR.' motor/lee_hevc/LICENSE
  pega 'Lector de MP4' 'Modificado: índice sin cargar el archivo, giro, ediciones y color.' motor/lee_mp4/LICENSE
  pega 'Korotkoff (lector de AAC)' 'Copyright (c) 2026 William Holt.' motor/lee_aac/LICENSE
  pega 'Korotkoff: partes de otros' 'Tablas y código de referencia de RFC 6716.' motor/lee_aac/THIRD-PARTY.md
  pega 'Blood' 'La biblioteca estándar, `http`, `tls`, `image`, `motion` y `ui` (con los archivos de `web/js/`, salvo `puente.js`).' "$B/LICENSE"
  pega 'Blood: partes de otros' 'Los avisos completos que publica Blood. No todas esas partes entran en Corte.' "$B/THIRD-PARTY-NOTICES.md"
  pega 'Unicode' 'Tablas de letras de la biblioteca de Blood.' "$B/UNICODE-LICENSE.txt"
  printf '\n## ai-video-library\n\n43 efectos de sonido son recetas suyas reescritas en Blood. https://github.com/Aaryan6/ai-video-library, MIT, Copyright (c) 2026 Aaryan6. Rige el mismo texto MIT de arriba.\n'
} > corte/LICENCIAS.md
cp LICENSE corte/LICENSE
wc -c corte/LICENCIAS.md
