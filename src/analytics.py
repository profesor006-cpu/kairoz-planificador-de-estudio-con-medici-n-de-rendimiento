"""Análisis estadístico (Pandas) y visualización (Matplotlib) para Kronova.

Autor: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 4)
y paleta oficial en Kronova_Identidad_Visual_v1.pdf (págs. 5 y 10).
"""

from __future__ import annotations

import os
from typing import Any

import matplotlib.figure
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUTPUTS_DIR = "outputs"

# Paleta oficial de Kronova (Kronova_Identidad_Visual_v1.pdf)
INDIGO = "#25285F"
AZUL_PIZARRA = "#3F5B9B"
VIOLETA_NIEBLA = "#8E8CD8"
AZUL_GLACIAR = "#6FA8E8"
BLANCO_ESCARCHA = "#F6F7FC"
BORDE_SUAVE = "#DCDDF2"
TEXTO = "#1E2150"

KRONOVA = [INDIGO, AZUL_PIZARRA, VIOLETA_NIEBLA, AZUL_GLACIAR]

ETIQUETAS_METODO = {
    "coaching": "Coaching",
    "mixed": "Mixto",
    "online videos": "Videos en línea",
    "group study": "Estudio grupal",
    "self-study": "Autoestudio",
}

ETIQUETAS_DIFICULTAD = {
    "easy": "Fácil",
    "moderate": "Moderada",
    "hard": "Alta",
}


def _paleta_grafica(oscuro: bool = False) -> dict[str, str]:
    """Devuelve colores de alto contraste para Matplotlib según tema claro u oscuro."""
    if oscuro:
        return {
            "fondo": TEXTO,
            "borde": AZUL_PIZARRA,
            "texto": BLANCO_ESCARCHA,
            "primario": AZUL_GLACIAR,
            "secundario": VIOLETA_NIEBLA,
            "terciario": AZUL_PIZARRA,
            "acento": BLANCO_ESCARCHA,
        }
    return {
        "fondo": BLANCO_ESCARCHA,
        "borde": BORDE_SUAVE,
        "texto": TEXTO,
        "primario": INDIGO,
        "secundario": AZUL_PIZARRA,
        "terciario": VIOLETA_NIEBLA,
        "acento": AZUL_GLACIAR,
    }


def aplicar_estilo_kronova(oscuro: bool = False) -> None:
    """Aplica la paleta y tipografía oficial de Kronova a Matplotlib (modo claro u oscuro)."""
    p = _paleta_grafica(oscuro)
    ciclo = [p["primario"], p["secundario"], p["terciario"], p["acento"]]
    plt.rcParams["axes.prop_cycle"] = plt.cycler(color=ciclo)
    plt.rcParams["figure.facecolor"] = p["fondo"]
    plt.rcParams["axes.facecolor"] = p["fondo"]
    plt.rcParams["axes.edgecolor"] = p["borde"]
    plt.rcParams["axes.labelcolor"] = p["texto"]
    plt.rcParams["text.color"] = p["texto"]
    plt.rcParams["xtick.color"] = p["texto"]
    plt.rcParams["ytick.color"] = p["texto"]
    plt.rcParams["grid.color"] = p["borde"]
    plt.rcParams["grid.linestyle"] = "--"
    plt.rcParams["grid.linewidth"] = 0.8
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["axes.titlesize"] = 12
    plt.rcParams["axes.titleweight"] = "bold"
    plt.rcParams["axes.labelsize"] = 10


aplicar_estilo_kronova()


def _asegurar_directorio_outputs() -> None:
    os.makedirs(OUTPUTS_DIR, exist_ok=True)


def _limpiar_ejes(ax: plt.Axes, grid_axis: str = "y", oscuro: bool = False) -> None:
    """Elimina bordes innecesarios y deja una grilla discreta."""
    borde = _paleta_grafica(oscuro)["borde"]
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(borde)
    ax.spines["bottom"].set_color(borde)
    ax.tick_params(length=0)
    if grid_axis in ("x", "y", "both"):
        ax.grid(axis=grid_axis, alpha=0.55 if oscuro else 0.85)
        ax.set_axisbelow(True)


def _asegurar_performance_band(df: pd.DataFrame) -> pd.DataFrame:
    """Garantiza la existencia de performance_band incluso si se usa el CSV crudo."""
    if "performance_band" in df.columns:
        return df
    copia = df.copy()
    copia["performance_band"] = pd.cut(
        copia["exam_score"],
        bins=[-0.01, 59.999, 79.999, 100.01],
        labels=["Bajo", "Medio", "Alto"],
    ).astype(str)
    return copia


def _guardar_figura(fig: matplotlib.figure.Figure, nombre_archivo: str) -> None:
    _asegurar_directorio_outputs()
    ruta = os.path.join(OUTPUTS_DIR, nombre_archivo)
    fig.savefig(ruta, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())


def resumen_general(df: pd.DataFrame) -> dict[str, Any]:
    """Calcula KPIs generales del dataset limpio para mostrar en Streamlit y reportes."""
    if df.empty:
        return {
            "total_registros": 0,
            "nota_promedio": 0.0,
            "mejor_metodo": "Sin datos",
            "curso_mas_dificil": "Sin datos",
            "corr_horas_nota": 0.0,
            "corr_asistencia_nota": 0.0,
        }

    prom_por_metodo = df.groupby("study_method")["exam_score"].mean()
    prom_por_curso = df.groupby("course")["exam_score"].mean()

    return {
        "total_registros": int(len(df)),
        "nota_promedio": round(float(df["exam_score"].mean()), 2),
        "mejor_metodo": str(prom_por_metodo.idxmax()),
        "curso_mas_dificil": str(prom_por_curso.idxmin()),
        "corr_horas_nota": round(float(df["study_hours"].corr(df["exam_score"])), 3),
        "corr_asistencia_nota": round(
            float(df["class_attendance"].corr(df["exam_score"])), 3
        ),
    }


def resumen_estudiante(
    sesiones_df: pd.DataFrame, evaluaciones: list[dict[str, Any]]
) -> dict[str, Any]:
    """Calcula métricas personalizadas del estudiante a partir de SQLite."""
    total_evals = len(evaluaciones)
    horas_estimadas = sum(float(e.get("horas_estimadas", 0.0)) for e in evaluaciones)
    horas_completadas = sum(
        float(e.get("horas_completadas", 0.0)) for e in evaluaciones
    )
    avance_pct = (
        round((horas_completadas / horas_estimadas) * 100, 1)
        if horas_estimadas > 0
        else 0.0
    )

    if sesiones_df.empty:
        return {
            "franja_mas_eficiente": "Sin registros",
            "eficiencia_promedio": 0.0,
            "horas_registradas": 0.0,
            "tasa_cumplimiento": 0.0,
            "evaluaciones_activas": total_evals,
            "avance_porcentaje": avance_pct,
        }

    por_franja = sesiones_df.groupby("franja_horaria")["eficiencia"].mean()
    tasa_cumplimiento = round(float(sesiones_df["cumplida"].mean()) * 100, 1)

    return {
        "franja_mas_eficiente": str(por_franja.idxmax()),
        "eficiencia_promedio": round(float(sesiones_df["eficiencia"].mean()), 2),
        "horas_registradas": round(float(sesiones_df["duracion_horas"].sum()), 1),
        "tasa_cumplimiento": tasa_cumplimiento,
        "evaluaciones_activas": total_evals,
        "avance_porcentaje": avance_pct,
    }


def graficar_rendimiento_por_curso(
    df: pd.DataFrame, guardar: bool = True, oscuro: bool = False
) -> matplotlib.figure.Figure:
    """Genera gráfico de promedio de notas por curso (outputs/01_rendimiento_cursos.png)."""
    aplicar_estilo_kronova(oscuro)
    p = _paleta_grafica(oscuro)
    promedios = df.groupby("course")["exam_score"].mean().sort_values(ascending=True)
    media_global = float(df["exam_score"].mean())

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    colores = [
        p["primario"] if i == len(promedios) - 1 else p["secundario"]
        for i in range(len(promedios))
    ]

    etiquetas = [str(c).upper() for c in promedios.index]
    barras = ax.barh(etiquetas, promedios.values, color=colores, height=0.62)

    ax.axvline(
        media_global,
        color=p["acento"] if oscuro else VIOLETA_NIEBLA,
        linestyle="--",
        linewidth=1.5,
        label=f"Promedio general ({media_global:.1f})",
    )

    for barra, valor in zip(barras, promedios.values):
        ax.text(
            valor + 0.6,
            barra.get_y() + barra.get_height() / 2,
            f"{valor:.1f}",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color=p["texto"],
        )

    ax.set_xlim(0, min(100, float(promedios.max()) + 10))
    ax.set_xlabel("Nota promedio (0–100)")
    ax.set_title("Rendimiento promedio por carrera o curso", loc="left", pad=14)
    ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1.0, 1.11))
    _limpiar_ejes(ax, grid_axis="x", oscuro=oscuro)
    fig.tight_layout()

    if guardar:
        _guardar_figura(fig, "01_rendimiento_cursos.png")
    return fig


def graficar_horas_y_asistencia(
    df: pd.DataFrame,
    guardar: bool = True,
    horas_usuario: float | None = None,
    oscuro: bool = False,
) -> matplotlib.figure.Figure:
    """Genera gráfico de relación entre horas de estudio, asistencia y nota (outputs/02_horas_asistencia.png)."""
    aplicar_estilo_kronova(oscuro)
    p = _paleta_grafica(oscuro)
    muestra = df.sample(n=min(1500, len(df)), random_state=42)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.6), sharey=True)

    # Panel 1: Horas de estudio vs Nota
    corr_h = float(df["study_hours"].corr(df["exam_score"]))
    ax1.scatter(
        muestra["study_hours"],
        muestra["exam_score"],
        color=VIOLETA_NIEBLA,
        alpha=0.25 if oscuro else 0.22,
        s=14,
        edgecolors="none",
    )
    bins_h = pd.cut(df["study_hours"], bins=8)
    tend_h = df.groupby(bins_h, observed=False).agg(
        x=("study_hours", "mean"), y=("exam_score", "mean")
    )
    ax1.plot(
        tend_h["x"],
        tend_h["y"],
        color=p["primario"],
        linewidth=2.6,
        marker="o",
        markersize=5.5,
        label=f"Tendencia promedio (r = {corr_h:.2f})",
    )
    if horas_usuario is not None:
        x_max = float(df["study_hours"].max())
        x_pos = min(max(float(horas_usuario), 0.0), x_max)
        color_linea = BLANCO_ESCARCHA if oscuro else AZUL_GLACIAR
        ax1.axvline(
            x_pos,
            color=color_linea,
            linestyle="--",
            linewidth=2.2,
            zorder=4,
            label=f"Tú estás aquí ({horas_usuario:g} h/día)",
        )
        alineacion = "right" if x_pos > x_max * 0.65 else "left"
        desplazamiento = -0.15 if alineacion == "right" else 0.15
        ax1.text(
            x_pos + desplazamiento,
            96,
            f"Tú estás aquí ({horas_usuario:g} h)",
            color=p["texto"],
            fontsize=8.5,
            fontweight="bold",
            ha=alineacion,
            va="top",
            bbox=dict(boxstyle="round,pad=0.3", facecolor=p["fondo"], edgecolor=color_linea, lw=1.2),
            zorder=5,
        )
    ax1.set_title("Horas de estudio frente a la nota", loc="left", pad=10)
    ax1.set_xlabel("Horas de estudio diarias")
    ax1.set_ylabel("Nota del examen (0–100)")
    ax1.legend(frameon=False, loc="lower right")
    _limpiar_ejes(ax1, grid_axis="y", oscuro=oscuro)

    # Panel 2: Asistencia vs Nota
    corr_a = float(df["class_attendance"].corr(df["exam_score"]))
    ax2.scatter(
        muestra["class_attendance"],
        muestra["exam_score"],
        color=AZUL_GLACIAR,
        alpha=0.25 if oscuro else 0.22,
        s=14,
        edgecolors="none",
    )
    bins_a = pd.cut(df["class_attendance"], bins=8)
    tend_a = df.groupby(bins_a, observed=False).agg(
        x=("class_attendance", "mean"), y=("exam_score", "mean")
    )
    ax2.plot(
        tend_a["x"],
        tend_a["y"],
        color=p["secundario"],
        linewidth=2.6,
        marker="o",
        markersize=5.5,
        label=f"Tendencia promedio (r = {corr_a:.2f})",
    )
    ax2.set_title("Asistencia a clase frente a la nota", loc="left", pad=10)
    ax2.set_xlabel("Asistencia a clase (%)")
    ax2.legend(frameon=False, loc="upper left")
    _limpiar_ejes(ax2, grid_axis="y", oscuro=oscuro)

    fig.tight_layout()
    if guardar:
        _guardar_figura(fig, "02_horas_asistencia.png")
    return fig


def graficar_metodos_y_dificultad(
    df: pd.DataFrame, guardar: bool = True, oscuro: bool = False
) -> matplotlib.figure.Figure:
    """Genera gráfico de notas según study_method y exam_difficulty (outputs/03_metodos_dificultad.png)."""
    aplicar_estilo_kronova(oscuro)
    p = _paleta_grafica(oscuro)
    tabla = df.pivot_table(
        index="study_method",
        columns="exam_difficulty",
        values="exam_score",
        aggfunc="mean",
    )

    orden_metodos = (
        df.groupby("study_method")["exam_score"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )
    orden_dif = [d for d in ("easy", "moderate", "hard") if d in tabla.columns]
    tabla = tabla.reindex(index=orden_metodos, columns=orden_dif)

    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    x = np.arange(len(tabla.index))
    ancho = 0.25
    colores_dif = (
        {"easy": AZUL_GLACIAR, "moderate": VIOLETA_NIEBLA, "hard": AZUL_PIZARRA}
        if oscuro
        else {"easy": AZUL_GLACIAR, "moderate": AZUL_PIZARRA, "hard": INDIGO}
    )

    for idx, dif in enumerate(orden_dif):
        desplazamiento = (idx - (len(orden_dif) - 1) / 2) * ancho
        valores = tabla[dif].values
        barras = ax.bar(
            x + desplazamiento,
            valores,
            width=ancho,
            color=colores_dif.get(dif, VIOLETA_NIEBLA),
            label=f"Dificultad {ETIQUETAS_DIFICULTAD.get(dif, dif)}",
        )
        for barra, val in zip(barras, valores):
            if pd.notna(val):
                ax.text(
                    barra.get_x() + barra.get_width() / 2,
                    val + 0.8,
                    f"{val:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    color=p["texto"],
                )

    etiquetas_x = [ETIQUETAS_METODO.get(m, m) for m in tabla.index]
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas_x)
    ax.set_ylim(0, min(100, float(tabla.max().max()) + 12))
    ax.set_ylabel("Nota promedio (0–100)")
    ax.set_title(
        "Rendimiento según método de estudio y dificultad del examen",
        loc="left",
        pad=12,
    )
    ax.legend(frameon=False, ncol=3, loc="upper right")
    _limpiar_ejes(ax, grid_axis="y", oscuro=oscuro)
    fig.tight_layout()

    if guardar:
        _guardar_figura(fig, "03_metodos_dificultad.png")
    return fig


def graficar_rangos_rendimiento(
    df: pd.DataFrame, guardar: bool = True, oscuro: bool = False
) -> matplotlib.figure.Figure:
    """Genera gráfico de distribución por performance_band (outputs/04_rangos_rendimiento.png)."""
    aplicar_estilo_kronova(oscuro)
    p = _paleta_grafica(oscuro)
    df_band = _asegurar_performance_band(df)
    orden = ["Bajo", "Medio", "Alto"]
    conteos = df_band["performance_band"].value_counts().reindex(orden, fill_value=0)
    total = max(1, int(conteos.sum()))

    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    colores = (
        [AZUL_PIZARRA, VIOLETA_NIEBLA, AZUL_GLACIAR]
        if oscuro
        else [VIOLETA_NIEBLA, AZUL_PIZARRA, INDIGO]
    )
    barras = ax.bar(orden, conteos.values, color=colores, width=0.52)

    for barra, cant in zip(barras, conteos.values):
        pct = (cant / total) * 100
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            cant + (total * 0.015),
            f"{cant:,}\n({pct:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color=p["texto"],
        )

    ax.set_ylim(0, float(conteos.max()) * 1.22 if conteos.max() > 0 else 10)
    ax.set_xlabel("Rango de rendimiento (< 60 Bajo, 60–79.9 Medio, >= 80 Alto)")
    ax.set_ylabel("Cantidad de estudiantes")
    ax.set_title("Distribución de estudiantes por rango de nota", loc="left", pad=12)
    _limpiar_ejes(ax, grid_axis="y", oscuro=oscuro)
    fig.tight_layout()

    if guardar:
        _guardar_figura(fig, "04_rangos_rendimiento.png")
    return fig


def graficar_eficiencia_horaria(
    sesiones_df: pd.DataFrame, guardar: bool = True, oscuro: bool = False
) -> matplotlib.figure.Figure:
    """Genera gráfico de eficiencia promedio por franja horaria desde SQLite (outputs/05_eficiencia_horaria.png)."""
    aplicar_estilo_kronova(oscuro)
    p = _paleta_grafica(oscuro)
    fig, ax = plt.subplots(figsize=(7.6, 4.5))

    if sesiones_df.empty:
        ax.text(
            0.5,
            0.5,
            "Aún no hay sesiones registradas.\nRegistra tu primera sesión para identificar tu franja más eficiente.",
            ha="center",
            va="center",
            fontsize=10.5,
            color=p["texto"],
            transform=ax.transAxes,
        )
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title("Tus horas más eficientes", loc="left", pad=10)
        fig.tight_layout()
        if guardar:
            _guardar_figura(fig, "05_eficiencia_horaria.png")
        return fig

    orden_franjas = ["Mañana", "Tarde", "Noche"]
    resumen = (
        sesiones_df.groupby("franja_horaria")
        .agg(
            eficiencia_prom=("eficiencia", "mean"),
            sesiones=("eficiencia", "count"),
            horas=("duracion_horas", "sum"),
        )
        .reindex(orden_franjas)
        .dropna(subset=["eficiencia_prom"])
    )

    mejor_franja = resumen["eficiencia_prom"].idxmax()
    colores = [
        p["primario"] if franja == mejor_franja else p["secundario"]
        for franja in resumen.index
    ]

    barras = ax.bar(resumen.index, resumen["eficiencia_prom"], color=colores, width=0.48)

    for barra, (franja, fila) in zip(barras, resumen.iterrows()):
        valor = float(fila["eficiencia_prom"])
        ses = int(fila["sesiones"])
        hrs = float(fila["horas"])
        etiqueta = f"{valor:.1f} / 5\n({ses} ses., {hrs:.1f} h)"
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            valor + 0.14,
            etiqueta,
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold" if franja == mejor_franja else "normal",
            color=p["texto"],
        )
        if franja == mejor_franja:
            ax.plot(
                [barra.get_x(), barra.get_x() + barra.get_width()],
                [valor, valor],
                color=p["acento"],
                linewidth=4.0,
                solid_capstyle="butt",
            )

    ax.set_ylim(0, 5.8)
    ax.set_ylabel("Eficiencia promedio (1–5)")
    ax.set_title(
        f"Tus horas más eficientes (mejor franja: {mejor_franja})",
        loc="left",
        pad=12,
    )
    _limpiar_ejes(ax, grid_axis="y", oscuro=oscuro)
    fig.tight_layout()

    if guardar:
        _guardar_figura(fig, "05_eficiencia_horaria.png")
    return fig


def simular_escenario_academico(
    df: pd.DataFrame,
    horas_estudio: float,
    asistencia: float,
    horas_sueno: float,
    metodo: str,
) -> dict[str, Any]:
    """Estima el rango de nota esperada usando percentiles reales del dataset (sin ML).

    Busca estudiantes reales con hábitos cercanos en el dataset de 20.000 registros;
    si el grupo es muy pequeño (< 30 casos), amplía suavemente la ventana de búsqueda.
    """
    promedio_global = float(df["exam_score"].mean())
    ventanas = [
        (0.75, 8.0, 0.8),
        (1.25, 12.0, 1.3),
        (2.0, 18.0, 2.0),
        (3.0, 25.0, 3.0),
    ]

    cohorte = pd.DataFrame()
    for tol_h, tol_a, tol_s in ventanas:
        mascara = (
            df["study_hours"].between(horas_estudio - tol_h, horas_estudio + tol_h)
            & df["class_attendance"].between(asistencia - tol_a, asistencia + tol_a)
            & df["sleep_hours"].between(horas_sueno - tol_s, horas_sueno + tol_s)
            & (df["study_method"] == metodo)
        )
        candidatos = df.loc[mascara]
        if len(candidatos) >= 30:
            cohorte = candidatos
            break
        if len(candidatos) > len(cohorte):
            cohorte = candidatos

    if cohorte.empty:
        cohorte = df.loc[df["study_method"] == metodo]
    if cohorte.empty:
        cohorte = df

    nota_esperada = float(cohorte["exam_score"].mean())
    p25 = float(cohorte["exam_score"].quantile(0.25))
    p75 = float(cohorte["exam_score"].quantile(0.75))

    # Comparación directa contra autoestudio bajo hábitos similares
    mascara_auto = (
        df["study_hours"].between(horas_estudio - 1.25, horas_estudio + 1.25)
        & df["class_attendance"].between(asistencia - 12.0, asistencia + 12.0)
        & (df["study_method"] == "self-study")
    )
    cohorte_auto = df.loc[mascara_auto]
    base_auto = (
        float(cohorte_auto["exam_score"].mean())
        if len(cohorte_auto) >= 15
        else float(df.loc[df["study_method"] == "self-study", "exam_score"].mean())
    )

    return {
        "nota_esperada": round(nota_esperada, 1),
        "p25": round(p25, 1),
        "p75": round(p75, 1),
        "n_similares": int(len(cohorte)),
        "promedio_global": round(promedio_global, 1),
        "delta_global": round(nota_esperada - promedio_global, 1),
        "delta_vs_autoestudio": round(nota_esperada - base_auto, 1),
    }


def calcular_benchmark_estudiante(
    df: pd.DataFrame,
    horas_dia: float,
) -> dict[str, Any]:
    """Compara las horas diarias del estudiante contra los 20.000 registros y el Top 20 %."""
    percentil_horas = float((df["study_hours"] <= horas_dia).mean() * 100.0)
    corte_top20 = float(df["exam_score"].quantile(0.80))
    top20 = df.loc[df["exam_score"] >= corte_top20]

    horas_top20 = float(top20["study_hours"].mean())
    asistencia_top20 = float(top20["class_attendance"].mean())
    sueno_top20 = float(top20["sleep_hours"].mean())
    metodo_top20 = str(top20["study_method"].mode().iloc[0])

    # Ganancia histórica en exámenes difíciles al pasar de self-study a mixed
    dificiles = df.loc[df["exam_difficulty"] == "hard"]
    prom_auto_hard = float(dificiles.loc[dificiles["study_method"] == "self-study", "exam_score"].mean())
    prom_mixed_hard = float(dificiles.loc[dificiles["study_method"] == "mixed", "exam_score"].mean())
    prom_coach_hard = float(dificiles.loc[dificiles["study_method"] == "coaching", "exam_score"].mean())

    return {
        "percentil_horas": round(percentil_horas, 1),
        "corte_top20": round(corte_top20, 1),
        "horas_top20": round(horas_top20, 2),
        "asistencia_top20": round(asistencia_top20, 1),
        "sueno_top20": round(sueno_top20, 1),
        "metodo_top20": ETIQUETAS_METODO.get(metodo_top20, metodo_top20),
        "ganancia_mixed_dificil": round(prom_mixed_hard - prom_auto_hard, 1),
        "ganancia_coaching_dificil": round(prom_coach_hard - prom_auto_hard, 1),
    }
