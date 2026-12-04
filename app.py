"""Interfaz principal de Kronova en Streamlit: ingreso, planificador, Modo Rescate y análisis.

Autor base: Jcosmic
Desarrollo UI (rama feat/ui-streamlit): Jose y Yosgluis.
Gestión de calificaciones, estado, eliminación y pulido táctil (feat/ui-polish): Jcosmic.
Documentación técnica de funciones y referencias de uso añadida.
"""

from __future__ import annotations

import base64
import csv
import html
import io
from datetime import date, datetime, timedelta
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src import analytics, auth, theme
from src.data_loader import cargar_datos
from src.database import (
    actualizar_disponibilidad_estudiante,
    actualizar_estado_evaluacion,
    actualizar_evaluacion,
    actualizar_horas_completadas,
    cargar_datos_demo,
    eliminar_estudiante,
    eliminar_evaluacion,
    guardar_evaluacion,
    inicializar_db,
    obtener_evaluaciones,
    obtener_materias,
    obtener_sesiones_df,
    registrar_calificacion,
    registrar_sesion,
)
from src.planner import (
    filtrar_evaluaciones_vigentes,
    modo_rescate,
    reajustar_calendario,
    recomendar_metodo,
)

st.set_page_config(
    page_title="Kronova · Planificador de estudio",
    page_icon=str(theme.ruta_logo("isotipo", "claro")),
    layout="wide",
    initial_sidebar_state="expanded",
)

SECCIONES = {
    "perfil": ("Perfil y evaluaciones", ":material/person:"),
    "calendario": ("Calendario", ":material/calendar_month:"),
    "rescate": ("Modo Rescate", ":material/sos:"),
    "analisis": ("Panel de análisis", ":material/bar_chart:"),
}
TIPOS = ["Examen", "Proyecto", "Taller", "Exposición"]
FRANJAS = list(auth.FRANJAS)
MODALIDADES = {
    "coaching": "Tutoría (coaching)",
    "online videos": "Videos en línea",
    "self-study": "Autoestudio",
    "group study": "Estudio en grupo",
    "mixed": "Mixto",
}
CURSOS_LEGIBLES = {
    "ba": "Artes y Humanidades (BA)",
    "b.sc": "Ciencias (B.Sc)",
    "b.tech": "Ingeniería y Tecnología (B.Tech)",
    "bba": "Administración (BBA)",
    "bca": "Computación (BCA)",
    "b.com": "Comercio (B.Com)",
    "diploma": "Diplomado",
}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS_VISIBLES = 7  # días del calendario que se muestran abiertos; el resto va en un expander


# utilidades
def fecha_legible(iso: str) -> str:
    """Convierte una fecha en formato ISO (YYYY-MM-DD) a texto descriptivo legible.

    Qué hace:
        Transforma una cadena de fecha ISO en el formato "<Día_semana> <día> de <mes_abreviado>"
        (ejemplo: "Lunes 30 de nov").

    Dónde se usa en el código:
        - `mostrar_plan()`: en la función interna `tarjeta_dia()` para encabezar cada bloque diario del calendario.
        - `vista_calendario()`: para notificar al usuario qué día específico fue marcado como incumplido tras un reajuste.
    """
    d = date.fromisoformat(iso)
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]}"


def fecha_corta(iso: str) -> str:
    """Formatea una fecha en formato ISO (YYYY-MM-DD) a una representación compacta.

    Qué hace:
        Convierte la cadena ISO a "<día> <mes_abreviado> <año>" (ejemplo: "30 nov 2026").

    Dónde se usa en el código:
        - `vista_perfil()`: en la construcción de la tabla resumen de evaluaciones (columna "Entrega")
          y en las etiquetas del selector de recomendaciones de estudio.
        - `tabla_rescate()`: en la columna "Entrega" de las tablas de evaluaciones priorizadas y descartadas.
    """
    d = date.fromisoformat(iso)
    return f"{d.day} {MESES[d.month - 1]} {d.year}"


def ir_a(seccion: str) -> None:
    """Actualiza la vista activa en el estado de sesión de Streamlit.

    Qué hace:
        Asigna el identificador de la sección destino a `st.session_state["seccion"]`
        para cambiar de pantalla en el siguiente ciclo de renderizado.

    Dónde se usa en el código:
        - `barra_lateral()`: como callback (`on_click`) de los botones de navegación principal.
        - `vista_calendario()`: en el botón de redirección a "perfil" (cuando no hay evaluaciones)
          y en el botón "Ir al Modo Rescate" cuando faltan horas de estudio.
        - `vista_rescate()`: en el botón "Agregar evaluación" que redirige a "perfil" si no hay pendientes.
    """
    st.session_state["seccion"] = seccion


def avisar(mensaje: str) -> None:
    """Almacena un mensaje temporal en la sesión para mostrarlo tras una recarga.

    Qué hace:
        Guarda `mensaje` en `st.session_state["aviso"]` de modo que sobreviva a una llamada
        inmediata de `st.rerun()` y sea desplegado posteriormente.

    Dónde se usa en el código:
        - `pantalla_ingreso()`: al registrar exitosamente una nueva cuenta de estudiante.
        - `vista_perfil()`: al guardar una nueva evaluación en la base de datos.
        - `vista_calendario()`: al registrar una sesión de estudio completada.
    """
    st.session_state["aviso"] = mensaje


def mostrar_aviso() -> None:
    """Extrae y despliega en pantalla cualquier notificación pendiente en la sesión.

    Qué hace:
        Obtiene y elimina (`pop`) el mensaje guardado en `st.session_state["aviso"]`;
        si existe, lo muestra mediante una notificación flotante (`st.toast`).

    Dónde se usa en el código:
        - `main()`: se ejecuta en cada ciclo principal una vez que el usuario ha iniciado sesión,
          justo antes de renderizar la vista activa.
    """
    mensaje = st.session_state.pop("aviso", None)
    if mensaje:
        st.toast(mensaje)


def tarjeta_metodo(rec: dict[str, str]) -> None:
    """Renderiza una tarjeta visual con la recomendación de estudio para una evaluación.

    Qué hace:
        Muestra dentro de un contenedor con borde la modalidad traducida, la técnica sugerida,
        el método específico y la justificación basada en el área detectada.

    Dónde se usa en el código:
        - `vista_perfil()`: en la subsección "Cómo estudiar cada evaluación", pasando el diccionario
          retornado por `recomendar_metodo()`.
    """
    with st.container(border=True):
        st.markdown(f"**{MODALIDADES.get(rec['modalidad'], rec['modalidad'])}** · {rec['tecnica']}")
        st.markdown(f"Método sugerido: {rec['metodo']}")
        st.caption(f"{rec['motivo']} (Área detectada: {rec['area']})")


@st.cache_resource(show_spinner=False)
def preparar_base_de_datos() -> bool:
    """Inicializa el esquema de la base de datos y carga los registros de demostración.

    Qué hace:
        Ejecuta `inicializar_db()` y `cargar_datos_demo()` una única vez por proceso del servidor
        gracias al decorador `@st.cache_resource`.

    Dónde se usa en el código:
        - `main()`: primera instrucción ejecutada al arrancar la aplicación antes de aplicar el tema
          o evaluar la sesión del usuario.
    """
    inicializar_db()
    cargar_datos_demo()
    return True


@st.cache_data(show_spinner=False)
def datos_historicos() -> pd.DataFrame:
    """Carga y almacena en caché el dataset limpio de rendimiento estudiantil.

    Qué hace:
        Invoca `cargar_datos()` (proveniente de `src.data_loader`) y cachea el DataFrame resultante
        para evitar lecturas repetitivas desde disco.

    Dónde se usa en el código:
        - `figura_historica()`: para alimentar las funciones de generación de gráficos de `analytics`.
        - `vista_analisis()`: para calcular métricas generales, estadísticas descriptivas y tablas
          comparativas en las pestañas del panel de análisis.
    """
    return cargar_datos()


def _figura_a_png(fig: Any) -> bytes:
    """Exporta una figura de Matplotlib a bytes PNG en memoria y libera la figura."""
    buf = io.BytesIO()
    try:
        fig.savefig(
            buf,
            format="png",
            dpi=150,
            bbox_inches="tight",
            facecolor=fig.get_facecolor(),
        )
        return buf.getvalue()
    finally:
        plt.close(fig)


@st.cache_data(show_spinner=False)
def imagen_grafica_historica(nombre: str, oscuro: bool = False) -> bytes:
    """Genera y cachea como PNG (bytes) un gráfico histórico de Matplotlib."""
    fig = getattr(analytics, nombre)(datos_historicos(), guardar=False, oscuro=oscuro)
    return _figura_a_png(fig)


@st.cache_data(show_spinner=False)
def imagen_horas_y_asistencia(horas_usuario: float, oscuro: bool = False) -> bytes:
    """Genera y cachea como PNG el gráfico de horas/asistencia con marcador personal."""
    fig = analytics.graficar_horas_y_asistencia(
        datos_historicos(),
        guardar=False,
        horas_usuario=horas_usuario,
        oscuro=oscuro,
    )
    return _figura_a_png(fig)


@st.cache_data(show_spinner=False)
def imagen_eficiencia_horaria(
    firma_sesiones: tuple[tuple[str, int, float], ...],
    oscuro: bool = False,
) -> bytes:
    """Genera y cachea como PNG el gráfico de eficiencia horaria del estudiante."""
    sesiones_df = pd.DataFrame(
        firma_sesiones, columns=["franja_horaria", "eficiencia", "duracion_horas"]
    )
    fig = analytics.graficar_eficiencia_horaria(
        sesiones_df, guardar=False, oscuro=oscuro
    )
    return _figura_a_png(fig)


@st.cache_data(show_spinner=False)
def resumen_historico_cache() -> dict[str, Any]:
    """Cachea los KPIs globales del dataset histórico."""
    return analytics.resumen_general(datos_historicos())


@st.cache_data(show_spinner=False)
def benchmark_estudiante_cache(horas_dia: float) -> dict[str, Any]:
    """Cachea el benchmark del estudiante contra el Top 20 % para sus horas diarias."""
    return analytics.calcular_benchmark_estudiante(datos_historicos(), horas_dia)


@st.cache_data(show_spinner=False)
def tablas_analisis_cache() -> dict[str, Any]:
    """Precalcula y cachea las tablas estadísticas derivadas del dataset histórico."""
    df = datos_historicos()
    etiquetas_vars = [
        ("age", "Edad (años)", "{:.1f}"),
        ("study_hours", "Horas de estudio al día", "{:.2f} h"),
        ("class_attendance", "Asistencia a clases", "{:.1f} %"),
        ("sleep_hours", "Horas de sueño por noche", "{:.1f} h"),
        ("exam_score", "Nota del examen (0–100)", "{:.1f}"),
    ]
    filas_desc = []
    for col_name, nombre_legible, fmt in etiquetas_vars:
        if col_name in df.columns:
            s = df[col_name]
            filas_desc.append(
                {
                    "Variable": nombre_legible,
                    "Promedio": fmt.format(float(s.mean())),
                    "Desviación": fmt.format(float(s.std())),
                    "Mínimo": fmt.format(float(s.min())),
                    "Mediana (50 %)": fmt.format(float(s.median())),
                    "Máximo": fmt.format(float(s.max())),
                }
            )
    descriptiva = pd.DataFrame(filas_desc).set_index("Variable") if filas_desc else pd.DataFrame()

    por_curso = df.groupby("course")["exam_score"].agg(["mean", "count"]).round(2)
    por_curso.index = [CURSOS_LEGIBLES.get(str(c).lower(), str(c)) for c in por_curso.index]
    por_curso.index.name = "Carrera"
    por_curso = por_curso.rename(
        columns={"mean": "Nota promedio", "count": "Estudiantes"}
    ).sort_values("Nota promedio", ascending=False)

    corr = df[["study_hours", "class_attendance", "exam_score"]].corr().round(2)
    cruce = df.pivot_table(
        index="study_method",
        columns="exam_difficulty",
        values="exam_score",
        aggfunc="mean",
    ).round(1)

    return {
        "descriptiva": descriptiva,
        "por_curso": por_curso,
        "corr_horas": float(corr.loc["study_hours", "exam_score"]),
        "corr_asist": float(corr.loc["class_attendance", "exam_score"]),
        "cruce_metodos": cruce,
    }


def mostrar_figura(nombre: str) -> None:
    """Despliega en la interfaz un gráfico histórico cacheado como PNG."""
    try:
        png = imagen_grafica_historica(nombre, theme.tema_actual() == "oscuro")
        st.image(png, width="stretch")
    except Exception as exc:  # noqa: BLE001 - la interfaz no debe caerse por un gráfico
        st.info("Este gráfico no está disponible por ahora.")
        st.caption(f"Detalle técnico: {exc}")


# --------------------------------------------------------------------------- ingreso
def pantalla_ingreso() -> None:
    """Renderiza la pantalla de autenticación y registro de nuevos estudiantes.

    Qué hace:
        Presenta el selector de tema, el logotipo institucional y dos pestañas ("Ingresar" y
        "Crear cuenta"). Valida credenciales mediante `auth.iniciar_sesion()` o registra nuevos
        usuarios con `auth.registrar_estudiante()`, guardando el perfil en `st.session_state["estudiante"]`.

    Dónde se usa en el código:
        - `main()`: se invoca cuando `st.session_state.get("estudiante")` es `None` (usuario no autenticado).
    """
    _, derecha = st.columns([5, 1])
    with derecha:
        theme.boton_tema("tema_ingreso")

    _, centro, _ = st.columns([1, 1.5, 1])
    with centro:
        with st.container(border=True):
            theme.logo_centrado("logotipo", 220)
            st.markdown(
                "<p style='text-align:center;margin-bottom:1.25rem;opacity:0.85'>Estudia con tiempo, no contra él.</p>",
                unsafe_allow_html=True,
            )
            tab_ingresar, tab_crear = st.tabs(["Ingresar", "Crear cuenta"])

            with tab_ingresar:
                with st.form("form_ingreso"):
                    correo = st.text_input("Correo", key="ingreso_correo")
                    contrasena = st.text_input("Contraseña", type="password", key="ingreso_contrasena")
                    enviar = st.form_submit_button("Ingresar", type="primary", use_container_width=True)
                if enviar:
                    estudiante, error = auth.iniciar_sesion(correo, contrasena)
                    if estudiante:
                        st.session_state["estudiante"] = estudiante
                        st.session_state["seccion"] = "perfil"
                        st.rerun()
                    st.info(error)
                st.divider()
                if st.button(
                    "Probar con cuenta demo (Camila)",
                    key="btn_demo_rapido",
                    icon=":material/play_circle:",
                    use_container_width=True,
                ):
                    est_demo, err_demo = auth.iniciar_sesion("camila@example.com", "123456Y")
                    if est_demo:
                        st.session_state["estudiante"] = est_demo
                        st.session_state["seccion"] = "perfil"
                        avisar("Ingresaste con el perfil de demostración de Camila Rojas.")
                        st.rerun()
                    else:
                        st.info(err_demo)

            with tab_crear:
                with st.form("form_registro", enter_to_submit=False):
                    nombre = st.text_input("Nombre", key="registro_nombre")
                    correo_nuevo = st.text_input("Correo", key="registro_correo")
                    carrera = st.text_input("Carrera", key="registro_carrera")
                    c1, c2 = st.columns(2)
                    horas = c1.number_input("Horas de estudio por día", 0.5, 16.0, 3.0, 0.5, key="registro_horas")
                    franja = c2.selectbox("Franja preferida", FRANJAS, key="registro_franja")
                    clave = st.text_input(
                        "Contraseña", type="password", key="registro_clave",
                        help=f"Mínimo {auth.LONGITUD_MINIMA} caracteres.",
                    )
                    confirmacion = st.text_input("Repite la contraseña", type="password", key="registro_confirmacion")
                    crear = st.form_submit_button("Crear cuenta", type="primary", use_container_width=True)
                if crear:
                    estudiante, error = auth.registrar_estudiante(
                        nombre, correo_nuevo, clave, confirmacion, carrera, horas, franja
                    )
                    if estudiante:
                        st.session_state["estudiante"] = estudiante
                        st.session_state["seccion"] = "perfil"
                        st.session_state["mostrar_tutorial"] = True
                        st.session_state["tutorial_cerrado"] = False
                        avisar("Tu cuenta está lista. Revisa la guía rápida y agrega tu primera evaluación.")
                        st.rerun()
                    st.info(error)


# --------------------------------------------------------------------------- barra lateral
def barra_lateral(
    estudiante: dict[str, Any],
    evaluaciones: list[dict[str, Any]] | None = None,
) -> None:
    """Construye el menú de navegación lateral y los controles de sesión.

    Qué hace:
        Muestra el logotipo, el nombre y carrera del estudiante autenticado, los botones de
        navegación entre las secciones definidas en `SECCIONES`, el botón de cambio de tema y
        el botón para cerrar sesión limpiando `auth.CLAVES_SESION`.

    Dónde se usa en el código:
        - `main()`: se ejecuta en todas las pantallas privadas una vez verificada la sesión activa.
    """
    theme.mostrar_logo_lateral()
    hoy_lat = date.today().isoformat()
    if evaluaciones is None:
        evaluaciones = obtener_evaluaciones(estudiante["id"])
    pendientes_lat = sum(
        1
        for e in evaluaciones
        if not e["completada"] and e["fecha_entrega"] > hoy_lat
    )
    etiqueta_pend = "1 pendiente" if pendientes_lat == 1 else f"{pendientes_lat} pendientes"
    with st.sidebar:
        st.markdown(f"**{estudiante['nombre']}**")
        st.caption(estudiante["carrera"])
        st.caption(
            f"{estudiante['horas_disponibles_dia']:g} h/día · {estudiante['franja_preferida']} · {etiqueta_pend}"
        )
        st.divider()
        actual = st.session_state.get("seccion", "perfil")
        for clave, (titulo, icono) in SECCIONES.items():
            st.button(
                titulo,
                key=f"nav_{clave}",
                icon=icono,
                type="primary" if clave == actual else "secondary",
                use_container_width=True,
                on_click=ir_a,
                args=(clave,),
            )
        st.divider()
        if st.button("Guía rápida", key="abrir_tutorial", icon=":material/help:", use_container_width=True):
            st.session_state["mostrar_tutorial"] = True
            st.session_state["tutorial_cerrado"] = False
            st.session_state["seccion"] = "perfil"
            st.rerun()
        theme.boton_tema("tema_lateral")
        if st.button("Cerrar sesión", key="cerrar_sesion", icon=":material/logout:", use_container_width=True):
            for clave in auth.CLAVES_SESION:
                st.session_state.pop(clave, None)
            st.session_state.pop("mostrar_tutorial", None)
            st.session_state.pop("tutorial_cerrado", None)
            st.rerun()


# --------------------------------------------------------------------------- perfil y evaluaciones
@st.fragment
def _fragmento_gestionar_evaluacion(
    estudiante_id: int, evaluaciones: list[dict[str, Any]]
) -> None:
    """Fragmento aislado para seleccionar y editar/calificar/eliminar una evaluación."""
    etiquetas_gestion = {
        f"#{e['id']} · {e['materia']} · {e['tipo']} · {fecha_corta(e['fecha_entrega'])}": e
        for e in evaluaciones
    }
    seleccion_gestion = st.selectbox(
        "Elige la evaluación que quieres actualizar",
        list(etiquetas_gestion),
        key="perfil_gestion_eval",
    )
    ev_sel = etiquetas_gestion[seleccion_gestion]

    t_nota, t_editar, t_borrar = st.tabs(["Calificación y estado", "Editar datos", "Eliminar"])

    with t_nota:
        col_nota, col_estado = st.columns(2)
        with col_nota:
            nota_inicial = (
                float(ev_sel["calificacion"]) if ev_sel.get("calificacion") is not None else 15.0
            )
            nota = st.number_input(
                "Calificación obtenida (0 a 20)",
                min_value=0.0,
                max_value=20.0,
                value=nota_inicial,
                step=0.5,
                format="%.2f",
                key=f"nota_eval_{ev_sel['id']}",
            )
            if st.button(
                "Guardar nota y marcar completada",
                key=f"btn_nota_{ev_sel['id']}",
                type="primary",
                icon=":material/task_alt:",
                use_container_width=True,
            ):
                registrar_calificacion(
                    ev_sel["id"], estudiante_id, ev_sel["materia_id"], float(nota)
                )
                actualizar_estado_evaluacion(
                    ev_sel["id"], estudiante_id, ev_sel["materia_id"], 1
                )
                st.session_state.pop("plan_reajustado", None)
                avisar(f"Calificación de {ev_sel['materia']} ({nota:.2f}/20) registrada.")
                st.rerun(scope="app")

        with col_estado:
            esta_completada = bool(ev_sel["completada"])
            texto_estado = (
                "Marcar como pendiente" if esta_completada else "Marcar como completada (sin nota)"
            )
            nuevo_estado = 0 if esta_completada else 1
            st.write("")
            st.write("")
            if st.button(
                texto_estado,
                key=f"btn_estado_{ev_sel['id']}",
                icon=":material/undo:" if esta_completada else ":material/check_circle:",
                use_container_width=True,
            ):
                actualizar_estado_evaluacion(
                    ev_sel["id"], estudiante_id, ev_sel["materia_id"], nuevo_estado
                )
                st.session_state.pop("plan_reajustado", None)
                avisar(
                    f"{ev_sel['materia']} marcada como "
                    f"{'pendiente' if nuevo_estado == 0 else 'completada'}."
                )
                st.rerun(scope="app")

    with t_editar:
        with st.form(f"form_editar_eval_{ev_sel['id']}", enter_to_submit=False):
            ed1, ed2 = st.columns(2)
            nueva_fecha = ed1.date_input(
                "Fecha de entrega",
                value=date.fromisoformat(ev_sel["fecha_entrega"]),
                key=f"ed_fecha_{ev_sel['id']}",
            )
            nuevo_pct = ed2.number_input(
                "Valor en la nota (%)",
                1.0,
                100.0,
                float(ev_sel["porcentaje"]),
                1.0,
                key=f"ed_pct_{ev_sel['id']}",
            )
            ed3, ed4 = st.columns(2)
            nuevas_h_est = ed3.number_input(
                "Horas estimadas",
                0.5,
                200.0,
                float(ev_sel["horas_estimadas"]),
                0.5,
                key=f"ed_horas_{ev_sel['id']}",
            )
            nueva_dif = ed4.number_input(
                "Dificultad (1 a 5)",
                1,
                5,
                int(ev_sel["dificultad"]),
                1,
                key=f"ed_dif_{ev_sel['id']}",
            )
            nueva_desc = st.text_input(
                "Descripción",
                value=str(ev_sel.get("descripcion") or ""),
                key=f"ed_desc_{ev_sel['id']}",
            )
            guardar_ed = st.form_submit_button(
                "Guardar cambios", type="primary", icon=":material/save:"
            )
        if guardar_ed:
            actualizar_evaluacion(
                ev_sel["id"],
                estudiante_id,
                nueva_fecha.isoformat(),
                float(nuevo_pct),
                int(nueva_dif),
                float(nuevas_h_est),
                nueva_desc or f"{ev_sel['tipo']} de {ev_sel['materia']}",
            )
            st.session_state.pop("plan_reajustado", None)
            avisar(f"Cambios en {ev_sel['materia']} guardados. Tu calendario se actualizó.")
            st.rerun(scope="app")

    with t_borrar:
        st.caption(
            f"Esta acción eliminará permanentemente «{ev_sel['materia']} · {ev_sel['tipo']}» "
            "de tus evaluaciones."
        )
        confirmar_borrado = st.checkbox(
            "Confirmo que quiero eliminar esta evaluación",
            key=f"confirm_del_{ev_sel['id']}",
        )
        if st.button(
            "Eliminar evaluación",
            key=f"btn_del_{ev_sel['id']}",
            icon=":material/delete:",
            disabled=not confirmar_borrado,
        ):
            eliminar_evaluacion(ev_sel["id"], estudiante_id, ev_sel["materia_id"])
            st.session_state.pop("plan_reajustado", None)
            avisar(f"Evaluación de {ev_sel['materia']} eliminada.")
            st.rerun(scope="app")


@st.fragment
def _fragmento_como_estudiar(evaluaciones: list[dict[str, Any]]) -> None:
    """Fragmento aislado para consultar recomendaciones por evaluación sin recargar la página."""
    st.caption(
        "Kronova adapta la modalidad y técnica de estudio según el área de cada materia, "
        "el tipo de evaluación y su dificultad."
    )
    opciones = {
        f"{e['materia']} · {e['tipo']} · {fecha_corta(e['fecha_entrega'])}": e for e in evaluaciones
    }
    elegida = opciones[st.selectbox("Evaluación", list(opciones), key="perfil_metodo")]
    tarjeta_metodo(recomendar_metodo(elegida["materia"], elegida["dificultad"], elegida["tipo"]))


def vista_perfil(
    estudiante: dict[str, Any],
    evaluaciones: list[dict[str, Any]] | None = None,
) -> None:
    """Renderiza la vista de perfil del estudiante y gestión de evaluaciones.

    Qué hace:
        Muestra métricas personales (horas/día, franja preferida, pendientes), una tabla con todas
        las evaluaciones registradas y su estado, un formulario desplegable para añadir nuevas
        evaluaciones (`guardar_evaluacion`) y un selector de recomendaciones de estudio (`tarjeta_metodo`).

    Dónde se usa en el código:
        - Diccionario `VISTAS["perfil"]`, invocado desde `main()` cuando la sección activa es `"perfil"`
          (vista por defecto al iniciar sesión).
    """
    st.title("Perfil y evaluaciones")
    st.caption(f"{estudiante['nombre']} · {estudiante['carrera']} · {estudiante['correo']}")

    if evaluaciones is None:
        evaluaciones = obtener_evaluaciones(estudiante["id"])
    hoy = date.today().isoformat()
    pendientes = [e for e in evaluaciones if not e["completada"] and e["fecha_entrega"] > hoy]

    debe_mostrar_tutorial = st.session_state.get("mostrar_tutorial", False) or (
        not evaluaciones and not st.session_state.get("tutorial_cerrado", False)
    )
    if debe_mostrar_tutorial:
        with st.container(border=True):
            st.subheader("Bienvenido a Kronova · Guía rápida en 4 pasos")
            st.caption(
                "Tu espacio para planificar con datos reales, sin estrés ni calendarios que se rompen."
            )
            p1, p2 = st.columns(2)
            with p1:
                st.markdown("**1. Registra tus evaluaciones**")
                st.caption("Agrega exámenes, proyectos o talleres con fecha, peso (%) y dificultad aquí abajo.")
                st.markdown("**3. Reajusta o activa Modo Rescate**")
                st.caption("Si un día no puedes estudiar, recalculamos tu plan; si falta tiempo, priorizamos tus notas.")
            with p2:
                st.markdown("**2. Genera y exporta tu calendario**")
                st.caption("En Calendario verás bloques diarios priorizados listos para llevar a Google/Apple Calendar.")
                st.markdown("**4. Mide tu eficiencia real**")
                st.caption("Registra sesiones y notas para descubrir tu mejor franja horaria y simular escenarios.")
            if st.button(
                "Entendido, empezar",
                key="cerrar_tutorial",
                type="primary",
                icon=":material/check:",
            ):
                st.session_state["mostrar_tutorial"] = False
                st.session_state["tutorial_cerrado"] = True
                st.rerun()

    c1, c2, c3 = st.columns(3)
    c1.metric("Horas por día", f"{estudiante['horas_disponibles_dia']:g} h")
    c2.metric("Franja preferida", estudiante["franja_preferida"])
    c3.metric("Evaluaciones pendientes", len(pendientes))

    # Semáforo de Saturación Semanal ("Índice de Carga")
    if pendientes:
        diag_carga = reajustar_calendario(
            evaluaciones,
            (date.today() - timedelta(days=1)).isoformat(),
            float(estudiante["horas_disponibles_dia"]),
        )
        h_pend = float(diag_carga["horas_pendientes"])
        h_disp = float(diag_carga["horas_disponibles"])
        indice_carga = (h_pend / h_disp * 100.0) if h_disp > 0 else 100.0

        if indice_carga > 100.0:
            nivel_carga = "Alerta de saturación"
            mensaje_carga = (
                f"Necesitas {h_pend:g} h y dispones de {h_disp:g} h en tu ventana actual "
                f"({indice_carga:.0f} % de capacidad). Te conviene activar el Modo Rescate."
            )
            saturado = True
        elif diag_carga["requiere_modo_rescate"]:
            nivel_carga = "Entregas muy juntas"
            mensaje_carga = (
                f"{diag_carga['alerta']} (Carga global: {indice_carga:.0f} %, "
                f"{h_pend:g} h necesarias de {h_disp:g} h disponibles)."
            )
            saturado = True
        elif indice_carga >= 70.0:
            nivel_carga = "Semana exigente"
            mensaje_carga = (
                f"Tu carga está en {indice_carga:.0f} % ({h_pend:g} h necesarias de {h_disp:g} h disponibles). "
                "Mantener tus bloques diarios te permitirá llegar a tiempo."
            )
            saturado = False
        else:
            nivel_carga = "Semana equilibrada"
            mensaje_carga = (
                f"Tu carga está en {indice_carga:.0f} % ({h_pend:g} h necesarias de {h_disp:g} h disponibles). "
                "Tienes margen suficiente para avanzar sin prisas."
            )
            saturado = False

        with st.container(border=True):
            col_info, col_cta = st.columns([3, 1]) if saturado else (st.container(), None)
            with col_info:
                st.markdown(f"**Índice de carga semanal · {nivel_carga}** ({indice_carga:.0f} %)")
                st.progress(min(1.0, max(0.0, indice_carga / 100.0)))
                st.caption(mensaje_carga)
            if saturado and col_cta is not None:
                with col_cta:
                    st.write("")
                    st.button(
                        "Ir al Modo Rescate",
                        on_click=ir_a,
                        args=("rescate",),
                        type="primary",
                        icon=":material/sos:",
                        key="perfil_a_rescate",
                        use_container_width=True,
                    )

    tab_evals, tab_gestion, tab_metodos = st.tabs(
        ["Tus evaluaciones", "Agregar y gestionar", "Cómo estudiar"]
    )

    with tab_evals:
        if not evaluaciones:
            st.info(
                "Aún no tienes evaluaciones. Abre la pestaña «Agregar y gestionar» para cargar la primera."
            )
        else:
            def estado_y_clase(e: dict[str, Any]) -> tuple[str, str]:
                if e["completada"]:
                    return "Completada", "kronova-pill-completada"
                if e["fecha_entrega"] > hoy:
                    return "Pendiente", "kronova-pill-pendiente"
                return "Vencida", "kronova-pill-vencida"

            filas_html = []
            for e in evaluaciones:
                et_estado, cls_estado = estado_y_clase(e)
                restantes = max(0.0, float(e["horas_estimadas"]) - float(e["horas_completadas"]))
                nota_txt = f"{e['calificacion']:.2f} / 20" if e.get("calificacion") is not None else "—"
                rest_txt = "0 h" if e["completada"] else f"<strong>{restantes:g} h</strong>"
                filas_html.append(
                    "<tr>"
                    f"<td><strong>{html.escape(e['materia'])}</strong></td>"
                    f"<td>{html.escape(e['tipo'])}</td>"
                    f"<td>{html.escape(fecha_corta(e['fecha_entrega']))}</td>"
                    f"<td>{e['porcentaje']:g} %</td>"
                    f"<td>{e['dificultad']} / 5</td>"
                    f"<td>{e['horas_completadas']:g} / {e['horas_estimadas']:g} h</td>"
                    f"<td>{rest_txt}</td>"
                    f"<td>{nota_txt}</td>"
                    f"<td><span class='kronova-pill {cls_estado}'>{et_estado}</span></td>"
                    "</tr>"
                )
            st.markdown(
                "<div class='kronova-tabla-wrap'><table class='kronova-tabla'>"
                "<thead><tr><th>Materia</th><th>Tipo</th><th>Entrega</th><th>Valor</th>"
                "<th>Dificultad</th><th>Avance</th><th>Restan</th><th>Nota</th><th>Estado</th></tr></thead>"
                f"<tbody>{''.join(filas_html)}</tbody></table></div>",
                unsafe_allow_html=True,
            )

            with st.container(border=True):
                st.markdown("**Progreso visual por evaluación**")
                for ev in evaluaciones:
                    estimadas = max(float(ev["horas_estimadas"]), 0.01)
                    completadas = max(float(ev["horas_completadas"]), 0.0)
                    ratio = 1.0 if ev["completada"] else min(1.0, completadas / estimadas)
                    pct = int(round(ratio * 100))
                    st.caption(
                        f"{ev['materia']} · {ev['tipo']} — "
                        f"{completadas:g} / {ev['horas_estimadas']:g} h ({pct} %)"
                    )
                    st.progress(ratio)

            calificadas = [e for e in evaluaciones if e.get("calificacion") is not None]
            if calificadas:
                st.subheader("Promedio ponderado acumulado por materia")
                por_materia: dict[str, list[dict[str, Any]]] = {}
                for ev in calificadas:
                    por_materia.setdefault(ev["materia"], []).append(ev)

                resumen_materias = []
                for nombre_mat, lista in por_materia.items():
                    peso_total = sum(float(ev["porcentaje"]) for ev in lista)
                    if peso_total <= 0:
                        continue
                    promedio = sum(float(ev["calificacion"]) * float(ev["porcentaje"]) for ev in lista) / peso_total
                    acumulado = sum(float(ev["calificacion"]) * (float(ev["porcentaje"]) / 100.0) for ev in lista)
                    resumen_materias.append((nombre_mat, promedio, peso_total, acumulado))

                for inicio in range(0, len(resumen_materias), 3):
                    fila = resumen_materias[inicio : inicio + 3]
                    cols = st.columns(len(fila))
                    for col, (nombre_mat, promedio, peso_total, acumulado) in zip(cols, fila):
                        col.metric(
                            nombre_mat,
                            f"{promedio:.2f} / 20",
                            help=(
                                f"Evaluado: {peso_total:g} % de la materia · "
                                f"Puntos acumulados: {acumulado:.2f} / 20"
                            ),
                        )
                st.caption(
                    "El promedio ponderado se calcula únicamente sobre el porcentaje ya calificado de cada materia."
                )

    with tab_gestion:
        materias_existentes = [m["nombre"] for m in obtener_materias(estudiante["id"])]
        with st.expander("Agregar una evaluación", expanded=not evaluaciones):
            with st.form("form_evaluacion", clear_on_submit=True, enter_to_submit=False):
                if materias_existentes:
                    cm1, cm2 = st.columns(2)
                    mat_sel = cm1.selectbox(
                        "Materia existente",
                        ["Otra materia (escribir nueva)"] + materias_existentes,
                        key="eval_materia_sel",
                    )
                    mat_nueva = cm2.text_input(
                        "O escribe una materia nueva",
                        placeholder="Ej. Álgebra Lineal",
                        key="eval_materia",
                    )
                else:
                    mat_sel = "Otra materia (escribir nueva)"
                    mat_nueva = st.text_input("Materia", placeholder="Ej. Cálculo II", key="eval_materia")
                c1, c2 = st.columns(2)
                tipo = c1.selectbox("Tipo", TIPOS, key="eval_tipo")
                entrega = c2.date_input(
                    "Fecha de entrega", value=date.today() + timedelta(days=7),
                    min_value=date.today(), key="eval_fecha",
                )
                c3, c4 = st.columns(2)
                porcentaje = c3.number_input("Valor en la nota (%)", 1.0, 100.0, 10.0, 1.0, key="eval_porcentaje")
                horas_estimadas = c4.number_input("Horas que necesitas", 0.5, 200.0, 4.0, 0.5, key="eval_horas")
                c5, c6 = st.columns(2)
                dificultad = c5.number_input("Dificultad (1 a 5)", 1, 5, 3, 1, key="eval_dificultad")
                prioridad = c6.number_input("Importancia de la materia (1 a 5)", 1, 5, 3, 1, key="eval_prioridad")
                descripcion = st.text_input("Descripción (opcional)", key="eval_descripcion")
                guardar = st.form_submit_button("Guardar evaluación", type="primary")
            if guardar:
                materia_final = mat_nueva.strip() or (
                    mat_sel if mat_sel != "Otra materia (escribir nueva)" else ""
                )
                if not materia_final:
                    st.info("Elige una materia existente o escribe el nombre de una nueva para guardar.")
                else:
                    guardar_evaluacion(
                        estudiante["id"],
                        {
                            "materia": materia_final,
                            "tipo": tipo,
                            "descripcion": descripcion.strip() or f"{tipo} de {materia_final}",
                            "fecha_entrega": entrega.isoformat(),
                            "porcentaje": porcentaje,
                            "dificultad": int(dificultad),
                            "horas_estimadas": horas_estimadas,
                            "prioridad_materia": int(prioridad),
                        },
                    )
                    st.session_state.pop("plan_reajustado", None)
                    avisar("Evaluación guardada. Tu calendario ya la incluye.")
                    st.rerun()

        if evaluaciones:
            with st.expander("Gestionar una evaluación (editar, calificar o eliminar)", expanded=True):
                _fragmento_gestionar_evaluacion(estudiante["id"], evaluaciones)

        with st.expander("Ajustar mi disponibilidad", expanded=False):
            with st.form("form_disponibilidad", enter_to_submit=False):
                col_h, col_f = st.columns(2)
                nuevas_horas = col_h.number_input(
                    "Horas disponibles por día",
                    min_value=0.5,
                    max_value=16.0,
                    value=float(estudiante["horas_disponibles_dia"]),
                    step=0.5,
                    key="disp_horas",
                )
                indice_franja = (
                    FRANJAS.index(estudiante["franja_preferida"])
                    if estudiante["franja_preferida"] in FRANJAS
                    else 0
                )
                nueva_franja = col_f.selectbox(
                    "Franja horaria preferida",
                    FRANJAS,
                    index=indice_franja,
                    key="disp_franja",
                )
                guardar_disp = st.form_submit_button(
                    "Guardar disponibilidad", type="primary", icon=":material/schedule:"
                )
            if guardar_disp:
                actualizar_disponibilidad_estudiante(
                    estudiante["id"], float(nuevas_horas), nueva_franja
                )
                st.session_state["estudiante"]["horas_disponibles_dia"] = float(nuevas_horas)
                st.session_state["estudiante"]["franja_preferida"] = nueva_franja
                st.session_state.pop("cal_horas", None)
                st.session_state.pop("plan_reajustado", None)
                avisar("Disponibilidad actualizada. Tu calendario ya se adaptó a tu nuevo horario.")
                st.rerun()

        with st.expander("Gestionar mi cuenta", expanded=False):
            if bool(estudiante.get("es_demo")):
                st.info(
                    "Esta es una cuenta de demostración precargada de Kronova y está protegida contra eliminación."
                )
            else:
                st.caption(
                    "Esta acción eliminará permanentemente tu cuenta junto con tus materias, evaluaciones "
                    "y sesiones registradas. No se puede deshacer."
                )
                clave_confirmacion = st.text_input(
                    "Confirma tu contraseña actual",
                    type="password",
                    key="del_cuenta_clave",
                )
                confirmar_cuenta = st.checkbox(
                    "Confirmo que quiero eliminar mi cuenta y todos mis datos",
                    key="confirm_del_cuenta",
                )
                if st.button(
                    "Eliminar mi cuenta",
                    key="btn_eliminar_cuenta",
                    icon=":material/person_remove:",
                    disabled=not confirmar_cuenta,
                ):
                    est_verificado, _ = auth.iniciar_sesion(estudiante["correo"], clave_confirmacion)
                    if est_verificado is None:
                        st.info("La contraseña no coincide. Escribe tu contraseña actual para confirmar.")
                    elif eliminar_estudiante(estudiante["id"]):
                        for clave in auth.CLAVES_SESION:
                            st.session_state.pop(clave, None)
                        st.session_state.pop("mostrar_tutorial", None)
                        st.session_state.pop("tutorial_cerrado", None)
                        st.session_state.pop("cal_horas", None)
                        avisar("Tu cuenta fue eliminada correctamente.")
                        st.rerun()
                    else:
                        st.info("Esta cuenta está protegida y no puede eliminarse.")

    with tab_metodos:
        if not evaluaciones:
            st.info("Agrega tu primera evaluación para ver recomendaciones personalizadas de estudio.")
        else:
            _fragmento_como_estudiar(evaluaciones)


# --------------------------------------------------------------------------- calendario y reajuste
HORA_INICIO_FRANJA = {"Mañana": 8, "Tarde": 14, "Noche": 19}


def _escapar_ics(texto: str) -> str:
    """Escapa caracteres especiales según RFC 5545 para archivos .ics."""
    return (
        texto.replace("\\", "\\\\")
        .replace(";", r"\;")
        .replace(",", r"\,")
        .replace("\n", r"\n")
    )


def generar_calendario_ics(
    calendario: list[dict[str, Any]],
    franja_preferida: str,
    nombre_estudiante: str,
) -> str:
    """Convierte los bloques del calendario de Kronova en un archivo .ics importable."""
    hora_base = HORA_INICIO_FRANJA.get(franja_preferida, 8)
    ahora_utc = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lineas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Kronova//Planificador de Estudio//ES",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:Kronova - {_escapar_ics(nombre_estudiante)}",
    ]

    cursor_por_dia: dict[str, datetime] = {}
    for idx, bloque in enumerate(calendario, start=1):
        fecha_iso = bloque["fecha"]
        if fecha_iso not in cursor_por_dia:
            d = date.fromisoformat(fecha_iso)
            cursor_por_dia[fecha_iso] = datetime(d.year, d.month, d.day, hora_base, 0)

        inicio_dt = cursor_por_dia[fecha_iso]
        duracion_min = max(15, int(round(float(bloque["horas_asignadas"]) * 60)))
        fin_dt = inicio_dt + timedelta(minutes=duracion_min)
        cursor_por_dia[fecha_iso] = fin_dt + timedelta(minutes=15)

        m = bloque["metodo"]
        modalidad = MODALIDADES.get(m["modalidad"], m["modalidad"])
        resumen = f"Estudiar {bloque['materia']} ({bloque['horas_asignadas']:g} h)"
        descripcion = (
            f"Modalidad: {modalidad}\n"
            f"Técnica: {m['tecnica']}\n"
            f"Método: {m['metodo']}\n"
            f"Motivo: {m['motivo']}"
        )
        lineas.extend(
            [
                "BEGIN:VEVENT",
                f"UID:kronova-{fecha_iso}-{bloque['evaluacion_id']}-{idx}@kronova.local",
                f"DTSTAMP:{ahora_utc}",
                f"DTSTART:{inicio_dt.strftime('%Y%m%dT%H%M%S')}",
                f"DTEND:{fin_dt.strftime('%Y%m%dT%H%M%S')}",
                f"SUMMARY:{_escapar_ics(resumen)}",
                f"DESCRIPTION:{_escapar_ics(descripcion)}",
                "END:VEVENT",
            ]
        )

    lineas.append("END:VCALENDAR")
    return "\r\n".join(lineas) + "\r\n"


def generar_calendario_csv(calendario: list[dict[str, Any]]) -> bytes:
    """Exporta los bloques del calendario en CSV UTF-8 con BOM para abrir directo en Excel."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["Fecha", "Materia", "Horas asignadas", "Prioridad", "Modalidad", "Técnica", "Método", "Estado"]
    )
    for b in calendario:
        m = b["metodo"]
        writer.writerow(
            [
                b["fecha"],
                b["materia"],
                f"{b['horas_asignadas']:g}",
                f"{b['prioridad']:g}",
                MODALIDADES.get(m["modalidad"], m["modalidad"]),
                m["tecnica"],
                m["metodo"],
                b["estado"],
            ]
        )
    return buffer.getvalue().encode("utf-8-sig")


def generar_reporte_semanal_html(
    estudiante: dict[str, Any],
    evaluaciones: list[dict[str, Any]],
    calendario: list[dict[str, Any]],
    resultado: dict[str, Any],
) -> bytes:
    """Genera un reporte semanal ejecutable en navegador e imprimible a PDF con logo Kronova."""
    ruta_svg = theme.ruta_logo("logotipo", "claro")
    logo_html = "<h1 style='margin:0;color:#25285F;'>Kronova</h1>"
    if ruta_svg.exists():
        b64 = base64.b64encode(ruta_svg.read_bytes()).decode("ascii")
        logo_html = f'<img src="data:image/svg+xml;base64,{b64}" alt="Kronova" style="height:40px;">'

    filas_eval = []
    for e in evaluaciones:
        rec = recomendar_metodo(e["materia"], e["dificultad"], e["tipo"])
        nota_txt = f"{e['calificacion']:.2f} / 20" if e.get("calificacion") is not None else "—"
        estado_txt = "Completada" if e["completada"] else "Pendiente"
        filas_eval.append(
            f"<tr>"
            f"<td><strong>{html.escape(e['materia'])}</strong></td>"
            f"<td>{html.escape(e['tipo'])}</td>"
            f"<td>{html.escape(fecha_corta(e['fecha_entrega']))}</td>"
            f"<td>{e['porcentaje']:g} %</td>"
            f"<td>{e['horas_completadas']:g} / {e['horas_estimadas']:g} h</td>"
            f"<td>{nota_txt}</td>"
            f"<td>{estado_txt}</td>"
            f"<td>{html.escape(rec['tecnica'])}</td>"
            f"</tr>"
        )

    filas_plan = []
    for b in calendario:
        m = b["metodo"]
        mod = MODALIDADES.get(m["modalidad"], m["modalidad"])
        filas_plan.append(
            f"<tr>"
            f"<td>{html.escape(fecha_legible(b['fecha']))}</td>"
            f"<td><strong>{html.escape(b['materia'])}</strong></td>"
            f"<td>{b['horas_asignadas']:g} h</td>"
            f"<td>{html.escape(mod)}</td>"
            f"<td>{html.escape(m['tecnica'])}</td>"
            f"</tr>"
        )

    h_pend = float(resultado.get("horas_pendientes", 0.0))
    h_disp = float(resultado.get("horas_disponibles", 0.0))
    carga_pct = (h_pend / h_disp * 100.0) if h_disp > 0 else 100.0
    hoy_txt = fecha_corta(date.today().isoformat())

    documento = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Reporte semanal · Kronova · {html.escape(estudiante['nombre'])}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
  body {{ font-family:'IBM Plex Sans',sans-serif; background:#F6F7FC; color:#1E2150; margin:0; padding:32px; }}
  .hoja {{ max-width:920px; margin:0 auto; background:#FFFFFF; border:1px solid #DCDDF2; border-radius:16px; padding:36px 40px; }}
  .cabecera {{ display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid #DCDDF2; padding-bottom:18px; margin-bottom:24px; }}
  .meta {{ text-align:right; font-size:13px; color:#3F5B9B; }}
  h2 {{ font-family:'Bricolage Grotesque',sans-serif; color:#25285F; font-size:18px; margin:26px 0 12px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:24px; }}
  .kpi {{ background:#F6F7FC; border:1px solid #DCDDF2; border-radius:12px; padding:14px 16px; }}
  .kpi-label {{ font-size:12px; color:#3F5B9B; margin-bottom:4px; }}
  .kpi-val {{ font-family:'Bricolage Grotesque',sans-serif; font-size:22px; font-weight:800; color:#25285F; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th {{ background:#F6F7FC; color:#25285F; text-align:left; padding:10px; border-bottom:2px solid #DCDDF2; }}
  td {{ padding:9px 10px; border-bottom:1px solid #DCDDF2; }}
  .pie {{ margin-top:28px; padding-top:14px; border-top:1px solid #DCDDF2; font-size:12px; color:#3F5B9B; display:flex; justify-content:space-between; }}
  @media print {{ body {{ background:#FFFFFF; padding:0; }} .hoja {{ border:none; border-radius:0; padding:16px; }} }}
</style>
</head>
<body>
  <div class="hoja">
    <div class="cabecera">
      <div>{logo_html}</div>
      <div class="meta">
        <div><strong>Reporte semanal de estudio</strong></div>
        <div>{html.escape(estudiante['nombre'])} · {html.escape(estudiante['carrera'])}</div>
        <div>Generado el {hoy_txt}</div>
      </div>
    </div>
    <div class="kpis">
      <div class="kpi"><div class="kpi-label">Disponibilidad diaria</div><div class="kpi-val">{estudiante['horas_disponibles_dia']:g} h</div></div>
      <div class="kpi"><div class="kpi-label">Franja preferida</div><div class="kpi-val">{html.escape(estudiante['franja_preferida'])}</div></div>
      <div class="kpi"><div class="kpi-label">Horas por cubrir</div><div class="kpi-val">{h_pend:g} h</div></div>
      <div class="kpi"><div class="kpi-label">Índice de carga</div><div class="kpi-val">{carga_pct:.0f} %</div></div>
    </div>
    <h2>Evaluaciones y método recomendado</h2>
    <table>
      <thead><tr><th>Materia</th><th>Tipo</th><th>Entrega</th><th>Valor</th><th>Avance</th><th>Nota</th><th>Estado</th><th>Técnica sugerida</th></tr></thead>
      <tbody>{''.join(filas_eval)}</tbody>
    </table>
    <h2>Plan de estudio sugerido</h2>
    <table>
      <thead><tr><th>Día</th><th>Materia</th><th>Bloque</th><th>Modalidad</th><th>Técnica</th></tr></thead>
      <tbody>{''.join(filas_plan)}</tbody>
    </table>
    <div class="pie">
      <span>Kronova · Planificador de estudio con análisis de rendimiento</span>
      <span>Tip: presiona Ctrl+P para guardar este reporte como PDF.</span>
    </div>
  </div>
</body>
</html>
"""
    return documento.encode("utf-8")


def mostrar_plan(calendario: list[dict[str, Any]]) -> None:
    """Agrupa y renderiza los bloques de estudio diarios del calendario generado.

    Qué hace:
        Organiza la lista de bloques por fecha, muestra directamente los primeros `DIAS_VISIBLES`
        días en tarjetas con borde y agrupa los días restantes dentro de un `st.expander`.

    Dónde se usa en el código:
        - `vista_calendario()`: para desplegar el cronograma resultante de `generar_calendario()`
          o `reajustar_calendario()` cuando existen horas planificadas.
    """
    por_dia: dict[str, list[dict[str, Any]]] = {}
    for bloque in calendario:
        por_dia.setdefault(bloque["fecha"], []).append(bloque)
    dias = sorted(por_dia)
    hoy = date.today().isoformat()

    def tarjeta_dia(fecha: str) -> None:
        """Dibuja la tarjeta individual de un día con sus bloques de materia, horas y método."""
        bloques = por_dia[fecha]
        with st.container(border=True):
            etiqueta = fecha_legible(fecha) + (" · Hoy" if fecha == hoy else "")
            st.markdown(f"**{etiqueta}** · {sum(b['horas_asignadas'] for b in bloques):g} h")
            for b in bloques:
                m = b["metodo"]
                st.markdown(f"{b['materia']} · {b['horas_asignadas']:g} h")
                st.caption(f"{MODALIDADES.get(m['modalidad'], m['modalidad'])} · {m['tecnica']} · {m['metodo']}")

    for fecha in dias[:DIAS_VISIBLES]:
        tarjeta_dia(fecha)
    if len(dias) > DIAS_VISIBLES:
        with st.expander(f"Ver {len(dias) - DIAS_VISIBLES} días más"):
            for fecha in dias[DIAS_VISIBLES:]:
                tarjeta_dia(fecha)


def vista_calendario(
    estudiante: dict[str, Any],
    evaluaciones: list[dict[str, Any]] | None = None,
) -> None:
    """Renderiza la vista del planificador de estudio, reajuste y registro de sesiones.

    Qué hace:
        Permite configurar fecha de inicio y horas diarias, calcula y muestra el calendario de estudio
        (`reajustar_calendario`), alerta si el tiempo es insuficiente sugiriendo el Modo Rescate,
        permite recalcular el plan ante días incumplidos y ofrece un formulario para registrar sesiones
        reales de estudio (`registrar_sesion` y `actualizar_horas_completadas`).

    Dónde se usa en el código:
        - Diccionario `VISTAS["calendario"]`, invocado desde `main()` cuando la sección activa es `"calendario"`.
    """
    st.title("Calendario")
    if evaluaciones is None:
        evaluaciones = obtener_evaluaciones(estudiante["id"])
    if not evaluaciones:
        st.info("Aún no tienes evaluaciones. Agrega la primera para armar tu calendario.")
        st.button("Agregar evaluación", on_click=ir_a, args=("perfil",), type="primary")
        return

    c1, c2 = st.columns(2)
    inicio = c1.date_input("Empezar a estudiar el", value=date.today(), key="cal_inicio")
    horas_dia = c2.number_input(
        "Horas por día", 0.5, 16.0, float(estudiante["horas_disponibles_dia"]), 0.5, key="cal_horas"
    )

    reajuste = st.session_state.get("plan_reajustado")
    if reajuste and reajuste["est_id"] != estudiante["id"]:
        reajuste = None

    if reajuste:
        resultado = reajuste["resultado"]
        calendario = resultado["calendario"]
        st.info(
            f"El {fecha_legible(reajuste['fecha']).lower()} no pudiste estudiar. "
            "Ya movimos tus horas a los próximos días."
        )
    else:
        # Reajustar desde el día anterior al inicio genera el calendario desde `inicio`
        # y calcula además horas pendientes, disponibilidad y alertas en una sola pasada.
        resultado = reajustar_calendario(evaluaciones, (inicio - timedelta(days=1)).isoformat(), horas_dia)
        calendario = resultado["calendario"]

    m1, m2, m3 = st.columns(3)
    m1.metric("Horas por cubrir", f"{resultado['horas_pendientes']:g} h")
    m2.metric("Horas disponibles", f"{resultado['horas_disponibles']:g} h")
    m3.metric("Días con estudio", len({b["fecha"] for b in calendario}))

    if resultado["requiere_modo_rescate"]:
        if resultado["horas_pendientes"] > resultado["horas_disponibles"]:
            st.info(
                f"Faltan {resultado['horas_pendientes']:g} h y solo tienes "
                f"{resultado['horas_disponibles']:g}. Te sugerimos activar el Modo Rescate."
            )
        else:
            st.info(resultado["alerta"])
        st.button("Ir al Modo Rescate", on_click=ir_a, args=("rescate",), key="cal_a_rescate")

    if calendario:
        hoy_iso = date.today().isoformat()
        fecha_foco = hoy_iso if any(b["fecha"] == hoy_iso for b in calendario) else calendario[0]["fecha"]
        bloques_foco = [b for b in calendario if b["fecha"] == fecha_foco]
        titulo_foco = (
            "Tu plan de hoy" if fecha_foco == hoy_iso else f"Tu próximo día de estudio · {fecha_legible(fecha_foco)}"
        )
        with st.container(border=True):
            total_foco = sum(float(b["horas_asignadas"]) for b in bloques_foco)
            st.markdown(f"**{titulo_foco}** · {total_foco:g} h")
            for idx_b, b in enumerate(bloques_foco):
                col_txt, col_btn = st.columns([3, 1.3])
                m = b["metodo"]
                with col_txt:
                    st.markdown(f"{b['materia']} · **{b['horas_asignadas']:g} h**")
                    st.caption(f"{MODALIDADES.get(m['modalidad'], m['modalidad'])} · {m['tecnica']}")
                with col_btn:
                    if st.button(
                        "Marcar estudiado",
                        key=f"quick_ses_{fecha_foco}_{b['evaluacion_id']}_{idx_b}",
                        icon=":material/check_circle:",
                        use_container_width=True,
                    ):
                        registrar_sesion(
                            estudiante["id"],
                            {
                                "evaluacion_id": b["evaluacion_id"],
                                "fecha": min(fecha_foco, hoy_iso),
                                "franja_horaria": estudiante["franja_preferida"],
                                "duracion_horas": float(b["horas_asignadas"]),
                                "metodo_usado": m["modalidad"],
                                "eficiencia": 4,
                                "cumplida": 1,
                            },
                        )
                        actualizar_horas_completadas(b["evaluacion_id"], float(b["horas_asignadas"]))
                        st.session_state.pop("plan_reajustado", None)
                        avisar(f"Bloque de {b['materia']} ({b['horas_asignadas']:g} h) registrado.")
                        st.rerun()

        mostrar_plan(calendario)
        col_ics, col_csv, col_rep = st.columns(3)
        col_ics.download_button(
            "Calendario (.ics)",
            data=lambda c=calendario, f=estudiante["franja_preferida"], n=estudiante["nombre"]: generar_calendario_ics(
                c, f, n
            ),
            file_name="kronova_calendario.ics",
            mime="text/calendar",
            icon=":material/event_available:",
            on_click="ignore",
            use_container_width=True,
        )
        col_csv.download_button(
            "Horario (.csv)",
            data=lambda c=calendario: generar_calendario_csv(c),
            file_name="kronova_calendario.csv",
            mime="text/csv",
            icon=":material/table_view:",
            on_click="ignore",
            use_container_width=True,
        )
        col_rep.download_button(
            "Reporte (.html / PDF)",
            data=lambda est=estudiante, evs=evaluaciones, c=calendario, r=resultado: generar_reporte_semanal_html(
                est, evs, c, r
            ),
            file_name="kronova_reporte_semanal.html",
            mime="text/html",
            icon=":material/description:",
            on_click="ignore",
            use_container_width=True,
        )
    else:
        st.info("No hay horas por planificar: tus evaluaciones ya están cubiertas o no tienen fecha futura.")

    st.subheader("Reajustar mi plan")
    st.caption("¿Un día no salió como esperabas? Dinos cuál y recalculamos desde el día siguiente.")
    c1, c2 = st.columns([2, 1])
    fecha_incumplida = c1.date_input("Día que no pudiste estudiar", value=date.today(), key="cal_incumplido")
    c2.write("")
    if c2.button("Reajustar plan", type="primary", key="cal_reajustar", use_container_width=True):
        st.session_state["plan_reajustado"] = {
            "est_id": estudiante["id"],
            "fecha": fecha_incumplida.isoformat(),
            "resultado": reajustar_calendario(evaluaciones, fecha_incumplida.isoformat(), horas_dia),
        }
        st.rerun()
    if reajuste:
        st.button(
            "Volver al plan original", key="cal_restablecer",
            on_click=lambda: st.session_state.pop("plan_reajustado", None),
        )

    with st.expander("Registrar una sesión de estudio"):
        abiertas = [e for e in evaluaciones if not e["completada"]]
        if not abiertas:
            st.info("Todas tus evaluaciones están completadas.")
            return
        opciones = {f"{e['materia']} · {e['tipo']}": e for e in abiertas}
        elegida = st.selectbox("Evaluación", list(opciones), key="ses_eval")
        ev_ses = opciones[elegida]
        rec_ses = recomendar_metodo(ev_ses["materia"], ev_ses["dificultad"], ev_ses["tipo"])
        lista_modalidades = list(MODALIDADES)
        idx_mod = (
            lista_modalidades.index(rec_ses["modalidad"])
            if rec_ses["modalidad"] in lista_modalidades
            else lista_modalidades.index("mixed")
        )
        with st.form("form_sesion", clear_on_submit=True, enter_to_submit=False):
            c1, c2 = st.columns(2)
            fecha = c1.date_input("Día", value=date.today(), max_value=date.today(), key="ses_fecha")
            franja = c2.selectbox(
                "Franja", FRANJAS, index=FRANJAS.index(estudiante["franja_preferida"]), key="ses_franja"
            )
            c3, c4 = st.columns(2)
            duracion = c3.number_input("Horas estudiadas", 0.25, 12.0, 1.0, 0.25, key="ses_duracion")
            metodo = c4.selectbox(
                "Método usado", lista_modalidades, index=idx_mod,
                format_func=MODALIDADES.get, key=f"ses_metodo_{ev_ses['id']}",
            )
            eficiencia = st.number_input(
                "¿Qué tan bien rindió? (1 = poco, 5 = muchísimo)", 1, 5, 4, 1, key="ses_eficiencia"
            )
            guardar = st.form_submit_button("Registrar sesión", type="primary")
        if guardar:
            evaluacion = ev_ses
            registrar_sesion(
                estudiante["id"],
                {
                    "evaluacion_id": evaluacion["id"],
                    "fecha": fecha.isoformat(),
                    "franja_horaria": franja,
                    "duracion_horas": duracion,
                    "metodo_usado": metodo,
                    "eficiencia": int(eficiencia),
                    "cumplida": 1,
                },
            )
            actualizar_horas_completadas(evaluacion["id"], duracion)
            st.session_state.pop("plan_reajustado", None)
            avisar("Sesión registrada. Tu avance ya cuenta en el plan.")
            st.rerun()


# --------------------------------------------------------------------------- modo rescate
def tabla_rescate(items: list[dict[str, Any]]) -> pd.DataFrame:
    """Construye un DataFrame formateado con los resultados del algoritmo Modo Rescate.

    Qué hace:
        Transforma una lista de evaluaciones procesadas por `modo_rescate()` en un DataFrame de
        Pandas indexado por "Materia", incluyendo entrega, peso porcentual, horas asignadas,
        rendimiento (% por hora), estado traducido y técnica recomendada.

    Dónde se usa en el código:
        - `vista_rescate()`: se llama hasta dos veces para renderizar con `st.table()` tanto
          las evaluaciones priorizadas (`resultado["seleccionadas"]`) como las reducidas o
          descartadas (`resultado["descartadas_o_reducidas"]`).
    """
    etiquetas = {"cubierta": "Cubierta", "reducida": "Esfuerzo mínimo", "descartada": "Sin cubrir"}
    return pd.DataFrame(
        {
            "Materia": [i["materia"] for i in items],
            "Tipo": [i["tipo"] for i in items],
            "Entrega": [fecha_corta(i["fecha_entrega"]) for i in items],
            "Valor": [f"{i['porcentaje']:g} %" for i in items],
            "Horas": [f"{i['horas_asignadas']:g} h" for i in items],
            "Rinde": [f"{i['porcentaje_por_hora']:g} % por h" for i in items],
            "Estado": [etiquetas[i["estado"]] for i in items],
            "Cómo estudiarla": [f"{i['metodo']['tecnica']} · {i['metodo']['metodo']}" for i in items],
        }
    ).set_index("Materia")


@st.fragment
def _fragmento_modo_rescate(
    candidatas: list[dict[str, Any]],
    capacidad: float,
    en_juego: float,
) -> None:
    """Fragmento aislado para ajustar horas en Modo Rescate sin recargar toda la app."""
    horas = st.number_input(
        "Horas que realmente tienes",
        min_value=0.0,
        max_value=1000.0,
        value=min(1000.0, round(capacidad * 2) / 2),
        step=0.5,
        key="rescate_horas",
    )

    resultado = modo_rescate(candidatas, horas)
    m1, m2, m3 = st.columns(3)
    m1.metric("Nota asegurada", f"{resultado['porcentaje_cubierto']:g} %", help=f"De {en_juego:g} % en juego")
    m2.metric("Horas usadas", f"{resultado['horas_usadas']:g} / {resultado['horas_disponibles']:g} h")
    m3.metric("Evaluaciones cubiertas", f"{len(resultado['seleccionadas'])} de {len(candidatas)}")

    st.info(
        f"Con {resultado['horas_disponibles']:g} h, cubres {resultado['porcentaje_cubierto']:g} % "
        f"de los {en_juego:g} % que tienes en juego. {resultado['recomendacion']}"
    )
    if resultado["seleccionadas"]:
        st.subheader("Prioriza")
        st.table(tabla_rescate(resultado["seleccionadas"]))
    if resultado["descartadas_o_reducidas"]:
        st.subheader("Con esfuerzo mínimo o sin cubrir")
        st.table(tabla_rescate(resultado["descartadas_o_reducidas"]))


def vista_rescate(
    estudiante: dict[str, Any],
    evaluaciones: list[dict[str, Any]] | None = None,
) -> None:
    """Renderiza la interfaz de priorización de emergencia (Modo Rescate).

    Qué hace:
        Filtra las evaluaciones vigentes (`filtrar_evaluaciones_vigentes`), estima la capacidad de
        horas hasta la última entrega, permite al usuario ajustar sus horas reales disponibles y
        ejecuta `modo_rescate()` para maximizar el porcentaje de nota asegurado, mostrando los
        resultados mediante `tabla_rescate()`.

    Dónde se usa en el código:
        - Diccionario `VISTAS["rescate"]`, invocado desde `main()` cuando la sección activa es `"rescate"`.
    """
    st.title("Modo Rescate")
    st.caption("Cuando el tiempo no alcanza, te mostramos qué priorizar para asegurar la mayor parte de tu nota.")

    if evaluaciones is None:
        evaluaciones = obtener_evaluaciones(estudiante["id"])
    hoy = date.today()
    vigentes = filtrar_evaluaciones_vigentes(evaluaciones, hoy)
    if not vigentes:
        st.info("Aún no tienes evaluaciones pendientes. Agrega una para usar el Modo Rescate.")
        st.button("Agregar evaluación", on_click=ir_a, args=("perfil",), type="primary")
        return

    ids = {ev.id for ev, _ in vigentes}
    candidatas = [e for e in evaluaciones if e["id"] in ids]
    horas_pendientes = sum(ev.horas_restantes for ev, _ in vigentes)
    dias = (max(entrega for _, entrega in vigentes) - hoy).days
    capacidad = float(estudiante["horas_disponibles_dia"]) * max(0, dias)
    en_juego = sum(e["porcentaje"] for e in candidatas)

    st.markdown(
        f"Te faltan **{horas_pendientes:g} h** de estudio y, a tu ritmo, llegas a **{capacidad:g} h** "
        "hasta tu última entrega."
    )
    _fragmento_modo_rescate(candidatas, capacidad, en_juego)


# --------------------------------------------------------------------------- panel de análisis
@st.fragment
def _fragmento_simulador(horas_disponibles_dia: float) -> None:
    """Fragmento aislado para el simulador «¿Qué pasa si...?» sin re-renderizar las demás pestañas."""
    df = datos_historicos()
    st.subheader("Simulador «¿Qué pasa si...?»")
    st.caption(
        "Ajusta tus hábitos y consulta el rango de nota real obtenido por estudiantes similares "
        "en los 20.000 registros (cálculo estadístico por promedios y percentiles, sin caja negra)."
    )
    s1, s2 = st.columns(2)
    horas_def = min(8.0, max(0.5, float(horas_disponibles_dia)))
    sim_horas = s1.slider("Horas de estudio al día", 0.5, 8.0, horas_def, 0.5, key="sim_horas")
    sim_asist = s2.slider("Asistencia a clases (%)", 40, 100, 85, 5, key="sim_asist")
    s3, s4 = st.columns(2)
    sim_sueno = s3.slider("Horas de sueño", 4.0, 10.0, 7.0, 0.5, key="sim_sueno")
    sim_metodo = s4.selectbox(
        "Método de estudio",
        list(MODALIDADES),
        index=list(MODALIDADES).index("mixed"),
        format_func=MODALIDADES.get,
        key="sim_metodo",
    )

    sim = analytics.simular_escenario_academico(
        df, sim_horas, float(sim_asist), sim_sueno, sim_metodo
    )
    k1, k2 = st.columns(2)
    k1.metric("Nota esperada", f"{sim['nota_esperada']:.1f} / 100")
    k2.metric("Rango real (P25–P75)", f"{sim['p25']:.1f} – {sim['p75']:.1f}")
    k3, k4 = st.columns(2)
    k3.metric("Vs. promedio global", f"{sim['delta_global']:+.1f} pts")
    k4.metric("Vs. autoestudio", f"{sim['delta_vs_autoestudio']:+.1f} pts")
    st.caption(
        f"Calculado sobre {sim['n_similares']:,} estudiantes reales con hábitos similares "
        f"(promedio global del dataset: {sim['promedio_global']:.1f}).".replace(",", ".")
    )


def vista_analisis(
    estudiante: dict[str, Any],
    evaluaciones: list[dict[str, Any]] | None = None,
) -> None:
    """Renderiza el panel analítico con datos históricos globales y métricas personales.

    Qué hace:
        Organiza siete pestañas ("Simulador y benchmark", "Resumen", "Por curso", "Horas y asistencia",
        "Métodos y dificultad", "Rangos" y "Tu eficiencia"). Combina el dataset histórico cacheado
        (`datos_historicos()`) con las sesiones individuales del estudiante (`obtener_sesiones_df()`)
        usando imágenes PNG cacheadas y `@st.fragment` en el simulador para máxima fluidez.

    Dónde se usa en el código:
        - Diccionario `VISTAS["analisis"]`, invocado desde `main()` cuando la sección activa es `"analisis"`.
    """
    _ = evaluaciones
    st.title("Panel de análisis")
    st.caption("Qué influye en el rendimiento, según datos de 20.000 estudiantes, y cuándo rindes más tú.")

    try:
        df: pd.DataFrame | None = datos_historicos()
    except FileNotFoundError:
        df = None

    tablas = tablas_analisis_cache() if df is not None else None
    oscuro = theme.tema_actual() == "oscuro"

    tabs = st.tabs(
        [
            "Simulador y benchmark",
            "Resumen",
            "Por curso",
            "Horas y asistencia",
            "Métodos y dificultad",
            "Rangos",
            "Tu eficiencia",
        ]
    )
    sin_datos = "Aún no hay datos históricos. Genera data/clean_data.csv con limpiar_dataset() para ver este análisis."

    with tabs[0]:
        if df is None:
            st.info(sin_datos)
        else:
            bench = benchmark_estudiante_cache(float(estudiante["horas_disponibles_dia"]))
            with st.container(border=True):
                st.subheader("Tu perfil frente al Top 20 % de 20.000 estudiantes")
                st.markdown(
                    f"Con **{estudiante['horas_disponibles_dia']:g} h/día**, estudias más que el "
                    f"**{bench['percentil_horas']:.0f} %** de los estudiantes registrados. "
                    f"El **Top 20 %** (notas desde **{bench['corte_top20']:.1f}**) promedia "
                    f"**{bench['horas_top20']:.1f} h/día**, **{bench['asistencia_top20']:.0f} %** de asistencia "
                    f"y usa con mayor frecuencia **{bench['metodo_top20']}**."
                )
                st.caption(
                    f"En exámenes difíciles, pasar de Autoestudio a Mixto eleva el promedio histórico en "
                    f"{bench['ganancia_mixed_dificil']:+.1f} puntos (y con Coaching en "
                    f"{bench['ganancia_coaching_dificil']:+.1f} puntos)."
                )
                b1, b2, b3 = st.columns(3)
                b1.metric("Tu percentil de horas", f"Top {max(1, int(round(100 - bench['percentil_horas'])))} %")
                b2.metric("Horas promedio Top 20 %", f"{bench['horas_top20']:.1f} h / día")
                b3.metric("Ganancia método Mixto (difícil)", f"{bench['ganancia_mixed_dificil']:+.1f} pts")

            _fragmento_simulador(float(estudiante["horas_disponibles_dia"]))

    with tabs[1]:
        if df is None or tablas is None:
            st.info(sin_datos)
        else:
            try:
                r = resumen_historico_cache()
            except Exception as exc:  # noqa: BLE001
                r = None
                st.info("No pudimos calcular el resumen por ahora.")
                st.caption(f"Detalle técnico: {exc}")
            if r:
                metodo_top = str(r.get("mejor_metodo", "—"))
                curso_dif = str(r.get("curso_mas_dificil", "—"))
                c1, c2, c3 = st.columns(3)
                c1.metric("Registros analizados", f"{r.get('total_registros', len(df)):,}".replace(",", "."))
                c2.metric("Nota promedio", f"{r.get('nota_promedio', 0):.1f} / 100")
                c3.metric(
                    "Método con mejor nota",
                    analytics.ETIQUETAS_METODO.get(metodo_top, metodo_top),
                    help=MODALIDADES.get(metodo_top, metodo_top),
                )
                c4, c5, c6 = st.columns(3)
                curso_nombre = CURSOS_LEGIBLES.get(curso_dif.lower(), curso_dif)
                curso_corto = curso_nombre.split(" (")[0] if len(curso_nombre) > 14 else curso_nombre
                c4.metric(
                    "Carrera con menor promedio",
                    curso_corto,
                    help=curso_nombre,
                )
                c5.metric("Horas de estudio y nota", f"{r.get('corr_horas_nota', 0):.2f}", help="Correlación (0 a 1)")
                c6.metric("Asistencia y nota", f"{r.get('corr_asistencia_nota', 0):.2f}", help="Correlación (0 a 1)")
            st.subheader("Resumen de variables analizadas")
            st.caption("Valores reales observados en los 20.000 estudiantes del estudio.")
            if not tablas["descriptiva"].empty:
                st.table(tablas["descriptiva"])

    with tabs[2]:
        if df is None or tablas is None:
            st.info(sin_datos)
        else:
            st.caption("Promedio de nota por carrera o programa.")
            mostrar_figura("graficar_rendimiento_por_curso")
            with st.expander("Ver tabla de promedios"):
                st.table(tablas["por_curso"])

    with tabs[3]:
        if df is None or tablas is None:
            st.info(sin_datos)
        else:
            st.caption(
                f"Relación de las horas de estudio y la asistencia con la nota. "
                f"La línea punteada marca tu ritmo actual ({estudiante['horas_disponibles_dia']:g} h/día)."
            )
            try:
                png_ha = imagen_horas_y_asistencia(
                    float(estudiante["horas_disponibles_dia"]), oscuro
                )
                st.image(png_ha, width="stretch")
            except Exception as exc:  # noqa: BLE001
                st.info("Este gráfico no está disponible por ahora.")
                st.caption(f"Detalle técnico: {exc}")
            c1, c2 = st.columns(2)
            c1.metric("Horas de estudio y nota", f"{tablas['corr_horas']:.2f}", help="Correlación")
            c2.metric("Asistencia y nota", f"{tablas['corr_asist']:.2f}", help="Correlación")

    with tabs[4]:
        if df is None or tablas is None:
            st.info(sin_datos)
        else:
            st.caption("Nota según el método de estudio y la dificultad del examen.")
            mostrar_figura("graficar_metodos_y_dificultad")
            with st.expander("Ver tabla de promedios"):
                st.table(tablas["cruce_metodos"])

    with tabs[5]:
        if df is None:
            st.info(sin_datos)
        else:
            st.caption("Cuántos estudiantes hay en cada rango de rendimiento: bajo (< 60), medio (60 a 79,9) y alto (80 o más).")
            mostrar_figura("graficar_rangos_rendimiento")

    with tabs[6]:
        sesiones = obtener_sesiones_df(estudiante["id"])
        if sesiones.empty:
            st.info("Aún no tienes sesiones registradas. Registra la primera en Calendario para ver tus horas de mayor eficiencia.")
        else:
            cumplidas = sesiones[sesiones["cumplida"].astype(bool)]
            if not cumplidas.empty:
                por_franja = cumplidas.groupby("franja_horaria")["eficiencia"].mean()
                mejor = por_franja.idxmax()
                st.metric("Tu franja de mayor eficiencia", mejor, help=f"{por_franja.max():.1f} de 5 en promedio")
            try:
                firma_sesiones = tuple(
                    (str(row["franja_horaria"]), int(row["eficiencia"]), float(row["duracion_horas"]))
                    for _, row in sesiones.iterrows()
                )
                png_ef = imagen_eficiencia_horaria(firma_sesiones, oscuro)
                st.image(png_ef, width="stretch")
            except Exception as exc:  # noqa: BLE001
                st.info("Este gráfico no está disponible por ahora.")
                st.caption(f"Detalle técnico: {exc}")


VISTAS = {
    "perfil": vista_perfil,
    "calendario": vista_calendario,
    "rescate": vista_rescate,
    "analisis": vista_analisis,
}


# --------------------------------------------------------------------------- punto de entrada
def main() -> None:
    """Punto de entrada y controlador principal de flujo de la aplicación Streamlit.

    Qué hace:
        Inicializa la base de datos (`preparar_base_de_datos`), aplica los estilos visuales
        (`theme.aplicar_tema`), verifica si existe una sesión de estudiante activa para mostrar
        `pantalla_ingreso()` o, en caso contrario, renderiza la barra lateral (`barra_lateral`),
        las notificaciones pendientes (`mostrar_aviso`) y la vista seleccionada en `VISTAS`.

    Dónde se usa en el código:
        - Se invoca directamente a nivel de módulo al final de `app.py` (`main()`) cada vez que
          Streamlit ejecuta o recarga el script.
    """
    preparar_base_de_datos()
    theme.aplicar_tema()

    mostrar_aviso()
    estudiante = st.session_state.get("estudiante")
    if estudiante is None:
        pantalla_ingreso()
        return

    evaluaciones = obtener_evaluaciones(estudiante["id"])
    barra_lateral(estudiante, evaluaciones)
    VISTAS[st.session_state.get("seccion", "perfil")](estudiante, evaluaciones)


main()