"""
Figura de la diapositiva de validación: ¿aguanta la diferencia de precio al igualar las reservas?

    uv run src/figura_validacion.py

Repite para el hotel del Algarve la comparación del apartado 4.5 del notebook: la diferencia de precio por
noche entre las parejas del norte de Europa y las portuguesas que comparten las mismas condiciones.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from graficos_historia import COLOR, PRESENTACION, TINTA, TINTA_SUAVE, cargar

# Cada paso añade una condición que deben compartir las parejas que se comparan.
CONDICIONES = {
    "Mismo mes": ["mes"],
    "Mismo día": ["llegada"],
    "+ mismo canal": ["llegada", "market_segment"],
    "+ misma habitación": ["llegada", "market_segment", "reserved_room_type"],
    "+ mismas noches": ["llegada", "market_segment", "reserved_room_type", "noches"],
    "+ mismas comidas": ["llegada", "market_segment", "reserved_room_type", "noches", "meal"],
}

# Resultados del apartado 4.5 del notebook, en el mismo orden.
RESULTADOS_NOTEBOOK = [-19.3, -17.5, -8.4, -10.8, -7.4, -4.4]


def diferencia_de_precio(parejas: pd.DataFrame, condiciones: list[str]) -> float:
    """
    % de diferencia del precio por noche del norte de Europa frente a Portugal, a igualdad de condiciones.

    Es una regresión del logaritmo del precio sobre el origen. Restar la media de cada grupo de reservas
    con las mismas condiciones equivale a añadir un efecto fijo por grupo.
    """
    comparables = parejas[parejas.groupby(condiciones)["adr"].transform("size") >= 2]
    grupos = [comparables[condicion] for condicion in condiciones]

    log_precio = np.log(comparables["adr"])
    origen = pd.get_dummies(comparables["grupo"], dtype=float).drop(columns="Portugal")
    log_precio_centrado = log_precio - log_precio.groupby(grupos).transform("mean")
    origen_centrado = origen - origen.groupby(grupos).transform("mean")

    coeficientes, *_ = np.linalg.lstsq(origen_centrado.to_numpy(), log_precio_centrado.to_numpy(), rcond=None)
    coeficiente_norte = coeficientes[origen.columns.get_loc("Norte")]
    return 100 * (np.exp(coeficiente_norte) - 1)


def dibujar(diferencias: pd.Series) -> plt.Figure:
    """
    Una barra por paso, con su cifra. Portugal es la línea del 0.
    """
    plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 17, "svg.fonttype": "path"})
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    barras = ax.barh(diferencias.index, diferencias, color=COLOR["Norte de Europa"], height=0.55)
    ax.bar_label(barras, fmt="{:.0f}%", padding=8, color=TINTA, weight="bold")
    ax.axvline(0, color=TINTA_SUAVE, lw=1.5)
    ax.text(0, -0.75, "Portugal = 0 ", ha="right", color=TINTA_SUAVE, size=14)
    ax.set_xlim(-23, 0.3)
    ax.set_xticks([])
    ax.invert_yaxis()
    ax.yaxis.tick_right()
    ax.tick_params(length=0, labelcolor=TINTA, pad=10)
    ax.spines[:].set_visible(False)
    return fig


def main() -> None:
    """
    Calcula la diferencia en cada paso, la compara con el notebook y guarda la figura.
    """
    parejas = (
        cargar()
        .query("hotel == 'Resort Hotel' and pareja and not duplicada and adr > 0")
        .query("market_segment not in ['Complementary', 'Aviation']")
        .assign(mes=pd.col("llegada").dt.to_period("M"))
    )
    diferencias = pd.Series({
        paso: diferencia_de_precio(parejas, condiciones) for paso, condiciones in CONDICIONES.items()
    })
    assert diferencias.round(1).to_list() == RESULTADOS_NOTEBOOK, "No coincide con el apartado 4.5 del notebook"

    dibujar(diferencias).savefig(PRESENTACION / "img" / "validacion.svg", bbox_inches="tight", transparent=True)
    print("Figura generada: presentation/img/validacion.svg")


if __name__ == "__main__":
    main()
