# Corte

A video editing desk for Hermes agents. Several agents edit several vertical videos at the same time from one shared queue, you watch every change live and correct it, and the MP4 comes out without a browser and without FFmpeg. The interface and the captions are in **Spanish**.

Una mesa de edición de video para agentes de Hermes. Varios agentes editan varios videos a la vez desde una misma fila, usted ve cada cambio en vivo y lo corrige, y el MP4 sale sin navegador ni FFmpeg.

## Qué hace

- **De la grabación al plan.** Pasa la voz a palabras con su hora, quita silencios, muletillas y tomas repetidas, y arma las escenas.
- **Subtítulos con la hora real** de cada palabra, en 6 estilos.
- **16 piezas** (gancho, cifra, barras, curva, lista, chat, versus, cita…), **5 estilos**, **6 transiciones** y **46 efectos de sonido**, combinables.
- **Reglas de edición** que se revisan antes de entregar: tiempo de lectura, palabras cortadas, letra mínima, zonas seguras.
- **Trabajo en paralelo.** Hasta el cupo que usted ponga se edita a la vez; lo demás espera en la fila. Si hay otro agente trabajando, él revisa antes de que le llegue a usted; si hay uno solo, revisa lo suyo.
- **Usted decide.** La guía le pide al agente esperar su visto bueno antes de mandar hacer el MP4.

## Cómo se usa

1. Instale el plugin y abra **Corte** en la barra lateral de Hermes Desktop.
2. Pida a un agente: «Edita `/ruta/grabacion.mp4` con Corte y déjalo listo para que lo revise».
3. Mire el video en la mesa, cambie lo que quiera o escriba un pedido, y apruébelo.

Los agentes usan `corte_mesa`, `corte_prepara`, `corte_escribe`, `corte_cuadro`, `corte_mide` y `corte_catalogo`. La guía para ellos es la skill `editar`.

## Requisitos

- Hermes 1.1.0 o más nuevo, corriendo en **Linux de 64 bits (x86_64) con AVX2**, que tienen casi todos los procesadores desde 2015. Hermes Desktop puede estar en otro equipo.
- Grabaciones en MP4 o MOV con sonido AAC: H.264 de 8 bits, o HEVC de 8 a 10 bits. No admite 4:2:2 ni video en espejo.
- Videos terminados de hasta 3 minutos.
- Opcional: `DEEPGRAM_API_KEY`, para pasar la voz a palabras. Sin ella funciona todo lo demás, y puede dar sus propias palabras con hora.

## Privacidad: sus grabaciones

- **El programa no envía la imagen a ninguna parte.** El video se corta, se dibuja y se guarda en su equipo.
- **Su agente sí la ve.** Antes de entregar mira fotos del video, y para editar lee lo que se dice. Esas fotos y ese texto van al modelo que usted tenga puesto en Hermes, igual que cualquier imagen que le muestre en un chat. Si no quiere que salgan, use un modelo que corra en su equipo, y revise también el modelo de visión (`auxiliary.vision`): Hermes puede mandarle las fotos a ése.
- **Solo si usa Deepgram**, se envía la voz (sonido a 16 kHz, un canal) a `api.deepgram.com`. Se pide siempre `mip_opt_out=true`, para que no la usen en su programa de mejora de modelos. Lo recibido se guarda para no enviar dos veces la misma grabación; se vuelve a enviar si el archivo cambia, se mueve o si usted ya retiró sus videos.
- Un archivo que no abra como video no se envía, tenga el nombre que tenga.
- El panel solo puede ver las grabaciones que ya están en la mesa, no otros archivos del disco.
- Lo guardado queda en `<raíz de Hermes>/plugin-data/corte`, legible solo por el usuario que corre Hermes. La mesa es **una sola para todos los perfiles** de ese equipo.
- **Retirar un video lo borra de verdad:** versiones, fotos, MP4, copia liviana, palabras y lo que decían de él los diarios. Su grabación original no se toca.
- Lo que un agente mide de un video ajeno con `corte_mide` (una hoja de fotos y su sonido) se borra al medir otro, pasada una semana.

## What it does on your machine (disclosure)

- **Network:** only `https://api.deepgram.com`, only when a transcript is requested, with your own key. Audio only. No telemetry. Separately, the agent looks at JPG stills of the edit and reads the transcript, so both reach **whatever model you configured in Hermes** (stills may go to the separate `auxiliary.vision` model), like any image or text you show it. The TLS client is the one that ships with the Blood language; **its authors state that it has not been audited**.
- **Files read outside its own folder:** the recordings and word files an agent names by full path.
- **Files written:** only under `<Hermes root>/plugin-data/corte` (owner-only permissions), or under `CORTE_CARPETA` if you set that variable. There is **one desk per machine, shared by every Hermes profile**: an agent in one profile can open videos queued from another.
- **CPU:** the bundled program needs x86-64 with AVX2.
- **Processes:** runs its own bundled program `bin/corte` with a fixed argument list and no shell. `corte maquina` (renders the approved videos, two at a time) and `corte copia` (makes the small preview copy) run in the background under `nice` and exit when there is nothing left to do. They do not inherit the Hermes environment or its keys.
- **Agents may approve:** the `aprueba` order is available to agents. The skill tells them to use it only after you say yes; it renders a file and publishes nothing.
- **Binaries:** `bin/corte` and `web/panel.wasm` are compiled from the source in this repository by GitHub Actions and carry a build attestation. Check it yourself: `gh attestation verify bin/corte --repo Math-300/corte`.

## Licencia

MIT, ver `LICENSE`. Incluye obras de otros, con sus licencias, en `LICENCIAS.md`.
