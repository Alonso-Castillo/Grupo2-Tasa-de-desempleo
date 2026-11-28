from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd


# ============================================================
# RUTAS
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTADOS = ROOT / "resultados"
DASHBOARD = ROOT / "dashboard"

DASHBOARD.mkdir(exist_ok=True)


# ============================================================
# CARGA DE RESULTADOS
# ============================================================

metricas = pd.read_csv(
    RESULTADOS / "metricas_modelos.csv"
)

predicciones = pd.read_csv(
    RESULTADOS / "predicciones_oos_modelos.csv"
)

pronostico = pd.read_csv(
    RESULTADOS / "pronostico_desempleo_12m.csv"
)

multihorizonte = pd.read_csv(
    RESULTADOS / "metricas_multihorizonte.csv"
)


# ============================================================
# PREPARACIÓN DE DATOS
# ============================================================

predicciones["mes"] = pd.to_datetime(
    predicciones["mes"],
    format="%Y-%m",
    errors="raise"
)

pronostico["mes"] = pd.to_datetime(
    pronostico["mes"],
    format="%Y-%m",
    errors="raise"
)

predicciones = predicciones.sort_values("mes")
pronostico = pronostico.sort_values("mes")

metricas = metricas.sort_values(
    "RMSE_pp"
).reset_index(drop=True)


# Nombres de los modelos

nombres_modelos = {
    "ARIMA(0,1,2)": "ARIMA(0,1,2)",
    "ARIMA(1,1,1)": "ARIMA(1,1,1)",
    "Benchmark ingenuo": "Benchmark ingenuo",
    "Ridge alpha 1, IMACEC lag 2": "Ridge α=1"
}

metricas["modelo_mostrar"] = (
    metricas["modelo"].replace(nombres_modelos)
)


# Resultados a doce meses

metricas_12m = multihorizonte.loc[
    multihorizonte["horizonte_meses"] == 12
].sort_values("RMSE")

mejor_12m = metricas_12m.iloc[0]

ultimo = pronostico.iloc[-1]

inicio_evaluacion = (
    predicciones["mes"].min().strftime("%Y-%m")
)

fin_evaluacion = (
    predicciones["mes"].max().strftime("%Y-%m")
)


# ============================================================
# CREACIÓN DEL DASHBOARD
# ============================================================

fig = plt.figure(figsize=(16, 11))

fig.suptitle(
    "Monitor de Coyuntura y Proyección "
    "de la Tasa de Desempleo en Chile",
    fontsize=18,
    fontweight="bold"
)


# ============================================================
# 1. EVALUACIÓN FUERA DE MUESTRA A UN MES
# ============================================================

ax1 = fig.add_subplot(2, 2, 1)

configuracion = [
    ("observado", "Desempleo observado",
     "black", "-", 2.2),

    ("ARIMA_012", "ARIMA(0,1,2)",
     "tab:blue", "-", 1.7),

    ("ARIMA_111", "ARIMA(1,1,1)",
     "tab:orange", "-.", 1.5),

    ("benchmark_ingenuo", "Benchmark ingenuo",
     "tab:green", "--", 1.5),

    ("Ridge_mejorado", "Ridge α=1",
     "tab:red", ":", 1.5)
]

for columna, etiqueta, color, estilo, ancho in configuracion:

    ax1.plot(
        predicciones["mes"],
        predicciones[columna],
        label=etiqueta,
        color=color,
        linestyle=estilo,
        linewidth=ancho
    )

ax1.set_title(
    "Evaluación fuera de muestra a un mes",
    fontsize=12,
    fontweight="bold"
)

ax1.set_ylabel("Tasa de desempleo (%)")
ax1.set_xlabel("Mes")

ax1.xaxis.set_major_locator(
    mdates.MonthLocator(interval=6)
)

ax1.xaxis.set_major_formatter(
    mdates.DateFormatter("%Y-%m")
)

ax1.grid(alpha=0.3)

ax1.legend(
    fontsize=8,
    loc="upper left"
)


# ============================================================
# 2. COMPARACIÓN DE RMSE A UN MES
# ============================================================

ax2 = fig.add_subplot(2, 2, 2)

colores = {
    "ARIMA(0,1,2)": "tab:blue",
    "ARIMA(1,1,1)": "tab:orange",
    "Benchmark ingenuo": "tab:green",
    "Ridge α=1": "tab:red"
}

bars = ax2.bar(
    metricas["modelo_mostrar"],
    metricas["RMSE_pp"],
    color=[
        colores.get(modelo, "gray")
        for modelo in metricas["modelo_mostrar"]
    ]
)

ax2.set_title(
    "Error de pronóstico a un mes",
    fontsize=12,
    fontweight="bold"
)

ax2.set_ylabel("RMSE (puntos porcentuales)")
ax2.set_xlabel("Modelo")

ax2.tick_params(
    axis="x",
    rotation=15
)

ax2.grid(
    axis="y",
    alpha=0.3
)

ax2.set_ylim(
    0,
    metricas["RMSE_pp"].max() * 1.18
)

for bar, valor in zip(
    bars,
    metricas["RMSE_pp"]
):

    ax2.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{valor:.3f}",
        ha="center",
        va="bottom",
        fontsize=10
    )


# ============================================================
# 3. PROYECCIÓN A DOCE MESES
# ============================================================

ax3 = fig.add_subplot(2, 1, 2)

fechas = pronostico["mes"]


# Proyección principal: benchmark ingenuo

ax3.plot(
    fechas,
    pronostico["benchmark_ingenuo"],
    color="tab:green",
    linestyle="--",
    linewidth=2.2,
    label="Benchmark ingenuo (proyección principal)"
)


# Intervalo predictivo del benchmark

ax3.fill_between(
    fechas,
    pronostico["limite_inferior_benchmark_95"].to_numpy(),
    pronostico["limite_superior_benchmark_95"].to_numpy(),
    color="tab:green",
    alpha=0.15,
    label="Intervalo predictivo benchmark 95%"
)


# Proyección econométrica alternativa

ax3.plot(
    fechas,
    pronostico["pronostico_ARIMA_012"],
    color="tab:blue",
    linewidth=2.2,
    label="ARIMA(0,1,2) (alternativa)"
)


# Intervalo predictivo ARIMA

ax3.fill_between(
    fechas,
    pronostico["limite_inferior_ARIMA_012_95"].to_numpy(),
    pronostico["limite_superior_ARIMA_012_95"].to_numpy(),
    color="tab:blue",
    alpha=0.15,
    label="Intervalo predictivo ARIMA 95%"
)

ax3.set_title(
    "Proyección de la tasa de desempleo a 12 meses",
    fontsize=12,
    fontweight="bold"
)

ax3.set_ylabel("Tasa de desempleo (%)")
ax3.set_xlabel("Mes")

ax3.xaxis.set_major_locator(
    mdates.MonthLocator(interval=2)
)

ax3.xaxis.set_major_formatter(
    mdates.DateFormatter("%Y-%m")
)

ax3.grid(alpha=0.3)

ax3.legend(
    fontsize=9,
    loc="upper left"
)


# ============================================================
# 4. NOTAS METODOLÓGICAS Y FUENTE
# ============================================================

fig.text(
    0.5,
    0.047,
    (
        f"Mejor modelo según RMSE a 12 meses: "
        f"{mejor_12m['modelo']} "
        f"(RMSE = {mejor_12m['RMSE']:.4f} pp.). "
        f"Proyección final: "
        f"benchmark {ultimo['benchmark_ingenuo']:.2f}% "
        f"| ARIMA(0,1,2) "
        f"{ultimo['pronostico_ARIMA_012']:.2f}%."
    ),
    ha="center",
    fontsize=10,
    fontweight="bold"
)

fig.text(
    0.5,
    0.027,
    (
        "Fuente: INE, vía Base de Datos Estadísticos "
        "del Banco Central de Chile. "
        "Elaboración propia | Grupo 2."
    ),
    ha="center",
    fontsize=9
)

fig.text(
    0.5,
    0.012,
    (
        f"Evaluación retrospectiva: "
        f"{inicio_evaluacion} a {fin_evaluacion}. "
        "No corresponde a una evaluación "
        "estrictamente en tiempo real."
    ),
    ha="center",
    fontsize=8
)


# ============================================================
# 5. GUARDAR DASHBOARD
# ============================================================

fig.tight_layout(
    rect=[0, 0.07, 1, 0.95]
)

salida = DASHBOARD / "dashboard_final_desempleo.png"

fig.savefig(
    salida,
    dpi=180,
    bbox_inches="tight"
)

plt.close(fig)


# ============================================================
# RESUMEN
# ============================================================

print("\nDASHBOARD FINAL GENERADO CORRECTAMENTE")

print("Archivo:", salida)

print(
    "Período de evaluación:",
    inicio_evaluacion,
    "a",
    fin_evaluacion
)

print(
    "Pronósticos evaluados a un mes:",
    len(predicciones)
)

print(
    "Mejor modelo a un mes:",
    metricas.iloc[0]["modelo"]
)

print(
    "Mejor modelo a doce meses:",
    mejor_12m["modelo"]
)

print(
    "Proyección benchmark:",
    f"{ultimo['benchmark_ingenuo']:.4f}%"
)

print(
    "Proyección ARIMA(0,1,2):",
    f"{ultimo['pronostico_ARIMA_012']:.4f}%"
)

print("\nNo se modificó la base SQLite.")
print("No se reestimaron los modelos.")