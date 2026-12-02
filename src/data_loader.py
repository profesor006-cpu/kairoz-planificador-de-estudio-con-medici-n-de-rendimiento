"""Carga, validación y limpieza del Exam Score Prediction Dataset con Pandas.

Autor base del contrato: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 1).
"""

from __future__ import annotations
import os
import numpy as np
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


# Revision de contrato datos en src/analytics.py 

def _asignar_performance_band(serie_nota: pd.Series) -> pd.Series:
    """Clasifica exam_score en Bajo (< 60), Medio (60–79.9) y Alto (>= 80)."""
    condiciones = [
        serie_nota < 60,
        (serie_nota >= 60) & (serie_nota < 80),
        serie_nota >= 80,
    ]
    etiquetas = ["Bajo", "Medio", "Alto"]
    return pd.Series(
        np.select(condiciones, etiquetas, default="Desconocido"),
        index=serie_nota.index,
        dtype="object",
    )


def limpiar_dataset(
    ruta_crudo: str = "data/exam_scores_raw.csv",
    ruta_salida: str = "data/clean_data.csv",
) -> pd.DataFrame:
    """Limpia el dataset crudo, crea performance_band y guarda el CSV resultante."""
    df = pd.read_csv(ruta_crudo, encoding="utf-8")

    # Eliminar duplicados exactos
    df = df.drop_duplicates().copy()

    # Normalizar columnas de texto (minúsculas y sin espacios extremos)
    cols_texto = df.select_dtypes(include=["object", "string"]).columns
    for col in cols_texto:
        df[col] = df[col].astype("string").str.strip().str.lower()

    # Asegurar columnas numéricas clave y redondear study_hours
    for col_num in ("study_hours", "class_attendance", "exam_score"):
        if col_num in df.columns:
            df[col_num] = pd.to_numeric(df[col_num], errors="coerce")

    if "study_hours" in df.columns:
        df["study_hours"] = df["study_hours"].round(2)

    # Crear performance_band según contrato ("Bajo" < 60, "Medio" 60–79.9, "Alto" >= 80)
    if "exam_score" in df.columns:
        df["performance_band"] = _asignar_performance_band(df["exam_score"])

    # Guardar en ruta relativa
    carpeta_salida = os.path.dirname(ruta_salida)
    if carpeta_salida:
        os.makedirs(carpeta_salida, exist_ok=True)
    df.to_csv(ruta_salida, index=False, encoding="utf-8")

    return df


def cargar_datos(ruta: str = "data/clean_data.csv") -> pd.DataFrame:
    """Carga el dataset limpio desde disco."""
    return pd.read_csv(ruta, encoding="utf-8")


# Normalizacion del dataset

