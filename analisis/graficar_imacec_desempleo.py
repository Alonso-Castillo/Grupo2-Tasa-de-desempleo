"""
Visualización de la actividad económica y el desempleo en Chile.

Genera:
- Variación interanual del IMACEC.
- Evolución histórica de la tasa de desempleo.
- Variación interanual del desempleo en puntos porcentuales.

La base SQLite se consulta exclusivamente en modo lectura.
"""

from pathlib import Path
from contextlib import closing
import sqlite3

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

import numpy as np
import pandas as pd


# ==================================================
# 1. CONFIGURACIÓN
# ==================================================

ROOT = Path(__file__).resolve().parent.parent

DB = ROOT / "base_datos" / "desempleo_chile.db"
SQL = ROOT / "sql" / "03_variacion_imacec.sql"
FIG = ROOT / "graficos"

FECHA_CORTE = pd.Timestamp("2026-08-31")

FIG.mkdir(exist_ok=True)

AZUL = "#17324D"
VERDE = "#148F8B"
TERRACOTA = "#C65D32"
GRIS = "#94A3B8"
TEXTO = "#334155"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.labelsize": 11,
    "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO,
    "ytick.color": TEXTO,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.edgecolor": "#CBD5E1",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white"
})


# ==================================================
# 2. CARGA DE DATOS
# ==================================================

def cargar_datos():

    if not DB.is_file():
        raise FileNotFoundError(DB)

    consulta_imacec = SQL.read_text(
        encoding="utf-8"
    )

    consulta_desempleo = """
        SELECT fecha, valor AS tasa_desempleo
        FROM observaciones
        WHERE id_serie = ?
        ORDER BY fecha
    """

    with closing(sqlite3.connect(
        DB.resolve().as_uri() + "?mode=ro",
        uri=True
    )) as conexion:

        imacec = pd.read_sql_query(
            consulta_imacec,
            conexion
        )

        desempleo = pd.read_sql_query(
            consulta_desempleo,
            conexion,
            params=["F049.DES.TAS.INE9.10.M"]
        )

    for datos in [imacec, desempleo]:

        datos["fecha"] = pd.to_datetime(
            datos["fecha"],
            errors="raise"
        )

        datos.sort_values(
            "fecha",
            inplace=True
        )

    imacec = imacec.loc[
        imacec["fecha"] <= FECHA_CORTE
    ].copy()

    desempleo = desempleo.loc[
        desempleo["fecha"] <= FECHA_CORTE
    ].copy()

    if imacec.empty or desempleo.empty:
        raise ValueError("No hay datos disponibles.")

    desempleo["mes"] = desempleo["fecha"].dt.to_period("M")

    if desempleo["mes"].duplicated().any():
        raise ValueError("Existen meses duplicados.")

    desempleo = desempleo.set_index("mes")

    meses = pd.period_range(
        desempleo.index.min(),
        desempleo.index.max(),
        freq="M"
    )

    desempleo = desempleo.reindex(meses)

    if not np.isfinite(
        desempleo["tasa_desempleo"]
    ).all():
        raise ValueError(
            "La serie de desempleo contiene datos faltantes "
            "o inválidos."
        )

    desempleo["fecha"] = (
        desempleo.index.to_timestamp()
    )

    # Diferencia respecto al mismo mes del año anterior.
    # Se expresa en puntos porcentuales.

    desempleo["variacion_interanual_pp"] = (
        desempleo["tasa_desempleo"].diff(12)
    )

    return imacec, desempleo


# ==================================================
# 3. FUNCIONES DE DISEÑO
# ==================================================

def formato_numero(valor, posicion=None):

    return f"{valor:.1f}".replace(".", ",")


def configurar_grafico(
    titulo,
    subtitulo,
    unidad,
    fuente
):

    fig, ax = plt.subplots(
        figsize=(12, 5.5)
    )

    fig.subplots_adjust(
        left=0.09,
        right=0.94,
        top=0.80,
        bottom=0.20
    )

    fig.text(
        0.09, 0.94,
        titulo,
        fontsize=19,
        fontweight="bold",
        color=AZUL
    )

    fig.text(
        0.09, 0.88,
        subtitulo,
        fontsize=10.5,
        color=TEXTO
    )

    ax.set_ylabel(unidad)

    ax.xaxis.set_major_locator(
        mdates.YearLocator(2)
    )

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%Y")
    )

    ax.yaxis.set_major_formatter(
        FuncFormatter(formato_numero)
    )

    ax.grid(
        axis="y",
        color="#E2E8F0",
        linewidth=0.8
    )

    ax.set_axisbelow(True)

    ax.tick_params(length=0, pad=8)

    ax.margins(x=0.05, y=0.15)

    fig.text(
        0.09, 0.06,
        fuente,
        fontsize=9,
        color=TEXTO
    )

    fig.text(
        0.09, 0.025,
        "Elaboración propia | Grupo 2",
        fontsize=8.5,
        color="#64748B"
    )

    return fig, ax


def destacar_ultimo(
    ax,
    fechas,
    valores,
    color,
    unidad
):

    fecha = fechas.iloc[-1]
    valor = valores.iloc[-1]

    etiqueta = (
        f"{valor:.2f}".replace(".", ",")
        + unidad
    )

    ax.scatter(
        fecha,
        valor,
        color=color,
        s=40,
        zorder=5
    )

    ax.annotate(
        etiqueta,
        xy=(fecha, valor),
        xytext=(-8, 14),
        textcoords="offset points",
        ha="right",
        fontsize=11,
        fontweight="bold",
        color=color
    )


def guardar_grafico(fig, nombre):

    fig.savefig(
        FIG / nombre,
        dpi=300,
        bbox_inches="tight",
        pad_inches=0.20
    )

    plt.close(fig)

    print(f"[OK] {nombre}")


# ==================================================
# 4. VARIACIÓN INTERANUAL DEL IMACEC
# ==================================================

def graficar_imacec(datos):

    datos = datos.dropna(
        subset=["variacion_interanual"]
    )

    fig, ax = configurar_grafico(
        "Evolución de la actividad económica",
        "Chile | Crecimiento interanual del IMACEC",
        "Variación interanual (%)",
        "Fuente: Base de Datos Estadísticos "
        "del Banco Central de Chile."
    )

    ax.plot(
        datos["fecha"],
        datos["variacion_interanual"],
        color=VERDE,
        linewidth=1.9
    )

    ax.axhline(
        0,
        color=GRIS,
        linestyle="--",
        linewidth=1
    )

    destacar_ultimo(
        ax,
        datos["fecha"],
        datos["variacion_interanual"],
        VERDE,
        "%"
    )

    guardar_grafico(
        fig,
        "01_variacion_imacec.png"
    )


# ==================================================
# 5. EVOLUCIÓN HISTÓRICA DEL DESEMPLEO
# ==================================================

def graficar_desempleo(datos):

    fig, ax = configurar_grafico(
        "Evolución de la tasa de desempleo",
        "Chile | Tasa de desocupación nacional",
        "Tasa de desempleo (%)",
        "Fuente: INE, vía Base de Datos Estadísticos "
        "del Banco Central de Chile."
    )

    ax.plot(
        datos["fecha"],
        datos["tasa_desempleo"],
        color=AZUL,
        linewidth=1.9
    )

    destacar_ultimo(
        ax,
        datos["fecha"],
        datos["tasa_desempleo"],
        AZUL,
        "%"
    )

    guardar_grafico(
        fig,
        "02_tasa_desempleo.png"
    )


# ==================================================
# 6. VARIACIÓN INTERANUAL DEL DESEMPLEO
# ==================================================

def graficar_variacion_desempleo(datos):

    datos = datos.dropna(
        subset=["variacion_interanual_pp"]
    )

    fig, ax = configurar_grafico(
        "Variación interanual del desempleo",
        "Chile | Diferencia respecto al mismo mes del año anterior",
        "Variación interanual (pp.)",
        "Fuente: INE, vía Banco Central de Chile. "
        "Cálculos propios."
    )

    valores = datos["variacion_interanual_pp"]

    colores = np.where(
        valores >= 0,
        TERRACOTA,
        VERDE
    )

    ax.bar(
        datos["fecha"],
        valores,
        width=23,
        color=colores,
        alpha=0.85,
        linewidth=0
    )

    ax.axhline(
        0,
        color=TEXTO,
        linewidth=0.9
    )

    destacar_ultimo(
        ax,
        datos["fecha"],
        valores,
        TERRACOTA if valores.iloc[-1] >= 0 else VERDE,
        " pp."
    )

    guardar_grafico(
        fig,
        "20_variacion_interanual_desempleo.png"
    )


# ==================================================
# 7. PROGRAMA PRINCIPAL
# ==================================================

def main():

    imacec, desempleo = cargar_datos()

    graficar_imacec(imacec)
    graficar_desempleo(desempleo)
    graficar_variacion_desempleo(desempleo)

    print("\nGRÁFICOS GENERADOS CORRECTAMENTE")

    print(
        "Observaciones IMACEC:",
        len(imacec)
    )

    print(
        "Observaciones desempleo:",
        len(desempleo)
    )

    print(
        "Observaciones variación interanual:",
        desempleo["variacion_interanual_pp"].count()
    )

    print(
        "Último dato de desempleo:",
        f"{desempleo['tasa_desempleo'].iloc[-1]:.4f}%"
    )

    print(
        "Última variación interanual:",
        f"{desempleo['variacion_interanual_pp'].iloc[-1]:.4f} pp."
    )

    print("La base SQLite no fue modificada.")


if __name__ == "__main__":
    main()