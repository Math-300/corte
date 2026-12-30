# La mesa de edición

Página propia dentro de Hermes donde varios editores (agentes) hacen varios videos a la vez y una persona decide.
Se ve quién tiene cada video, qué le está haciendo, qué sigue en la fila y todo lo terminado.

`tools/panel.sh` revisa, prueba, compila y arma `salida/panel.html`, que abre sin servidor.

- **De verdad:** el motor que pinta, los efectos de sonido, las reglas, la línea de tiempo, los cambios y volver atrás.
- **De verdad también:** el reparto (`cola/`): fila, turnos, revisión cruzada, tope y máquina. Es la lógica que usará el servidor.
- **En Hermes,** los videos, los editores y lo guardado salen de la mesa (`mesa/`). El archivo suelto usa una muestra (`muestra.blood`).

## La regla que ordena todo

**Una sola puerta.** Persona y agentes cambian el video con las mismas acciones. Cada acción guarda quién fue, en qué escena, qué hizo y cómo
estaba antes. De ahí sale lo demás: ver el trabajo en vivo, volver atrás, comparar versiones y trabajar varios a la vez sin pisarse.

## Varios videos a la vez (`cola/`)

- **Paralelo y fila juntos:** se edita hasta `cupo` videos (hoy 5); el resto espera en orden y entra solo cuando alguien se desocupa.
- **Un editor lleva su video de principio a fin** y pasa por los oficios. **Otro distinto lo revisa.** Revisar va antes que empezar uno nuevo.
- **Pausar no quita lo empezado:** solo impide tomar trabajo nuevo.
- **Un editor que se cae no bloquea nada:** quince minutos sin señal y el video vuelve a la fila con lo avanzado; a los tres intentos queda `Atascado`.
- **El MP4 se hace después del visto bueno, de dos en dos.** Medido en un servidor de 2 núcleos (4 GB, video de 20 s): uno solo 45 s; dos a la vez 28 s por
  video; cinco a la vez también 28 s por video, pero el primero sale a los 139 s.

## La sala (todos los videos)

| Zona | Qué muestra | Qué se hace ahí |
|---|---|---|
| Izquierda | La fila, en orden | Pedir un video, subirlo de primero, sacarlo, cambiar cuántos se editan a la vez |
| Centro | Una tarjeta por editor que trabaja: su video en vivo, oficio, paso y último cambio. En reposo, qué video tomará cada uno | Abrir el video en la mesa |
| Franja | Editores libres y la máquina con sus dos puestos | |
| Abajo | Los que esperan visto bueno y los listos | Aprobar, abrir, traer los que no caben |

## La mesa (un video abierto)

| Zona | Qué muestra | Qué se hace ahí |
|---|---|---|
| Arriba | Nombre, duración, faltas | Volver a la sala, aprobar |
| Izquierda | El editor que tiene el video, su oficio y lo que hace ahora; los cambios, del último al primero | Empezar, pausar, volver a cualquier punto, pedir algo |
| Centro | El video, pintado por el motor | Reproducir; seguir al editor que trabaja, o soltarse y revisar por su cuenta |
| Junto al video | La escena elegida y lo que la revisión le encontró | Texto, duración, fondo, duplicar, quitar; abrir su transición, sonido o subtítulo |
| Último cambio | Quién tocó la escena y qué hizo, con el antes y el ahora | Dejarlo como antes. Si el cambio no se ve (duración, sonido), lo dice en palabras |
| Derecha | Biblioteca: estilos, subtítulos, piezas, transiciones, sonidos | Tocar y queda aplicado. Las miniaturas usan la escena propia, no un ejemplo |
| Abajo | Escenas, grabación, efectos | Mover, estirar, saltar a un momento |

Tinta de noche verde azulada, y un color por oficio: el mismo en la tarjeta, la barra de pasos, el borde de la escena que se toca y la lista de
cambios. Brasa es solo lo que decide la persona; blanco, lo elegido. Un único botón en degradado a la vez.

## Los oficios

| Oficio | Se encarga de |
|---|---|
| Guion | Escribir y ordenar las ideas |
| Montaje | Cortes, orden, duración, transiciones |
| Subtítulos | Cómo se lee la voz |
| Sonido | Efectos y voz |
| Color | Estilo, fondo y letra |
| Revisión | Que se lea, que respire y que cumpla las reglas |

Los editores (Nilo, Vera, Bruno, Alma e Iris son nombres de muestra) pasan por todos los oficios.

- **Un video, un editor:** nadie más lo toca mientras lo tiene; así no se pisan.
- **La persona manda:** si toca una escena que un editor tiene tomada, el editor la suelta y vuelve a leerla antes de seguir.
- **Revisión no edita:** devuelve la escena a quien le toca, con el motivo.
- **Visto bueno:** exportar y publicar son de la persona.

## Cómo está hecho

```
 agentes de Hermes ── herramientas ──┐
                                     ├── servicio.py ── corte mesa: guarda los videos y reparte ── corte maquina: hace el MP4
 panel en Hermes ──── puerta ────────┘
   └── panel.wasm (Blood): pantalla + motor
```

- **`mesa`:** las reglas del reparto y de los cambios, sin disco ni red. `orden/mesa.blood` la guarda con candado.
- **`panel`** (este paquete): pantalla y motor juntos, en un módulo para navegador. Lo que se ve al editar lo pinta el mismo código que exporta.
- **`copia`:** el navegador no tiene la grabación; `corte copia` le saca diez fotos pequeñas por segundo y la voz.
- **Lo que no puede ser Blood:** la entrada que Hermes exige (`plugin.js` y Python), el adaptador de navegador que trae Blood (`ui.web`) y
  `web/puente.js`, que pone en pantalla los cuadros y el sonido ya calculados. Ninguna decide nada del video.

## Lo que se midió (29-dic-2026, Chromium sin tarjeta gráfica)

- Módulo de 2,6 MB con motor y pantalla. Reproduce a 28 cuadros por segundo; cada cuadro cuesta 6,4 a 6,9 ms de 33 disponibles.
- Sala con cinco editores: de 6 a 20-23 cuadros por segundo, con carga 4,8 del servidor. Lo caro era repintar las cinco miniaturas en cada cuadro;
  ahora se turnan (primero el video abierto, luego la que más espera).
- Se acomoda de 1024 × 700 a 1920 × 1080. El teléfono no está hecho.

## Trampas de `ui.web` (Blood 0.0.26)

- Mide todas las letras iguales y no parte párrafos: usar siempre `dice` y `parrafo` (`letras.blood`), que miden con la fuente real.
- La fuente tiene corte óptico: el navegador pinta la letra chica con `opsz` 12 y el motor mide con 96. `Lienzo.avances` ya usa 12.
- Pasa los fondos a la capa del texto: los cuadros del motor van por encima de `#labels` y por debajo de `#overlay`.
- El tamaño de la ventana cambia sin volver a dibujar: hay que llamar `win.invalidate()`.
- Un arrastre se queda con el clic: elegir se resuelve al soltar sin haber movido.
- Pintar a 1080 × 1920 y reducir costaba 58 ms por cuadro solo en copias; el motor pinta al tamaño en que se ve.
