"""Punto de entrada CLI para inicializar SQLite y verificar el pipeline de Kronova.

Autor: Jcosmic
"""

from __future__ import annotations

from src.database import (
    cargar_datos_demo,
    inicializar_db,
    obtener_estudiantes,
    obtener_evaluaciones,
    obtener_sesiones_df,
)
from src.planner import recomendar_metodo


def main() -> None:
    print("=== KRONOVA · Verificación inicial del sistema ===")
    inicializar_db()
    cargar_datos_demo()

    estudiantes = obtener_estudiantes()
    print(f"Estudiantes registrados en SQLite: {len(estudiantes)}")
    for est in estudiantes:
        evals = obtener_evaluaciones(est["id"])
        sesiones_df = obtener_sesiones_df(est["id"])
        print(
            f" - [{est['id']}] {est['nombre']} ({est['carrera']}) | "
            f"{est['horas_disponibles_dia']} h/día | "
            f"Evaluaciones: {len(evals)} | Sesiones: {len(sesiones_df)}"
        )

    if estudiantes:
        primero = estudiantes[0]
        evals = obtener_evaluaciones(primero["id"])
        if evals:
            ejemplo = evals[0]
            rec = recomendar_metodo(ejemplo["materia"], ejemplo["dificultad"], ejemplo["tipo"])
            print(
                f"\nEjemplo de recomendación para {ejemplo['materia']} "
                f"(dificultad {ejemplo['dificultad']}): {rec['modalidad']} -> {rec['tecnica']}"
            )

    print("\nPipeline base verificado. Ejecuta `streamlit run app.py` para abrir la interfaz.")


if __name__ == "__main__":
    main()
