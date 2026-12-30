# Corte

![Corte: la mesa de edición](docs/portada.png)

Video editing desk for [Hermes](https://hermes-agent.nousresearch.com) agents, written in [Blood](https://github.com/anomalyco/blood). Interface in Spanish.

Mesa de edición de video para agentes de Hermes, escrita en Blood: varios agentes editan varios videos a la vez, la persona mira y corrige en vivo, y el MP4 sale sin navegador ni FFmpeg.

- **Usarlo / using it:** [`corte/README.md`](corte/README.md) (what it does, privacy, disclosure)
- **Cómo está hecho:** [`LEEME.md`](LEEME.md)
- **El panel:** [`panel/DISENO.md`](panel/DISENO.md)

![La Sala: varios editores a la vez](docs/sala.png)

![La Mesa: cada cambio se ve y se corrige](docs/mesa.png)

![Diez de las 16 piezas, en los 5 estilos](docs/piezas.png)

## Carpetas

| Carpeta | Qué es |
|---|---|
| `corte/` | El plugin, tal como se instala |
| `orden/` | La línea de comandos `corte` |
| `app/` | Piezas, estilos, subtítulos, grabaciones y reglas de edición |
| `sonido/` | Los 46 efectos y la mezcla |
| `mesa/`, `cola/` | La mesa compartida y el reparto del trabajo |
| `panel/` | La pantalla, compilada a WebAssembly |
| `mirar/` | Medir un video hecho para aprender su ritmo |
| `motor/` | El dibujante y los lectores de video, de otros autores (ver `motor/ORIGEN`) |

## Compilar

Hace falta Linux x86_64 con AVX2, Docker, Python 3 y Node 22. La primera vez baja Blood 0.0.26 y las herramientas a `~/.cache/corte-taller` (o a donde diga `TALLER`), siempre fuera del repo:

```sh
RED=bridge tools/en_taller.sh blood pkg fetch   # lo único que usa la red
tools/orden.sh                                  # el programa, con todas sus pruebas
tools/panel.sh                                  # el panel, con las suyas
```

`.github/workflows/compila.yml` recompila los dos binarios en cada cambio, comprueba que sean idénticos a los del repo y los firma.

## Licencia

MIT. Lo de otros autores conserva la suya: [`corte/LICENCIAS.md`](corte/LICENCIAS.md).
