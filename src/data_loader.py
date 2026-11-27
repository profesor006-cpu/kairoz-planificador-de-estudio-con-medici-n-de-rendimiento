"""Carga, validación y limpieza del Exam Score Prediction Dataset con Pandas.

Autor base del contrato: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 1).
"""

from __future__ import annotations

import pandas as pd

DEFAULT_RAW_PATH = "data/exam_scores_raw.csv"
DEFAULT_CLEAN_PATH = "data/clean_data.csv"


def limpiar_dataset(
    ruta_crudo: str = DEFAULT_RAW_PATH,
    ruta_salida: str = DEFAULT_CLEAN_PATH,
) -> pd.DataFrame:
    """Carga el CSV crudo, limpia y normaliza columnas, valida rangos y exporta clean_data.csv.

    TODO (rama feat/data-cleaning):
    - Leer ruta_crudo con pd.read_csv()
    - Normalizar nombres de columnas a snake_case minúsculas
    - Eliminar duplicados y manejar valores faltantes (NaN) si existen
    - Normalizar categorías de texto a minúsculas y sin espacios laterales
    - Validar rangos: exam_score (0-100), class_attendance (0-100), sleep_hours (0-24)
    - Crear columna derivada `performance_band`: 'Bajo' (<60), 'Medio' (60-79.9), 'Alto' (>=80)
    - Guardar en ruta_salida y retornar el DataFrame limpio
    """
    raise NotImplementedError("Pendiente de implementar en la rama feat/data-cleaning.")


def cargar_datos(ruta: str = DEFAULT_CLEAN_PATH) -> pd.DataFrame:
    """Carga y devuelve el DataFrame limpio listo para analytics.py y app.py."""
    return pd.read_csv(ruta)
