"""Carga, validación y limpieza del Exam Score Prediction Dataset con Pandas.

Autora de limpieza y exploración: Sonia (Eveligret)
Integración al contrato y adaptación a módulo: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 1).
"""

from __future__ import annotations

import os

import pandas as pd

DEFAULT_RAW_PATH = "data/exam_scores_raw.csv"
DEFAULT_CLEAN_PATH = "data/clean_data.csv"

COLUMNAS_CATEGORICAS = (
    "gender",
    "internet_access",
    "sleep_quality",
    "study_method",
    "facility_rating",
    "exam_difficulty",
)

NULOS_DISFRAZADOS = {"", "na", "n/a", "null", "none", "nan"}


def _clasificar_rendimiento(nota: float) -> str:
    """Clasifica una nota (0-100) en la banda de rendimiento del contrato."""
    if nota < 60.0:
        return "Bajo"
    if nota < 80.0:
        return "Medio"
    return "Alto"


def limpiar_dataset(
    ruta_crudo: str = DEFAULT_RAW_PATH,
    ruta_salida: str = DEFAULT_CLEAN_PATH,
) -> pd.DataFrame:
    """Carga el CSV crudo, limpia y normaliza columnas, valida rangos y exporta clean_data.csv.

    Pasos de limpieza (alineados con docs/CONTRATOS_DE_DATOS.md):
    - Lee ruta_crudo con pd.read_csv().
    - Normaliza nombres de columnas a snake_case en minúsculas.
    - Elimina espacios laterales y convierte nulos disfrazados ('na', 'n/a', 'null', 'none', '').
    - Elimina filas con nulos y registros duplicados (incluyendo student_id duplicado).
    - Normaliza categorías de texto a minúsculas y limpia espacios en `course`.
    - Valida rangos lógicos de variables numéricas y redondea `study_hours` a 2 decimales.
    - Crea la columna derivada `performance_band`: 'Bajo' (<60), 'Medio' (60-79.9), 'Alto' (>=80).
    - Guarda el resultado en ruta_salida y retorna el DataFrame limpio.
    """
    df = pd.read_csv(ruta_crudo)

    # Normalizar nombres de columnas a snake_case en minúsculas
    df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

    # Limpiar espacios en columnas de texto y convertir nulos disfrazados a NA
    columnas_texto = list(COLUMNAS_CATEGORICAS) + ["course"]
    for col in columnas_texto:
        if col in df.columns:
            serie = df[col].astype("string").str.strip()
            df[col] = serie.where(~serie.str.lower().isin(NULOS_DISFRAZADOS), pd.NA)

    # Normalizar categorías a minúsculas (course conserva su texto limpio)
    for col in COLUMNAS_CATEGORICAS:
        if col in df.columns:
            df[col] = df[col].str.lower()

    # Eliminar filas con valores faltantes y duplicados
    df = df.dropna().drop_duplicates()
    if "student_id" in df.columns:
        df = df.drop_duplicates(subset=["student_id"])

    # Validar tipos y rangos numéricos según contrato
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df["study_hours"] = pd.to_numeric(df["study_hours"], errors="coerce")
    df["class_attendance"] = pd.to_numeric(df["class_attendance"], errors="coerce")
    df["sleep_hours"] = pd.to_numeric(df["sleep_hours"], errors="coerce")
    df["exam_score"] = pd.to_numeric(df["exam_score"], errors="coerce")
    df = df.dropna(subset=["age", "study_hours", "class_attendance", "sleep_hours", "exam_score"])

    mascara_valida = (
        df["age"].between(15, 35)
        & (df["study_hours"] >= 0.0)
        & df["class_attendance"].between(0.0, 100.0)
        & df["sleep_hours"].between(0.0, 24.0)
        & df["exam_score"].between(0.0, 100.0)
    )
    df = df.loc[mascara_valida].copy()

    df["age"] = df["age"].astype(int)
    df["study_hours"] = df["study_hours"].round(2)

    # Crear columna derivada performance_band
    df["performance_band"] = df["exam_score"].apply(_clasificar_rendimiento)

    # Exportar CSV limpio
    os.makedirs(os.path.dirname(ruta_salida) or ".", exist_ok=True)
    df.to_csv(ruta_salida, index=False)
    return df.reset_index(drop=True)


def cargar_datos(ruta: str = DEFAULT_CLEAN_PATH) -> pd.DataFrame:
    """Carga y devuelve el DataFrame limpio listo para analytics.py y app.py."""
    if not os.path.exists(ruta) and ruta == DEFAULT_CLEAN_PATH and os.path.exists(DEFAULT_RAW_PATH):
        return limpiar_dataset(DEFAULT_RAW_PATH, DEFAULT_CLEAN_PATH)
    return pd.read_csv(ruta)


if __name__ == "__main__":
    limpio = limpiar_dataset()
    print(f"Dataset limpio generado en {DEFAULT_CLEAN_PATH}: {limpio.shape[0]} filas x {limpio.shape[1]} columnas")
    print("Distribución de performance_band:")
    print(limpio["performance_band"].value_counts())
