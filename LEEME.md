# Corte

Editor de video para agentes Hermes, escrito por completo en Blood, animaciones incluidas. Esta es la guía por dentro; para instalarlo, `README.md`.
Sin HTML, sin JavaScript y sin navegador. Un cuadro es una función del tiempo: cualquiera se dibuja solo.

La biblioteca busca las mejores ediciones de hoy, para combinarlas. No es la marca de nadie.

## Cómo se usa

Un agente escribe un plan corto en JSON (ver `planes/muestra.json`) y corre:

```sh
corte catalogo                                  # piezas, estilos, suelos, entradas, sonidos y subtítulos que existen
corte revisar plan.json [estilo]                # reglas de edición y hoja de sonido, sin dibujar
corte hacer plan.json salida.mp4 [estilo]       # revisa y, si no hay faltas, hace el video (con sonido)
corte sonidos carpeta                           # cada efecto en WAV y todos seguidos en todos.wav
corte palabras grabacion.mp4 palabras.json      # transcribe con Deepgram: cada palabra con su hora
corte armar grabacion.mp4 palabras.json plan.json [estilo]   # el plan ya montado: sin silencios, muletillas ni tomas repetidas
```

Una escena lleva `pieza`, `dura` y, según la pieza, `texto`, `lineas` o `datos`. `resalta` es lo que lleva acento: el texto igual al de una línea (en `golpe`, `cita` y `voz`, palabras sueltas).

| Pieza | Usa | Para qué |
|---|---|---|
| `golpe` | texto | gancho: una palabra a la vez, a pantalla llena |
| `apilado` | lineas | cartel: cada renglón llena el ancho |
| `voz` | texto | subtítulo palabra por palabra; `subtitulo` elige cómo se ve |
| `cifra` | datos[0] | un número que rueda |
| `barras` | texto, datos | comparar cantidades |
| `lista` | lineas | puntos que se van marcando |
| `versus` | 2 lineas | una idea le gana terreno a la otra |
| `chat` | lineas | conversación alternada, con remate |
| `cita` | texto | frase en cursiva con resaltador |
| `cinta` | texto | textura entre temas |
| `buscador` | texto, lineas (hasta 3) | una pregunta que se teclea y le caen sugerencias |
| `curva` | texto, datos (2 a 8) | cómo cambia algo paso a paso; el valor viaja en la punta |
| `avisos` | lineas | notificaciones que caen y se apilan |
| `pasos` | lineas | un proceso en orden sobre un camino que se dibuja |
| `tacha` | 2 lineas | lo viejo se tacha y lo nuevo entra mucho mayor |
| `tarjetas` | lineas | ideas que se pasan como un mazo |

## Grabaciones

Una escena `voz` puede llevar debajo una grabación de verdad, con su voz. 

```json
{ "pieza": "voz", "dura": 4.3, "toma": "clips/hola.mp4", "desde": 13.24, "texto": "Hoy te muestro algo sencillo" }
```

- `toma` es la ruta de un MP4 o MOV (H.264 u HEVC de 8 a 10 bits, con sonido AAC o sin sonido), contada desde donde se corre `corte`. `desde` es el segundo donde empieza; sin él, 0. Dos escenas seguidas con la misma toma en puntos distintos son un corte.
- **Imagen:** llena el cuadro y lo que sobra se recorta; `mira` (de -1, la izquierda, a 1, la derecha) dice qué lado se ve. `"encuadre": "entero"` la muestra completa sobre el suelo del estilo, con el subtítulo debajo: sirve para pantallas grabadas. Se toma el cuadro más cercano a cada instante, así que sirve cualquier cantidad de cuadros por segundo. Respeta los giros de 90, 180 y 270 grados que ponen los celulares.
- **HDR:** lo que graba un celular en HLG (iPhone con Dolby Vision 8.4 incluido) o en PQ (HDR10, HDR10+) se pasa solo a SDR al leer cada cuadro (`motor/gfx/hdr.blood`). La piel conserva su color, el blanco de referencia queda en 234 de 255 y los brillos se acomodan arriba sin quemarse. No se usa el brillo que declara cada archivo.
- **Velo:** negro, de y 1130 a 1200 y firme hasta abajo; la zona baja del subtítulo (y 1200 a 1536) queda entera adentro. Cada estilo usa sus tonos de letra clara y un velo justo para leerse hasta sobre una camiseta blanca (de 0,53 a 0,72). Por eso `suelo` no se usa con una toma.
- **Voz:** se pone en su sitio según los tiempos del archivo, se nivela a -16 LUFS por grabación (no por escena, para que un corte no cambie el volumen) y se cruza 8 ms en cada corte. Sale en mono, al centro. `"sonido": "no"` calla los efectos, no la voz.
- **Reloj:** con una toma el subtítulo no espera a la transición, porque la voz tampoco.
- **Encuadre:** `cerca` (de 1,0 a 1,35; 1,0 si no se pone) agranda la toma alrededor del punto a 40 % de alto y medio ancho, donde queda la cara o más abajo de ella. El velo y el subtítulo no se mueven. Alternar 1,0 y 1,12 entre escenas seguidas hace que el corte se vea querido y no un salto. Falta: fuera de ese rango, o en una escena sin toma.
- **Memoria:** del archivo solo se guarda el índice; cada cuadro se lee, se decodifica y se suelta (`app/toma.blood`). Con dos tomas 4K de 10 bits en una transición, el peor caso, el programa llega a 1,1 GB, y cada segundo cuesta unas tres veces más que en 1080p.
- Falta: que el archivo no exista, no se pueda leer, esté cortado, venga en 4:2:2, en 12 bits, en Dolby Vision perfil 5 o en H.264 con HDR o de 10 bits, en espejo o con varios cortes en su lista de ediciones; que `desde` más `dura` se pase del final; que `toma` o `desde` vayan en otra pieza; `desde` sin `toma`; `suelo` con `toma`.
- Consejo: el subtítulo cae fuera del velo, o la grabación no trae sonido.

## Armar: de la grabación al plan

`corte armar grabacion.mp4 palabras.json plan.json [estilo]` (cobalto si no se dice) escribe un plan con escenas `voz`, `subtitulo` `limpio`, `lugar` abajo, las rutas tal como se le dieron y `cerca` alterno. Las palabras salen de `corte palabras` y se pueden corregir antes a mano. No llama a ninguna red. Ante la duda, no quita.

- **Silencios:** se quita el de más de 0,45 s entre palabras, y el de antes de la primera y el de después de la última. Quedan 0,12 s antes de cada tramo y 0,15 s después; 0,22 s si termina en punto.
- **Muletillas:** `eh`, `em`, `mmm` y parecidas, solo con pausa (0,15 s o un signo) a los dos lados. `este` y `o sea` también son palabras de verdad: piden silencio a los dos lados.
- **Tomas repetidas:** 3 palabras o más repetidas, sin contar tildes, mayúsculas ni signos, a menos de 15 s. Se queda la última. La primera tiene que haber quedado partida (sin signo y más corta que la otra) o no haber dicho nada más que lo repetido (se perdona una palabra trabada: «cobr» y luego «cobrarle»). Fuera de ese caso las dos tienen que abrir frase. «No es lo que dices. No es lo que haces.» se queda.
- **Escenas:** de 1,2 a 5,5 s (la primera, hasta 3), en cuadros enteros. Se corta mejor en punto, luego en coma, luego en pausa, y sobre la palabra que entra. Ninguna palabra queda partida ni en dos escenas.
- **Sin destellos:** un trozo de menos de 1,2 s se alarga con el silencio de al lado; si ni así llega a 0,3 s, lo que lo encerraba se queda.
- **Nada se pierde en silencio:** por la salida de error va cada trozo quitado («quitado de 12,10 a 13,00 s (0,90 s): muletilla «eh»») y cuánto duraba y cuánto queda. Para devolver algo, se cambia `desde` y `dura` de la escena de al lado.
- Techo: solo ve los silencios que la transcripción deja entre palabras. Si estira una palabra sobre la pausa, esa pausa se queda.

## Subtítulos

Van aparte del estilo: cualquiera se combina con los cinco. Solo los usa `voz`. `"subtitulo"` en el plan vale para todo el video y en una escena lo cambia ahí; sin él sale `caja`, la de siempre. Muestra: `planes/subtitulos.json`.

| `subtitulo` | Cómo se ve | Suena | Idea tomada de |
|---|---|---|---|
| `caja` | una palabra por renglón, enorme, con una caja de acento que salta | `clic` por grupo | la original |
| `limpio` | una o dos líneas centradas; la palabra que suena, en acento | `clic` por grupo | render-pass-accent-word |
| `gigante` | contexto pequeño y la clave enorme, estirada a lo alto | `pop` en la clave | launch-gold-hero, cobalt-slide-stack, crimson-letter-blur |
| `editorial` | grotesca en mayúsculas y la clave en cursiva, escalonadas | `clic` por grupo | marigold-mixed-lockup, documentary-two-font |
| `ovalo` | un óvalo a mano alrededor de la clave (subrayado doble si es muy larga) | `papel` con el trazo | scribble-circle, ember-marker-word |
| `tiras` | tiras de papel rasgado, algo giradas; la clave en acento | `papel` por grupo | taped-labels, romance-ink-strip |

Las referencias son `lib/captions` de ai-video-library (MIT, © Aaryan6): se tomó la idea, no el código.

- **Tiempos:** los reales, si el plan trae `palabras` (ver abajo). Si no, parejos: `(dura − 0,4) / palabras` cada una.
- **Lugar:** `"lugar"` en el plan o en la escena: `centro` (por defecto) o `abajo`, que deja las seis formas entre y 1200 y 1536 para no tapar la cara de quien habla. Abajo la letra es menor: con la grabación de prueba nunca baja de 54 px.
- **Grupos:** `caja` reparte de a 3; los demás juntan hasta 3 o 4 (`agrupa`): cortan en las pausas, no parten lo resaltado y evitan dejar una palabra sola o terminar en «el», «de», «que»…
- **Clave** (`gigante`, `editorial`, `ovalo`, `tiras`): lo de `resalta`; si no hay, la palabra más larga del grupo que diga algo y, a igualdad, la última. Con `resalta`, `ovalo` y `tiras` marcan solo eso y los demás grupos van lisos (con `clic` en `ovalo`).
- En `caja` y `limpio`, lo resaltado se queda en acento. En letra de menos de 80 px el acento solo se usa si contrasta 4,5.
- Falta: un nombre que no existe, o `subtitulo` o `lugar` en una escena que no es `voz`.

### Con la voz de verdad

`"palabras": "ruta.json"` en el plan vale para todo el video (la ruta se busca desde donde se corre `corte`). Cada escena `voz` dice con `"desde"` en qué segundo de la grabación empieza y toma las palabras que empiezan entre `desde` y `desde + dura`. No lleva `texto`.

```json
{ "estilo": "cobalto", "palabras": "clips/hola.palabras.json", "lugar": "abajo",
  "escenas": [{ "pieza": "voz", "desde": 6.08, "dura": 3.44, "subtitulo": "gigante" }] }
```

El archivo lo hace `corte palabras` y se puede corregir a mano: `{"palabras": [{"t": "Mira,", "de": 1234, "a": 1400, "c": 0.98}]}`, con `de` y `a` en milisegundos desde el inicio de la grabación y `c` la confianza.

- Cada palabra se ve, o se marca, en el cuadro de su hora, y los sonidos caen con ella. La escena no espera a su transición: la voz ya va andando.
- Un silencio de 250 ms cierra grupo. Si nadie sigue hablando, el grupo se va 0,6 s después de su última palabra. Antes de la primera no se ve nada; sobre una toma, si suena en los primeros 0,155 s de la escena, su texto entra con el corte y el primer cuadro no queda vacío.
- En `caja` sobre una toma, la palabra que suena se ve entera mientras la caja viaja hacia ella.
- Un grupo procura no terminar en una palabra que dura menos de 0,22 s, porque no se alcanza a leer.
- `caja` también agrupa con las pausas, hasta 3 palabras.

**`corte palabras`** manda la voz de la grabación, no la imagen, a Deepgram (nova-3, español) y cobra una petición cada vez. La llave va en la variable de entorno `DEEPGRAM_API_KEY` y no se escribe en ninguna parte. `DEEPGRAM_URL` cambia el servidor para probar sin gastar; sin cifrar solo se acepta en este mismo equipo.
Usa los paquetes oficiales `http` y `tls` de Blood. **Sus autores avisan que su TLS no está auditado.**

## Sonido

Hay 46 efectos fabricados por código (`sonido/`), sin archivos de audio, y se colocan solos en el cuadro del movimiento que se ve.
`corte sonidos <carpeta>` los escribe en WAV para oírlos.
Cada pieza declara sus golpes donde calcula ese movimiento (`Lienzo.suena`); `app/pistas.blood` aplica las reglas.

| Efecto | Qué lo dispara |
|---|---|
| `barrido` | entrada `barrido` |
| `barrido-rapido` | entrada `empuje` |
| `barrido-grande` | entrada `circulo` |
| `acercar` | entrada `acerca` |
| `barrido-doble` | el muro de `cinta` |
| `deslizar` | la tarjeta que sale en `tarjetas` |
| `golpe-grave` | palabra resaltada de `golpe`; renglón resaltado de `apilado`; quien gana en `versus`; lo nuevo de `tacha` |
| `golpe-seco` | las demás palabras de `golpe`; el cartel completo de `apilado` |
| `pop` | el visto de `lista`; mensaje de `chat`; paso de `pasos`; sugerencias de `buscador` |
| `clic` | cambio de grupo en `voz` sin grabación (sobre una toma calla); sugerencia elegida en `buscador` |
| `tecla` | cada letra de `buscador` |
| `tic` | el contador de `cifra`; las barras de `barras`; los puntos de `curva` |
| `campanita` | el número de `cifra` al parar, el último punto de `curva` y la barra resaltada |
| `caja` | lo mismo que `campanita` cuando la unidad es dinero ($, USD, COP, €, pesos…) |
| `subida` | antes del golpe grande de `golpe` y `versus` |
| `acierto` | el aviso resaltado de `avisos`; la tarjeta resaltada |
| `error` | el trazo de `tacha` |
| `notificacion` | cada aviso de `avisos`; el remate de `chat` |
| `papel` | la entrada `persiana`; el resaltador de `cita` y `pasos` |

Estos solo suenan si el plan los pide:

| Para | Efectos |
|---|---|
| Cambios de escena | `barrido-entra`, `barrido-sale`, `barrido-golpe` |
| Impacto | `piedra`, `piedra-rota`, `piedra-roce` |
| Tensión y cierre | `subida-brillo`, `subida-larga`, `platillo`, `succion`, `bajada` |
| Interfaz y texto | `pop-texto`, `vidrio`, `tecleo`, `contador` |
| Premio | `brillo`, `destello` |
| Papel y cámara | `papel-corto`, `cinta`, `marcador`, `obturador`, `flash` |
| Digital y cinta | `glitch`, `glitch-largo`, `frenazo`, `rebobina`, `disco` |

En el plan, `"sonido"` es opcional:

- En el plan: `"auto"` (por defecto) o `"no"`, que quita los efectos; sin una toma que hable, el video queda sin pista de audio.
- En una escena: `"auto"`, `"no"` (calla también su entrada, pero no la voz de una toma) o el nombre de un efecto: entonces en esa escena suena solo ese, una vez, en su momento clave.

Reglas de buen gusto: nunca dos golpes a menos de 0,25 s (gana el de más peso; `tecla` y `tic` van en serie);
el mismo efecto no suena idéntico dos veces seguidas; la mezcla llega a -4 dBFS como mucho y lo decodificado no pasa de -1,5 dBTP.
Quedan cerca de -24 LUFS a propósito, por debajo de la voz, que va a -16.

## Reglas de edición (`app/reglas.blood`)

Se comprueban sobre el plan y sobre dónde queda cada texto. **Una falta impide hacer el video; un consejo solo avisa.**

- Falta: menos de 0,5 s más 0,3 s por palabra, y 0,3 s más si entra con transición o es `tacha`. Con una toma el ritmo lo pone quien habla, que va más aprisa que la lectura en silencio: ahí solo se rechaza menos de 0,14 s por palabra, que nadie alcanza a decir. Con la hora real de las palabras no se exige nada. Escena de menos de 0,3 s o más de 30 s.
- Falta: un archivo de `palabras` que no existe, no se entiende o trae los tiempos desordenados; un trozo donde no empieza ninguna palabra; `texto` en una `voz` de un plan con `palabras`; `desde` donde no hace nada.
- Falta: una palabra que nunca se queda quieta para leerse, o un número que no llega a su valor final.
- Falta: texto de menos de 40 px, contraste menor que 4,5 (3 desde 80 px), texto encimado, o un signo que la fuente no trae (emojis, «✓»).
- Falta: un campo que la pieza no usa, un `resalta` que no está en la escena, o una clave que nadie conoce.
- Falta: un `sonido` que no existe.
- Falta: un número que no se puede escribir tal cual (hasta un billón y dos decimales). `barras` no acepta negativos: para eso está `curva`.
- Falta: texto fuera de la zona que se lee (x 84 a 900, y 270 a 1536), que queda bajo los botones o la cabecera de TikTok e Instagram. Con `lugar` abajo, desde y 1200.
- Consejo: escena de más de 6 s, gancho de más de 3 s, tres piezas o tres suelos iguales seguidos (salvo con tomas), transiciones especiales en más de un tercio de las escenas. Con la hora real: más de 4,5 palabras por segundo (solo si la voz no se oye: con una toma con sonido el ritmo es el de quien habla y editar no lo cambia), una palabra que la escena corta a la mitad o una que se va antes de leerse.

## Qué hay

| Carpeta | Qué es |
|---|---|
| `app/` | Lo nuestro: `ritmo` (curvas), `estilo`, `texto` (limpiar y partir palabras), `letra`, `lienzo` (dibujar y anotar), `piezas` y `piezas2`, `subtitulos`, `toma` (grabaciones), `plan`, `palabras` (la hora de cada una), `silencios` (qué se quita), `armar` (escenas y plan), `transcribe` (Deepgram), `pistas` (qué suena y cuándo), `reglas`, `main` |
| `leer/` | Lo nuestro: darle a los lectores de `motor/` su cabecera y sus cuadros. Lo usan `app` y `mirar` |
| `sonido/` | Lo nuestro: los 46 efectos, la voz (`voz`: nivel, cruces y paso a 48 kHz), la mezcla, el limitador y el WAV. Recetas a partir de `make_sfx.py` (MIT, ver `NOTICE.md`) |
| `motor/` | Dibujo, fuentes y codificadores H.264 y AAC, copiados de bloodmotion v0.5.0 (Apache-2.0, ver `ORIGEN`, `LICENSE`, `NOTICE-bloodmotion.md`). Es Blood puro. No se copió nada de su lector de HTML, de su JavaScript ni de lo que llama a C o a FFmpeg |
| `fuentes/` | Bricolage Grotesque, Instrument Serif (OFL) |
| `planes/` | `muestra.json` usa las diez primeras piezas y `muestra2.json` las otras seis. `subtitulos.json` recorre los seis subtítulos. `voz/` son archivos de palabras inventados para `casos.txt`, que lleva un caso por renglón: `bien\|plan` o `mal\|aviso esperado\|plan` |
| `notas/firmas.txt` | Firmas del motor que usa `app/` |
| `tools/en_taller.sh` | Compila y corre dentro de un contenedor con tope de CPU y memoria. La primera vez baja Blood (`tools/blood.sh`) |
| `tools/casos.sh` | Pasa `planes/casos.txt` por las reglas en los cinco estilos. Todo fallo nuevo entra ahí antes de corregirlo |
| `tools/arbitro_toma.py` | Compara un video hecho con tomas contra las grabaciones, con FFmpeg como árbitro: imagen, desfase de la voz y chasquidos |
| `tools/arbitro_diez.py` | Compara cada cuadro HEVC de 8 a 10 bits con FFmpeg, antes de pasar nada a 8 bits. FFmpeg 7.0.2 falla con SAO y bloques de 16: ahí manda el MD5 que deja el codificador |
| `tools/hoja.py` | Hoja con 3 capturas por escena, decodificadas con FFmpeg como árbitro ajeno |
| `tools/horas.py` | En qué cuadro del video aparece de verdad cada palabra, contra su hora en la transcripción |
| `tools/temblor.py` | Mide si el texto tiembla en un acercamiento lento |

## Mirar un video hecho (`mirar/`)

```
corte medir <video.mp4|mov> <carpeta>      medida.json, hoja.png y sonido.wav
corte huella <video> <sonido.f32>          suma de cada cuadro, para comparar con otro lector
```

Lee H.264, HEVC de 8 a 10 bits (el HDR lo mide ya pasado a SDR) y AAC, hasta 4 minutos. Mide lo que se cuenta; lo que se reconoce (letra, subtítulos, objetos) lo mira el agente en `hoja.png`, y las palabras salen de transcribir `sonido.wav`.

| En `medida.json` | Qué dice |
|---|---|
| `ritmo` | cambios por minuto y cuánto dura cada plano |
| `cambios` | cuándo y de qué tipo: `corte`, `mismo fondo` (otro contenido), `misma toma` (algo entra o un salto), `acercamiento`, `transición` |
| `planos` | cuánto se acerca o aleja cada uno (%) y cuánto se mueve |
| `acabado`, `colores` | luz, contraste, viveza y los colores que más ocupan |
| `sonido` | volumen, silencio, golpes, y si caen con los cambios más de lo que caerían por azar |

`tools/compara_lectura.py` compara la lectura con FFmpeg: en ocho videos reales, 3.650 cuadros idénticos.

Límites: `acerca` se engaña cuando los objetos se mueven sobre un fondo fijo; en un HE-AAC de prueba 4 de 397 paquetes de sonido difieren de FFmpeg; un golpe de sonido no dice si es efecto, música o voz.

## Compilar y probar

```sh
tools/en_taller.sh bash -c 'blood check --all-errors'
tools/en_taller.sh bash -c 'cd app && blood test -k corte. --engine native && blood test -k sonido. --engine native'
tools/en_taller.sh bash -c 'cd orden && blood build -o /corte/salida/corte'
tools/en_taller.sh tools/casos.sh          # después de compilar
```

La primera vez en una máquina, o si cambia `package.lock`, hace falta red para bajar los paquetes: `RED=bridge`.

Las pruebas propias del motor (`kilat.`) necesitan las fuentes de bloodmotion en `fonts/`: se montan con `MONTAR="-v <carpeta>:/corte/fonts:ro"`.

## Cuidados

- Las fuentes no van dentro del binario: las busca en `fuentes/` de donde se corre, y si no, junto al binario o una carpeta más arriba.
- `hacer` escribe en `<salida>.parte` y la renombra al terminar: un video a medias nunca queda con el nombre final.
- Blood fijado en 0.0.26: publica casi a diario y rompe cosas entre versiones. Se sube a propósito, con las pruebas en verde.
- Cambios propios en el motor: `gfx/keep.blood:19` (`i.to_owned()` pasó a `i`, lo exige 0.0.26) y `gfx/glyph.blood` (`TALL` de 190 a 24: estampadas en píxeles enteros, las letras temblaban en los acercamientos).
- Y en `lee_mp4`: `mp4_index_track_samples` (el índice sin cargar el archivo) y `corte.blood` (giro, lista de ediciones y color).
- En `lee_hevc`: 9 bits además de 8 y 10, `look` (qué color dice el video), `take_wide` (las muestras sin tocar) y una imagen menos a la vez en 4K de 10 bits. Van marcados con «(Corte)».
- FFmpeg solo como árbitro en `tools/`. El programa no lo llama.
