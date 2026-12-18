"""
Gráficos de la visualización narrativa, con plotly.

    uv run src/graficos_historia.py

Cada gráfico responde a la pregunta que deja abierta el anterior:

1. quien_reserva: ¿quién llena el hotel de playa? % de reservas por trimestre y origen.
2. reservas_vs_ingreso: ¿aporta cada uno lo que reserva? % de reservas y % de ingreso en primavera.
3. precio: ¿es porque pagan más por noche? No: pagan menos.
4. noches: entonces, ¿por qué? Porque se quedan más noches.
5. dos_hoteles: ¿ocurre solo en la playa? Precio, noches y gasto, con un botón Lisboa / Algarve.

Guarda cada uno en presentation/graficos/ (HTML y CSV con sus cifras) y los une con el texto de
presentation/historia_plantilla.html en un solo archivo, presentation/historia.html.

Los gráficos 1 y 2 usan todas las reservas no canceladas (apartado 4.5 del notebook). Los gráficos 3, 4 y 5
usan parejas sin duplicados y con precio > 0 (apartados 4.5 y 4.6), y medias en lugar de medianas, para que
se cumpla precio por noche × noches = gasto por estancia (apartado 4.7).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

RAIZ = Path(__file__).resolve().parents[1]
PRESENTACION = RAIZ / "presentation"
GRAFICOS = PRESENTACION / "graficos"

# Regiones M49 de Europa, con los códigos de país de los datos.
REGIONES = {
    "Norte": "GBR IRL ISL NOR SWE FIN DNK EST LVA LTU FRO IMN JEY GGY",
    "Centro": "FRA DEU BEL NLD LUX CHE AUT LIE MCO",
    "Sur": "ESP ITA GRC MLT HRV SVN SRB BIH ALB MKD MNE AND SMR GIB",
    "Este": "POL CZE SVK HUN ROU BGR RUS UKR BLR",
}
REGION_DE_PAIS = {pais: region for region, paises in REGIONES.items() for pais in paises.split()}
REGION_DE_PAIS["PRT"] = "Portugal"

# La historia compara dos orígenes; el resto va en gris.
COMPARADOS = ["Portugal", "Norte de Europa"]
ORIGENES = [*COMPARADOS, "Otros"]
ORIGEN_DE_REGION = {"Portugal": "Portugal", "Norte": "Norte de Europa"}

# Colores de Okabe e Ito, distinguibles con daltonismo.
COLOR = {"Portugal": "#009E73", "Norte de Europa": "#0072B2", "Otros": "#BBBBBB"}
TINTA, TINTA_SUAVE, REJILLA = "#222222", "#666666", "#E5E5E5"
FUENTE = "Arial, Helvetica, sans-serif"

ESTACIONES = {
    "T1": "Invierno<br>(ene-mar)",
    "T2": "Primavera<br>(abr-jun)",
    "T3": "Verano<br>(jul-sep)",
    "T4": "Otoño<br>(oct-dic)",
}

# Título, formato de la cifra y eje de cada medida. El eje es el mismo en los dos hoteles.
MEDIDAS = {
    "precio": {"titulo": "Precio por noche", "formato": "{:.0f} €", "eje": [0, 195]},
    "noches": {"titulo": "Noches por estancia", "formato": "{:.1f}", "eje": [0, 9]},
    "estancia": {"titulo": "Gasto en el hotel por estancia", "formato": "{:.0f} €", "eje": [0, 980]},
}

NOTA_DATOS = (
    "Datos: Antonio, Almeida y Nunes (2019), Hotel booking demand, CC BY 4.0. "
    "Reservas no canceladas, 2015-2017."
)


# Datos


def fecha_llegada(datos: pd.DataFrame) -> pd.Series:
    """
    Fecha de llegada, a partir de sus tres columnas (año, mes en inglés y día).
    """
    anio = datos["arrival_date_year"].astype(str)
    dia = datos["arrival_date_day_of_month"].astype(str)
    return pd.to_datetime(anio + " " + datos["arrival_date_month"] + " " + dia, format="%Y %B %d")


def cargar() -> pd.DataFrame:
    """
    Reservas no canceladas y con país, con las columnas derivadas que usan los gráficos.
    """
    original = pd.read_csv(
        RAIZ / "data" / "hotel_bookings.csv", keep_default_na=False, na_values=["NA"], low_memory=False
    )
    return (
        original
        .assign(
            duplicada=original.duplicated(),
            llegada=fecha_llegada,
            noches=pd.col("stays_in_week_nights") + pd.col("stays_in_weekend_nights"),
            pareja=(pd.col("adults") == 2) & (pd.col("children").fillna(0) == 0) & (pd.col("babies") == 0),
            grupo=pd.col("country").map(REGION_DE_PAIS).fillna("Resto"),
        )
        .assign(
            trimestre="T" + pd.col("llegada").dt.quarter.astype(str),
            origen=pd.col("grupo").map(ORIGEN_DE_REGION).fillna("Otros"),
            # Un precio negativo cuenta como 0.
            ingreso=pd.col("adr").clip(lower=0) * pd.col("noches"),
        )
        .query("is_canceled == 0 and country != 'NULL'")
    )


def medias_parejas(reservas: pd.DataFrame) -> pd.DataFrame:
    """
    Medias por hotel, trimestre y origen, de modo que precio × noches = estancia.
    """
    parejas = reservas.query("pareja and not duplicada and adr > 0 and origen in @COMPARADOS")
    medias = (
        parejas
        .groupby(["hotel", "trimestre", "origen"])
        .agg(parejas=("adr", "size"), ingreso=("ingreso", "sum"), noches_totales=("noches", "sum"))
        .assign(
            precio=pd.col("ingreso") / pd.col("noches_totales"),
            noches=pd.col("noches_totales") / pd.col("parejas"),
            estancia=pd.col("ingreso") / pd.col("parejas"),
        )
    )
    assert medias["parejas"].min() >= 50, "Hay grupos con muy pocas parejas"
    return medias[["parejas", *MEDIDAS]]


# Piezas comunes a los gráficos


def texto_titulo(titulo: str, subtitulo: str) -> str:
    """
    Título en negrita y, debajo, el subtítulo en gris.
    """
    return f"<b>{titulo}</b><br><span style='font-size:14px;color:{TINTA_SUAVE}'>{subtitulo}</span>"


def dar_estilo(fig: go.Figure, titulo: str, subtitulo: str, alto: int, margen_superior: int = 110) -> None:
    """
    Aplica el título, la tipografía, los márgenes y la leyenda comunes a toda la historia.
    """
    fig.update_layout(
        title={
            "text": texto_titulo(titulo, subtitulo),
            "x": 0, "xanchor": "left", "y": 1, "yanchor": "top", "pad": {"t": 16},
        },
        font={"family": FUENTE, "size": 14, "color": TINTA},
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=alto,
        # Coma decimal y punto para los miles.
        separators=",.",
        margin={"l": 70, "r": 30, "t": margen_superior, "b": 50},
        hoverlabel={"bgcolor": "white", "font": {"family": FUENTE, "size": 13}},
        legend={
            "orientation": "h", "x": 0, "xanchor": "left", "y": 1.02, "yanchor": "bottom",
            "title": None, "traceorder": "normal",
        },
    )


def unir_puntos(fig: go.Figure, tabla: pd.DataFrame, filas: list[str], grosor: int, **opciones) -> None:
    """
    Línea gris entre las dos columnas de cada fila. Un hueco (None) separa una línea de la siguiente.
    """
    inicio, fin = tabla.columns
    extremos = tabla.assign(hueco=None)[[inicio, fin, "hueco"]]
    fig.add_scatter(
        x=extremos.to_numpy().ravel(),
        y=np.repeat(filas, 3),
        mode="lines",
        line={"color": REJILLA, "width": grosor},
        showlegend=False,
        hoverinfo="skip",
        **opciones,
    )


def comparar_origenes(fig: go.Figure, medias: pd.DataFrame, medida: str, columna: int = 1, **opciones) -> None:
    """
    Una medida por trimestre: un punto por origen, con la cifra en el lado exterior.
    """
    titulo, formato = MEDIDAS[medida]["titulo"], MEDIDAS[medida]["formato"]
    valores = medias[medida].unstack()[COMPARADOS]
    estaciones = valores.index.map(ESTACIONES)
    opciones = {"row": 1, "col": columna, **opciones}

    unir_puntos(fig, valores, estaciones, grosor=5, **opciones)
    for origen in COMPARADOS:
        es_el_menor = valores[origen] == valores.min(axis=1)
        fig.add_scatter(
            x=valores[origen],
            y=estaciones,
            name=origen,
            legendgroup=origen,
            showlegend=columna == 1,
            mode="markers+text",
            marker={"size": 14, "color": COLOR[origen], "line": {"color": "white", "width": 2}},
            text=valores[origen].map(formato.format).str.replace(".", ",").radd(" ").add(" "),
            textposition=np.where(es_el_menor, "middle left", "middle right"),
            textfont={"size": 13, "color": TINTA},
            cliponaxis=False,
            customdata=medias["parejas"].unstack()[origen],
            hovertemplate=(
                f"<b>{origen}</b><br>%{{y}}<br>{titulo}: %{{text}}<br>%{{customdata}} parejas<extra></extra>"
            ),
            **opciones,
        )
    fig.update_xaxes(
        range=MEDIDAS[medida]["eje"], showticklabels=False, showgrid=False, zeroline=False, row=1, col=columna
    )
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")


# Gráficos de la historia. Cada función devuelve la figura y la tabla con sus cifras.


def quien_reserva(reservas: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    """
    Gráfico 1. % de reservas del hotel del Algarve, por trimestre y origen.
    """
    algarve = reservas.query("hotel == 'Resort Hotel'")
    porcentajes = 100 * pd.crosstab(algarve["trimestre"], algarve["origen"], normalize="index")[ORIGENES]

    fig = go.Figure()
    for origen in ORIGENES:
        fig.add_bar(
            x=porcentajes.index.map(ESTACIONES),
            y=porcentajes[origen],
            name=origen,
            marker={"color": COLOR[origen], "line": {"color": "white", "width": 2}},
            texttemplate="%{y:.0f}%",
            textposition="inside",
            insidetextanchor="middle",
            textangle=0,
            textfont={"color": TINTA if origen == "Otros" else "white"},
            hovertemplate=f"<b>{origen}</b><br>%{{x}}<br>%{{y:.1f}}% de las reservas<extra></extra>",
        )
    dar_estilo(
        fig,
        "El hotel de playa cambia de cliente con la estación",
        "Hotel del Algarve: % de las reservas, según el origen del cliente",
        alto=450,
    )
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_yaxes(ticksuffix="%", range=[0, 100], gridcolor=REJILLA)
    return fig, porcentajes.round(1)


def reservas_vs_ingreso(reservas: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    """
    Gráfico 2. % de reservas y % de ingreso del hotel del Algarve en primavera, por origen.
    """
    totales = (
        reservas
        .query("hotel == 'Resort Hotel' and trimestre == 'T2'")
        .groupby("origen")
        .agg(reservas=("ingreso", "size"), ingreso=("ingreso", "sum"))
        .loc[ORIGENES]
    )
    porcentajes = 100 * totales / totales.sum()
    filas = [f"<b>{origen}</b>" for origen in ORIGENES]
    colores = [COLOR[origen] for origen in ORIGENES]

    def puntos(columna, nombre, relleno, relleno_leyenda, posicion):
        """
        Puntos de una medida. La leyenda va en gris: el color indica el origen, y el relleno, la medida.
        """
        fig.add_scatter(
            x=porcentajes[columna],
            y=filas,
            name=nombre,
            showlegend=False,
            mode="markers+text",
            marker={"size": 16, "color": relleno, "line": {"width": 3, "color": colores}},
            texttemplate="%{x:.0f}%",
            textposition=posicion,
            cliponaxis=False,
            hovertemplate=f"%{{y}}<br>%{{x:.1f}}{nombre}<extra></extra>",
        )
        fig.add_scatter(
            x=[None],
            y=[None],
            name=nombre,
            mode="markers",
            marker={"size": 14, "color": relleno_leyenda, "line": {"width": 3, "color": TINTA_SUAVE}},
        )

    fig = go.Figure()
    unir_puntos(fig, porcentajes, filas, grosor=6)
    puntos("reservas", "% de las reservas", "white", "white", "bottom center")
    puntos("ingreso", "% del ingreso", colores, TINTA_SUAVE, "top center")
    dar_estilo(
        fig,
        "Con el 39% de las reservas, el norte de Europa aporta el 51% del ingreso",
        "Hotel del Algarve, primavera (abril a junio)",
        alto=400,
        margen_superior=130,
    )
    fig.update_layout(legend={"y": 1.08, "itemclick": False, "itemdoubleclick": False})
    fig.update_xaxes(ticksuffix="%", range=[0, 60], gridcolor=REJILLA, zeroline=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig, porcentajes.round(1)


def una_medida(
    reservas: pd.DataFrame, medida: str, titulo: str, subtitulo: str
) -> tuple[go.Figure, pd.DataFrame]:
    """
    Una sola medida en el hotel del Algarve. Los gráficos 3 y 4 comparten este diseño.
    """
    algarve = medias_parejas(reservas).loc["Resort Hotel"]
    fig = make_subplots(rows=1, cols=1)
    comparar_origenes(fig, algarve, medida)
    dar_estilo(fig, titulo, subtitulo, alto=400)
    return fig, algarve[["parejas", medida]].round(2)


def precio(reservas: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    """
    Gráfico 3. Precio por noche en el hotel del Algarve.
    """
    return una_medida(
        reservas,
        "precio",
        "El norte de Europa paga menos por noche todo el año",
        "Hotel del Algarve: precio medio por noche de las parejas sin niños",
    )


def noches(reservas: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    """
    Gráfico 4. Noches por estancia en el hotel del Algarve.
    """
    return una_medida(
        reservas,
        "noches",
        "El norte de Europa se queda más noches: en primavera, el doble",
        "Hotel del Algarve: noches por estancia, de media, de las parejas sin niños",
    )


def dos_hoteles(reservas: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    """
    Gráfico 5. Precio, noches y gasto por estancia, con un botón para cambiar de hotel.
    """
    medias = medias_parejas(reservas)
    subtitulo = (
        "Parejas sin niños, de media. Precio por noche × noches = gasto por estancia. "
        "Misma escala en los dos hoteles."
    )
    titulo_lisboa = "En Lisboa, el precio casi no cambia; las noches, sí"
    titulo_algarve = "En el Algarve, pagan menos por noche, pero se quedan más"

    def dibujar_hotel(hotel, visible):
        """
        Las tres medidas de un hotel. "meta" guarda a qué hotel pertenece cada serie.
        """
        for columna, medida in enumerate(MEDIDAS, start=1):
            comparar_origenes(fig, medias.loc[hotel], medida, columna, visible=visible, meta=hotel)

    def boton(hotel, etiqueta, titulo):
        """
        Muestra solo las series de un hotel y cambia el título.
        """
        visibles = [serie.meta == hotel for serie in fig.data]
        cambios = [{"visible": visibles}, {"title.text": texto_titulo(titulo, subtitulo)}]
        return {"label": etiqueta, "method": "update", "args": cambios}

    fig = make_subplots(
        rows=1,
        cols=len(MEDIDAS),
        shared_yaxes=True,
        horizontal_spacing=0.04,
        subplot_titles=[f"<b>{medida['titulo']}</b>" for medida in MEDIDAS.values()],
    )
    dibujar_hotel("City Hotel", visible=True)
    dibujar_hotel("Resort Hotel", visible=False)
    dar_estilo(fig, titulo_lisboa, subtitulo, alto=510, margen_superior=170)
    fig.update_layout(
        legend={"y": 1.13},
        updatemenus=[{
            "type": "buttons",
            "direction": "right",
            "buttons": [
                boton("City Hotel", "Hotel de ciudad (Lisboa)", titulo_lisboa),
                boton("Resort Hotel", "Hotel de playa (Algarve)", titulo_algarve),
            ],
            "active": 0,
            "showactive": True,
            "x": 1, "xanchor": "right", "y": 1.13, "yanchor": "bottom",
            "bgcolor": "white",
            "bordercolor": "#BBBBBB",
            "font": {"size": 13},
        }],
    )
    return fig, medias.round(2)


# Archivos de salida

CONFIG = {"displayModeBar": False, "responsive": True}


def guardar_grafico(nombre: str, fig: go.Figure, cifras: pd.DataFrame) -> None:
    """
    Guarda un gráfico suelto, con la nota de los datos, y el CSV con sus cifras.
    """
    cifras.to_csv(GRAFICOS / f"{nombre}.csv")
    suelto = go.Figure(fig)
    suelto.update_layout(height=fig.layout.height + 30, margin={"b": 80})
    suelto.add_annotation(
        text=NOTA_DATOS,
        font={"size": 11, "color": TINTA_SUAVE},
        showarrow=False,
        xref="paper", x=0, xanchor="left", xshift=-60,
        yref="paper", y=0, yanchor="bottom", yshift=-75,
    )
    suelto.write_html(GRAFICOS / f"{nombre}.html", include_plotlyjs="cdn", config=CONFIG)


def montar_pagina(figuras: list[go.Figure]) -> None:
    """
    Pone cada gráfico en su hueco de la plantilla: {{grafico_1}}, {{grafico_2}}...
    """
    pagina = (PRESENTACION / "historia_plantilla.html").read_text(encoding="utf-8")
    for numero, fig in enumerate(figuras, start=1):
        hueco = f"{{{{grafico_{numero}}}}}"
        assert pagina.count(hueco) == 1, f"La plantilla debe tener un hueco {hueco}"
        # plotly.js se incluye una sola vez, para que la página funcione sin conexión.
        grafico = fig.to_html(full_html=False, include_plotlyjs=numero == 1, config=CONFIG)
        pagina = pagina.replace(hueco, grafico)
    (PRESENTACION / "historia.html").write_text(pagina, encoding="utf-8")


def main() -> None:
    """
    Genera los cinco gráficos y la página de la historia.
    """
    GRAFICOS.mkdir(parents=True, exist_ok=True)
    reservas = cargar()
    figuras = []
    for numero, dibujar in enumerate([quien_reserva, reservas_vs_ingreso, precio, noches, dos_hoteles], start=1):
        fig, cifras = dibujar(reservas)
        guardar_grafico(f"{numero}_{dibujar.__name__}", fig, cifras)
        figuras.append(fig)
    montar_pagina(figuras)
    print("Página generada: presentation/historia.html")


if __name__ == "__main__":
    main()
