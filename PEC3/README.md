# ¿Qué turista gasta más en un hotel?

Lo que cuentan las reservas de dos hoteles portugueses, 2015-2017.

PEC3 de Visualización de datos (M2.859), Máster Universitario en Ciencia de Datos, UOC. Autor: Vasily Griaznov.

**[Ver la visualización](https://vasilygrz.github.io/visualizacion_de_datos_uoc/PEC3/presentation/historia.html)** - [Ver el notebook](notebook/hotel_bookings.ipynb)

## Contenido

| Ruta | Contenido |
| --- | --- |
| `notebook/hotel_bookings.ipynb` | Analítica visual: reproducción del tutorial de la asignatura, análisis propios, tabla de *insights* y uso de la IA |
| `presentation/historia.html` | Visualización narrativa, en un solo archivo que funciona sin conexión |
| `presentation/diapositivas.html` | Diapositivas del vídeo (Quarto) |
| `src/` | Código de los gráficos |
| `data/hotel_bookings.csv` | Datos originales |

## Cómo ejecutarlo

Con [uv](https://docs.astral.sh/uv/), desde la carpeta `PEC3/`:

```bash
uv sync
uv run jupyter lab notebook/hotel_bookings.ipynb   # notebook
uv run src/graficos_historia.py                    # historia.html
uv run src/figura_validacion.py                    # figura de la diapositiva 4
```

El texto de la historia se edita en `presentation/historia_plantilla.html`.

## Datos y licencia

- Datos: Antonio, N., de Almeida, A. y Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief, 22*, 41-49. https://doi.org/10.1016/j.dib.2018.11.126. Licencia CC BY 4.0.
- Código: licencia [MIT](../LICENSE).
