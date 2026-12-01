"""Interfaz principal de Kronova en Streamlit: ingreso, planificador, Modo Rescate y análisis.

Autor base: Jcosmic
Desarrollo UI (rama feat/ui-streamlit): Jose y Yosgluis.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src import analytics, auth, theme
from src.data_loader import cargar_datos
from src.database import (
    actualizar_horas_completadas,
    cargar_datos_demo,
    guardar_evaluacion,
    inicializar_db,
    obtener_evaluaciones,
    obtener_sesiones_df,
    registrar_sesion,
)
from src.planner import (
    filtrar_evaluaciones_vigentes,
    generar_calendario,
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
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS_VISIBLES = 7  # días del calendario que se muestran abiertos; el resto va en un expander


# --------------------------------------------------------------------------- utilidades
def fecha_legible(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]}"


def fecha_corta(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MESES[d.month - 1]} {d.year}"


def ir_a(seccion: str) -> None:
    st.session_state["seccion"] = seccion


def avisar(mensaje: str) -> None:
    """Deja un mensaje para mostrarlo tras el próximo rerun."""
    st.session_state["aviso"] = mensaje


def mostrar_aviso() -> None:
    mensaje = st.session_state.pop("aviso", None)
    if mensaje:
        st.toast(mensaje)


def tarjeta_metodo(rec: dict[str, str]) -> None:
    with st.container(border=True):
        st.markdown(f"**{MODALIDADES.get(rec['modalidad'], rec['modalidad'])}** · {rec['tecnica']}")
        st.markdown(f"Método sugerido: {rec['metodo']}")
        st.caption(f"{rec['motivo']} (Área detectada: {rec['area']})")


@st.cache_resource(show_spinner=False)
def preparar_base_de_datos() -> bool:
    """Crea las tablas y los perfiles demo una sola vez por proceso."""
    inicializar_db()
    cargar_datos_demo()
    return True


@st.cache_data(show_spinner=False)
def datos_historicos() -> pd.DataFrame:
    return cargar_datos()


@st.cache_resource(show_spinner=False)
def figura_historica(nombre: str):
    """Genera (una sola vez) un gráfico del dataset sin escribir el PNG en outputs/."""
    return getattr(analytics, nombre)(datos_historicos(), guardar=False)


def mostrar_figura(nombre: str) -> None:
    try:
        st.pyplot(figura_historica(nombre), clear_figure=False)
    except Exception as exc:  # noqa: BLE001 - la interfaz no debe caerse por un gráfico
        st.info("Este gráfico no está disponible por ahora.")
        st.caption(f"Detalle técnico: {exc}")


# --------------------------------------------------------------------------- ingreso
def pantalla_ingreso() -> None:
    _, derecha = st.columns([5, 1])
    with derecha:
        theme.boton_tema("tema_ingreso")

    _, centro, _ = st.columns([1, 1.4, 1])
    with centro:
        theme.logo_centrado("logotipo", 240)
        st.markdown(
            "<p style='text-align:center;margin-bottom:1.5rem'>Estudia con tiempo, no contra él.</p>",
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

        with tab_crear:
            with st.form("form_registro"):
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
                    avisar("Tu cuenta está lista. Agrega tu primera evaluación para armar el calendario.")
                    st.rerun()
                st.info(error)


# --------------------------------------------------------------------------- barra lateral
def barra_lateral(estudiante: dict[str, Any]) -> None:
    theme.mostrar_logo_lateral()
    with st.sidebar:
        st.markdown(f"**{estudiante['nombre']}**")
        st.caption(estudiante["carrera"])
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
        theme.boton_tema("tema_lateral")
        if st.button("Cerrar sesión", key="cerrar_sesion", icon=":material/logout:", use_container_width=True):
            for clave in auth.CLAVES_SESION:
                st.session_state.pop(clave, None)
            st.rerun()


# --------------------------------------------------------------------------- perfil y evaluaciones
def vista_perfil(estudiante: dict[str, Any]) -> None:
    st.title("Perfil y evaluaciones")
    st.caption(f"{estudiante['nombre']} · {estudiante['carrera']} · {estudiante['correo']}")

    evaluaciones = obtener_evaluaciones(estudiante["id"])
    hoy = date.today().isoformat()
    pendientes = [e for e in evaluaciones if not e["completada"] and e["fecha_entrega"] > hoy]

    c1, c2, c3 = st.columns(3)
    c1.metric("Horas por día", f"{estudiante['horas_disponibles_dia']:g} h")
    c2.metric("Franja preferida", estudiante["franja_preferida"])
    c3.metric("Evaluaciones pendientes", len(pendientes))

    st.subheader("Tus evaluaciones")
    if not evaluaciones:
        st.info("Aún no tienes evaluaciones. Agrega la primera para armar tu calendario.")
    else:
        def estado(e: dict[str, Any]) -> str:
            if e["completada"]:
                return "Completada"
            return "Pendiente" if e["fecha_entrega"] > hoy else "Vencida"

        tabla = pd.DataFrame(
            {
                "Materia": [e["materia"] for e in evaluaciones],
                "Tipo": [e["tipo"] for e in evaluaciones],
                "Entrega": [fecha_corta(e["fecha_entrega"]) for e in evaluaciones],
                "Valor": [f"{e['porcentaje']:g} %" for e in evaluaciones],
                "Dificultad": [f"{e['dificultad']} / 5" for e in evaluaciones],
                "Avance": [f"{e['horas_completadas']:g} / {e['horas_estimadas']:g} h" for e in evaluaciones],
                "Estado": [estado(e) for e in evaluaciones],
            }
        ).set_index("Materia")
        st.table(tabla)

    with st.expander("Agregar una evaluación", expanded=not evaluaciones):
        with st.form("form_evaluacion", clear_on_submit=True):
            materia = st.text_input("Materia", key="eval_materia")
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
            if not materia.strip():
                st.info("Escribe el nombre de la materia para guardar la evaluación.")
            else:
                guardar_evaluacion(
                    estudiante["id"],
                    {
                        "materia": materia.strip(),
                        "tipo": tipo,
                        "descripcion": descripcion.strip() or f"{tipo} de {materia.strip()}",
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
        st.subheader("Cómo estudiar cada evaluación")
        opciones = {
            f"{e['materia']} · {e['tipo']} · {fecha_corta(e['fecha_entrega'])}": e for e in evaluaciones
        }
        elegida = opciones[st.selectbox("Evaluación", list(opciones), key="perfil_metodo")]
        tarjeta_metodo(recomendar_metodo(elegida["materia"], elegida["dificultad"], elegida["tipo"]))


# --------------------------------------------------------------------------- calendario y reajuste
def mostrar_plan(calendario: list[dict[str, Any]]) -> None:
    por_dia: dict[str, list[dict[str, Any]]] = {}
    for bloque in calendario:
        por_dia.setdefault(bloque["fecha"], []).append(bloque)
    dias = sorted(por_dia)
    hoy = date.today().isoformat()

    def tarjeta_dia(fecha: str) -> None:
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


def vista_calendario(estudiante: dict[str, Any]) -> None:
    st.title("Calendario")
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
        calendario = generar_calendario(evaluaciones, horas_dia, inicio.isoformat())
        # Reajustar desde el día anterior al inicio recalcula todo el plan y permite
        # saber si las horas alcanzan (alerta y modo rescate) sin duplicar lógica.
        resultado = reajustar_calendario(evaluaciones, (inicio - timedelta(days=1)).isoformat(), horas_dia)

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
        mostrar_plan(calendario)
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
        with st.form("form_sesion", clear_on_submit=True):
            elegida = st.selectbox("Evaluación", list(opciones), key="ses_eval")
            c1, c2 = st.columns(2)
            fecha = c1.date_input("Día", value=date.today(), max_value=date.today(), key="ses_fecha")
            franja = c2.selectbox(
                "Franja", FRANJAS, index=FRANJAS.index(estudiante["franja_preferida"]), key="ses_franja"
            )
            c3, c4 = st.columns(2)
            duracion = c3.number_input("Horas estudiadas", 0.25, 12.0, 1.0, 0.25, key="ses_duracion")
            metodo = c4.selectbox(
                "Método usado", list(MODALIDADES), index=list(MODALIDADES).index("mixed"),
                format_func=MODALIDADES.get, key="ses_metodo",
            )
            eficiencia = st.number_input(
                "¿Qué tan bien rindió? (1 = poco, 5 = muchísimo)", 1, 5, 3, 1, key="ses_eficiencia"
            )
            guardar = st.form_submit_button("Registrar sesión", type="primary")
        if guardar:
            evaluacion = opciones[elegida]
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


def vista_rescate(estudiante: dict[str, Any]) -> None:
    st.title("Modo Rescate")
    st.caption("Cuando el tiempo no alcanza, te mostramos qué priorizar para asegurar la mayor parte de tu nota.")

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

    st.markdown(
        f"Te faltan **{horas_pendientes:g} h** de estudio y, a tu ritmo, llegas a **{capacidad:g} h** "
        "hasta tu última entrega."
    )
    horas = st.number_input(
        "Horas que realmente tienes",
        min_value=0.0,
        max_value=1000.0,
        value=min(1000.0, round(capacidad * 2) / 2),
        step=0.5,
        key="rescate_horas",
    )

    resultado = modo_rescate(candidatas, horas)
    en_juego = sum(e["porcentaje"] for e in candidatas)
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


# --------------------------------------------------------------------------- panel de análisis
def vista_analisis(estudiante: dict[str, Any]) -> None:
    st.title("Panel de análisis")
    st.caption("Qué influye en el rendimiento, según datos de 20.000 estudiantes, y cuándo rindes más tú.")

    try:
        df: pd.DataFrame | None = datos_historicos()
    except FileNotFoundError:
        df = None

    tabs = st.tabs(
        ["Resumen", "Por curso", "Horas y asistencia", "Métodos y dificultad", "Rangos", "Tu eficiencia"]
    )
    sin_datos = "Aún no hay datos históricos. Genera data/clean_data.csv con limpiar_dataset() para ver este análisis."

    with tabs[0]:
        if df is None:
            st.info(sin_datos)
        else:
            try:
                r = analytics.resumen_general(df)
            except Exception as exc:  # noqa: BLE001
                r = None
                st.info("No pudimos calcular el resumen por ahora.")
                st.caption(f"Detalle técnico: {exc}")
            if r:
                c1, c2, c3 = st.columns(3)
                c1.metric("Registros analizados", f"{r.get('total_registros', len(df)):,}".replace(",", "."))
                c2.metric("Nota promedio", f"{r.get('nota_promedio', 0):.1f}")
                c3.metric("Método con mejor nota", str(r.get("mejor_metodo", "—")))
                c4, c5, c6 = st.columns(3)
                c4.metric("Curso más difícil", str(r.get("curso_mas_dificil", "—")))
                c5.metric("Horas de estudio y nota", f"{r.get('corr_horas_nota', 0):.2f}", help="Correlación")
                c6.metric("Asistencia y nota", f"{r.get('corr_asistencia_nota', 0):.2f}", help="Correlación")
            st.subheader("Estadísticas descriptivas")
            numericas = [c for c in ("age", "study_hours", "class_attendance", "sleep_hours", "exam_score") if c in df]
            st.table(df[numericas].describe().T.round(2))

    with tabs[1]:
        if df is None:
            st.info(sin_datos)
        else:
            st.caption("Promedio de nota por curso.")
            mostrar_figura("graficar_rendimiento_por_curso")
            with st.expander("Ver tabla de promedios"):
                por_curso = df.groupby("course")["exam_score"].agg(["mean", "count"]).round(2)
                st.table(por_curso.rename(columns={"mean": "Nota promedio", "count": "Estudiantes"}).sort_values("Nota promedio", ascending=False))

    with tabs[2]:
        if df is None:
            st.info(sin_datos)
        else:
            st.caption("Relación de las horas de estudio y la asistencia con la nota del examen.")
            mostrar_figura("graficar_horas_y_asistencia")
            corr = df[["study_hours", "class_attendance", "exam_score"]].corr().round(2)
            c1, c2 = st.columns(2)
            c1.metric("Horas de estudio y nota", f"{corr.loc['study_hours', 'exam_score']:.2f}", help="Correlación")
            c2.metric("Asistencia y nota", f"{corr.loc['class_attendance', 'exam_score']:.2f}", help="Correlación")

    with tabs[3]:
        if df is None:
            st.info(sin_datos)
        else:
            st.caption("Nota según el método de estudio y la dificultad del examen.")
            mostrar_figura("graficar_metodos_y_dificultad")
            with st.expander("Ver tabla de promedios"):
                cruce = df.pivot_table(index="study_method", columns="exam_difficulty", values="exam_score", aggfunc="mean").round(1)
                st.table(cruce)

    with tabs[4]:
        if df is None:
            st.info(sin_datos)
        else:
            st.caption("Cuántos estudiantes hay en cada rango de rendimiento: bajo (< 60), medio (60 a 79,9) y alto (80 o más).")
            mostrar_figura("graficar_rangos_rendimiento")

    with tabs[5]:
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
                figura = analytics.graficar_eficiencia_horaria(sesiones, guardar=False)
                st.pyplot(figura)
                plt.close(figura)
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
    preparar_base_de_datos()
    theme.aplicar_tema()

    estudiante = st.session_state.get("estudiante")
    if estudiante is None:
        pantalla_ingreso()
        return

    barra_lateral(estudiante)
    mostrar_aviso()
    VISTAS[st.session_state.get("seccion", "perfil")](estudiante)


main()
