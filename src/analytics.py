"""Análisis estadístico (Pandas) y visualización (Matplotlib) para Kronova.

Autor: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 4).
"""

from __future__ import annotations

import os
from typing import Any

import matplotlib.figure
import pandas as pd

OUTPUTS_DIR = "outputs"


def _asegurar_directorio_outputs() -> None:
    os.makedirs(OUTPUTS_DIR, exist_ok=True)


def resumen_general(df: pd.DataFrame) -> dict[str, Any]:
    """Calcula KPIs generales del dataset limpio para mostrar en Streamlit y reportes."""
    raise NotImplementedError("Pendiente de implementar en la rama feat/analytics.")


def graficar_rendimiento_por_curso(
    df: pd.DataFrame, guardar: bool = True
) -> matplotlib.figure.Figure:
    """Genera gráfico de promedio de notas por curso (outputs/01_rendimiento_cursos.png)."""
    raise NotImplementedError("Pendiente de implementar en la rama feat/analytics.")


def graficar_horas_y_asistencia(
    df: pd.DataFrame, guardar: bool = True
) -> matplotlib.figure.Figure:
    """Genera gráfico de relación entre horas de estudio, asistencia y nota (outputs/02_horas_asistencia.png)."""
    raise NotImplementedError("Pendiente de implementar en la rama feat/analytics.")


def graficar_metodos_y_dificultad(
    df: pd.DataFrame, guardar: bool = True
) -> matplotlib.figure.Figure:
    """Genera gráfico de notas según study_method y exam_difficulty (outputs/03_metodos_dificultad.png)."""
    raise NotImplementedError("Pendiente de implementar en la rama feat/analytics.")


def graficar_rangos_rendimiento(
    df: pd.DataFrame, guardar: bool = True
) -> matplotlib.figure.Figure:
    """Genera gráfico de distribución por performance_band (outputs/04_rangos_rendimiento.png)."""
    raise NotImplementedError("Pendiente de implementar en la rama feat/analytics.")


def graficar_eficiencia_horaria(
    sesiones_df: pd.DataFrame, guardar: bool = True
) -> matplotlib.figure.Figure:
    """Genera gráfico de eficiencia promedio por franja horaria desde SQLite (outputs/05_eficiencia_horaria.png)."""
    raise NotImplementedError("Pendiente de implementar en la rama feat/analytics.")
