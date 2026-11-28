"""Interfaz principal de Kronova en Streamlit (esqueleto inicial).

Autor base: Jcosmic
Desarrolladores UI (rama feat/ui-streamlit): Yosgluis y Jose.
"""

from __future__ import annotations

import streamlit as st

from src.database import (
    cargar_datos_demo,
    inicializar_db,
    obtener_estudiantes,
    obtener_evaluaciones,
    obtener_sesiones_df,
)
from src.planner import recomendar_metodo

st.set_page_config(
    page_title="Kronova — Planificador de Estudio",
    page_icon="⏱️",
    layout="wide",
)

# Inicializar base de datos local y perfiles de demostración
inicializar_db()
cargar_datos_demo()

st.title("⏱️ Kronova · Planificador de Estudio y Análisis Académico")
st.caption("Proyecto Final Módulo Python (SIC 2026) · Arquitectura base")

estudiantes = obtener_estudiantes()
opciones = {f"{e['nombre']} — {e['carrera']}": e for e in estudiantes}

with st.sidebar:
    st.header("Perfil del Estudiante")
    seleccion = st.selectbox("Selecciona un estudiante:", list(opciones.keys()))
    estudiante = opciones[seleccion]
    st.metric("Horas disponibles / día", f"{estudiante['horas_disponibles_dia']} h")
    st.info(f"Franja preferida: **{estudiante['franja_preferida']}**")

tab_evals, tab_cal, tab_rescate, tab_analisis = st.tabs(
    [
        "📚 Evaluaciones",
        "📅 Calendario y Reajuste",
        "🚨 Modo Rescate",
        "📊 Análisis y Eficiencia",
    ]
)

with tab_evals:
    st.subheader(f"Evaluaciones próximas de {estudiante['nombre']}")
    evals = obtener_evaluaciones(estudiante["id"])
    if evals:
        st.dataframe(evals, use_container_width=True)
        ejemplo = evals[0]
        rec = recomendar_metodo(ejemplo["materia"], ejemplo["dificultad"], ejemplo["tipo"])
        st.success(
            f"**Sugerencia para {ejemplo['materia']}:** modalidad `{rec['modalidad']}` "
            f"({rec['tecnica']}). {rec['motivo']}"
        )
    else:
        st.warning("No hay evaluaciones registradas para este estudiante.")
    st.caption("TODO (feat/ui-streamlit): agregar formulario para registrar nuevas evaluaciones y estudiantes.")

with tab_cal:
    st.subheader("Calendario personalizado y reajuste automático")
    st.info("Pendiente de conectar con `src/planner.py` (`generar_calendario` y `reajustar_calendario`).")

with tab_rescate:
    st.subheader("Modo Rescate (Optimización de notas)")
    st.info("Pendiente de conectar con `src/planner.py` (`modo_rescate`).")

with tab_analisis:
    st.subheader("Análisis de rendimiento y horas de mayor eficiencia")
    sesiones_df = obtener_sesiones_df(estudiante["id"])
    st.write("Sesiones registradas en SQLite (base para eficiencia horaria):")
    st.dataframe(sesiones_df, use_container_width=True)
    st.info("Pendiente de conectar con `src/analytics.py` (`resumen_general` y gráficos Matplotlib).")
