"""Motor del Planificador de Estudio: POO, priorización, calendario, reajuste y Modo Rescate.

Autor base del contrato: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from datetime import date, timedelta
import re
import unicodedata

@dataclass
class Evaluacion:
    """Representa una evaluación académica próxima del estudiante."""

    id: int
    materia: str
    tipo: str
    fecha_entrega: str  # Formato: 'YYYY-MM-DD'
    porcentaje: float
    dificultad: int  # 1 a 5
    horas_estimadas: float
    horas_completadas: float = 0.0

    @property
    def horas_restantes(self) -> float:
        return max(0.0, self.horas_estimadas - self.horas_completadas)

BLOQUE_HORAS = 0.5  # unidad minima de reparto dentro de un día
EPS = 1e-9         # tolerancia para comparar horas (flotantes)

AREA_GENERAL = "General"

# Técnicas de estudio
T_TESTING = "Testing effect (práctica con ejercicios)"
T_DISTRIBUIDA = "Práctica distribuida"
T_PREGUNTAS = "Elaborar preguntas"
T_INTERCALAR = "Intercalar materias"
T_AUTOEXPLICACION = "Autoexplicación"
T_RESUMENES = "Resúmenes y síntesis"
T_SUBRAYADO = "Subrayado estratégico"
T_MNEMONICAS = "Técnicas mnemónicas"
T_MAPAS = "Mapas conceptuales y esquemas"

# Métodos de estudio
M_CORNELL = "Método Cornell"
M_POMODORO = "Método Pomodoro (25/5; descanso largo de 15–30 min tras 4 ciclos)"
M_MNEMOTECNIA = "Reglas mnemotécnicas (palacio de la memoria / método de loci)"
M_MAPAS = "Mapas mentales y conceptuales"
M_RESUMEN = "Resumen y síntesis"
M_SUBRAYADO = "Subrayado y resaltado"
M_FLOWTIME = "Método Flowtime"

# El orden del diccionario es la prioridad: se evalua de arriba hacia abajo y
# gana la primera area que coincida. Cada clave se compara como PREFIJO de
# palabra sobre el texto normalizado (sin tildes, en minusculas), asi que
# "matematic" cubre "matemática", "matemáticas", etc.
PALABRAS_CLAVE = {
    # Va primero para que "educación física" gane a "física".
    "Educación física": (
        "educacion fisica", "ed. fisica", "ed fisica", "cultura fisica",
        "actividad fisica", "deporte", "deportiv", "atletismo", "gimnasia",
        "natacion", "futbol", "baloncesto", "basquet", "voleibol", "beisbol",
        "ciclismo", "yoga", "fitness", "entrenamiento", "recreacion",
        "desarrollo motor", "psicomotricidad", "motricidad", "salud",
    ),
    "Área artística": (
        "arte", "artistic", "musica", "teatro", "pintura", "danza", "baile",
        "dibujo", "escultura", "ceramica", "fotografia", "cine", "canto",
        "coro", "guitarra", "piano", "instrumento", "folklore", "expresion",
    ),
    "Matemáticas": (
        "matematic", "math", "aritmetic", "algebra", "geometria",
        "trigonometria", "calculo", "analisis matematico", "analisis numerico",
        "estadistica", "probabilidad", "logica", "fisica", "mecanica",
        "termodinamica", "electromagnetismo", "investigacion de operaciones",
        "programacion lineal", "optimizacion", "control de calidad",
        "econometria",
    ),
    "Tecnología e informática": (
        "informatica", "computacion", "programacion", "algoritm",
        "estructuras de datos", "base de datos", "bases de datos", "redes",
        "sistemas", "tic", "tecnologia", "software", "desarrollo web",
        "ciberseguridad", "inteligencia artificial", "robotica",
        "electronica", "diseno", "ingenieria de software", "sistemas operativos",
    ),
    "Ciencias naturales": (
        "ciencias naturales", "ciencias de la tierra", "biologia", "quimica",
        "bioquimica", "microbiologia", "geologia", "ecologia", "anatomia",
        "fisiologia", "botanica", "zoologia", "genetica", "astronomia",
        "ambiente", "ambiental",
    ),
    "Lengua materna y extranjera": (
        "castellano", "lengua", "lenguaje", "literatura", "lectura",
        "redaccion", "ortografia", "gramatica", "comunicacion", "idioma",
        "ingles", "english", "frances", "portugues", "italiano", "aleman",
        "chino", "mandarin", "japones", "latin",
    ),
    "Ciencias sociales": (
        "ciencias sociales", "estudios sociales", "historia", "geografia",
        "sociologia", "economia", "politica", "antropologia", "derecho",
        "psicologia", "administracion", "finanzas", "contabilidad",
        "marketing", "mercadeo", "comercio", "gerencia", "geopolitica",
    ),
    "Ética y religión": (
        "etica", "bioetica", "deontologia", "moral", "valores", "religion",
        "catequesis", "teologia", "filosofia", "civica", "ciudadania",
        "formacion integral", "formacion ciudadana", "convivencia", "pastoral",
    ),
}

# (modalidad, técnica, método, motivo) por nivel de dificultad:
# índice 0 = baja (1-2), 1 = media (3), 2 = alta (4-5).
RECOMENDACIONES: dict[str, tuple[tuple[str, str, str, str], ...]] = {
    "Matemáticas": (
        ("self-study", T_TESTING, M_POMODORO,
         "En matemáticas la fluidez se gana resolviendo problemas; con dificultad baja basta practicar por cuenta propia en bloques cortos."),
        ("online videos", T_TESTING, M_CORNELL,
         "Los videos explicativos aclaran el procedimiento y los ejercicios propios lo fijan."),
        ("online videos", T_TESTING, M_POMODORO,
         "Con dificultad alta conviene ver el procedimiento explicado y practicarlo de inmediato con ejercicios, en bloques cortos para sostener la concentración."),
    ),
    "Lengua materna y extranjera": (
        ("self-study", T_DISTRIBUIDA, M_FLOWTIME,
         "El vocabulario y la gramática se consolidan con contacto frecuente y breve, ajustado a tu ritmo."),
        ("online videos", T_AUTOEXPLICACION, M_CORNELL,
         "Escuchar el idioma o ver ejemplos de redacción y luego explicar la regla con tus palabras mejora la comprensión."),
        ("group study", T_DISTRIBUIDA, M_POMODORO,
         "Practicar con otras personas en sesiones cortas y espaciadas fortalece la expresión oral y escrita."),
    ),
    "Ciencias naturales": (
        ("self-study", T_RESUMENES, M_SUBRAYADO,
         "Con dificultad baja alcanza con identificar lo esencial y resumirlo."),
        ("online videos", T_MAPAS, M_CORNELL,
         "Los procesos y ciclos se entienden mejor con apoyo visual y notas ordenadas por conceptos clave."),
        ("mixed", T_TESTING, M_MAPAS,
         "Combinar explicación guiada, esquemas y ejercicios resueltos ayuda con temas de varios pasos."),
    ),
    "Ciencias sociales": (
        ("self-study", T_SUBRAYADO, M_RESUMEN,
         "Con poco contenido nuevo, subrayar lo esencial y resumirlo con tus palabras es suficiente."),
        ("online videos", T_AUTOEXPLICACION, M_CORNELL,
         "Explicar con tus palabras causas y consecuencias, apoyándote en notas por secciones, afianza la comprensión."),
        ("group study", T_PREGUNTAS, M_MAPAS,
         "Debatir y formular preguntas en grupo, y visualizar las relaciones entre hechos en un mapa, ayuda con mucho contenido."),
    ),
    "Tecnología e informática": (
        ("self-study", T_TESTING, M_FLOWTIME,
         "La práctica directa es la mejor forma de aprender; el ritmo flexible respeta tus momentos de mayor enfoque."),
        ("online videos", T_TESTING, M_POMODORO,
         "Los tutoriales muestran el paso a paso y los ejercicios propios lo consolidan, con pausas para no saturarte."),
        ("mixed", T_AUTOEXPLICACION, M_POMODORO,
         "Para temas complejos, combina guía y práctica, y explica tu solución paso a paso para detectar dónde se rompe tu razonamiento."),
    ),
    "Área artística": (
        ("self-study", T_DISTRIBUIDA, M_FLOWTIME,
         "La práctica artística mejora con sesiones frecuentes; Flowtime respeta los momentos de inspiración."),
        ("online videos", T_DISTRIBUIDA, M_FLOWTIME,
         "Observar demostraciones y repetir la práctica en sesiones espaciadas afina la técnica."),
        ("coaching", T_DISTRIBUIDA, M_FLOWTIME,
         "Con dificultad alta, la retroalimentación de un docente o instructor acelera la corrección de errores técnicos."),
    ),
    "Ética y religión": (
        ("self-study", T_RESUMENES, M_SUBRAYADO,
         "Resumir y subrayar las ideas centrales es suficiente para contenidos de reflexión con dificultad baja."),
        ("self-study", T_PREGUNTAS, M_CORNELL,
         "Formular preguntas sobre los valores y dilemas del tema y anotarlas por secciones profundiza la comprensión."),
        ("group study", T_PREGUNTAS, M_MAPAS,
         "El diálogo con otras personas enriquece los puntos de vista, y un mapa ordena los argumentos."),
    ),
    "Educación física": (
        ("self-study", T_DISTRIBUIDA, M_FLOWTIME,
         "Es una materia práctica: repetir el movimiento en sesiones cortas y espaciadas fija la técnica, según tu energía del día."),
        ("group study", T_DISTRIBUIDA, M_FLOWTIME,
         "Practicar con compañeros permite corregirse mutuamente y repetir con frecuencia."),
        ("coaching", T_DISTRIBUIDA, M_FLOWTIME,
         "Con dificultad alta, un instructor o entrenador corrige la técnica en tiempo real; la práctica espaciada evita la fatiga."),
    ),
    # Respaldo cuando la materia no coincide con ninguna palabra clave.
    AREA_GENERAL: (
        ("self-study", T_RESUMENES, M_RESUMEN,
         "Para dificultad baja, el autoestudio estructurado es suficiente y eficiente."),
        ("online videos", T_TESTING, M_CORNELL,
         "Para dificultad media, reforzar conceptos con videos y autoevaluarte acelera la comprensión."),
        ("mixed", T_TESTING, M_POMODORO,
         "Para dificultad alta, combinar guía y práctica activa en bloques cortos reduce los bloqueos."),
    ),
}

NOTA_POR_TIPO: dict[str, str] = {
    "examen": "Como es un examen, cierra cada sesión con una autoevaluación cronometrada.",
    "proyecto": "Como es un proyecto, divídelo en entregables parciales y avanza por etapas.",
    "taller": "Como es un taller, prioriza resolver ejercicios parecidos a los que se evaluarán.",
    "exposicion": "Como es una exposición, ensaya explicando el tema en voz alta.",
}


def _normalizar(texto: str) -> str:
    """Pasa a minúsculas, quita tildes (y la ñ) y colapsa espacios."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.split())


def _detectar_area(materia: str) -> str:
    """Devuelve el área de estudio de una materia, o AREA_GENERAL si no coincide."""
    texto = _normalizar(materia)
    if not texto:
        return AREA_GENERAL
    for area, claves in PALABRAS_CLAVE.items():
        for clave in claves:
            if re.search(r"\b" + re.escape(clave), texto):
                return area
    return AREA_GENERAL


def _nivel_dificultad(dificultad: int) -> int:
    """0 = baja (1-2), 1 = media (3), 2 = alta (4-5). Valores fuera de 1-5 se ajustan."""
    dificultad = max(1, min(5, int(dificultad)))
    if dificultad <= 2:
        return 0
    if dificultad == 3:
        return 1
    return 2


def recomendar_metodo(materia: str, dificultad: int, tipo: str) -> dict[str, str]:
    """Recomienda modalidad (alineada al dataset), técnica y método de estudio.

    Detecta el área de la materia por palabras clave y combina área y dificultad.
    Retorna: {"area", "modalidad", "tecnica", "metodo", "motivo"}.
    """
    area = _detectar_area(materia)
    modalidad, tecnica, metodo, motivo = RECOMENDACIONES[area][_nivel_dificultad(dificultad)]
    nota = NOTA_POR_TIPO.get(_normalizar(tipo), "")
    return {
        "area": area,
        "modalidad": modalidad,
        "tecnica": tecnica,
        "metodo": metodo,
        "motivo": f"{motivo} {nota}".strip(),
    }




def a_evaluacion(datos: dict[str, Any]) -> Evaluacion:
    """Convierte el diccionario del contrato en un objeto Evaluacion."""
    return Evaluacion(
        id=int(datos["id"]),
        materia=str(datos["materia"]),
        tipo=str(datos["tipo"]),
        fecha_entrega=str(datos["fecha_entrega"]),
        porcentaje=float(datos["porcentaje"]),
        dificultad=int(datos["dificultad"]),
        horas_estimadas=float(datos["horas_estimadas"]),
        horas_completadas=float(datos.get("horas_completadas", 0.0)),
    )


def calcular_prioridad(ev: Evaluacion, dias_restantes: int) -> float:
    """porcentaje * urgencia (1 / días restantes) * peso de dificultad (1.1 a 1.5)."""
    urgencia = 1.0 / max(1, dias_restantes)
    peso_dificultad = 1.0 + max(1, min(5, ev.dificultad)) / 10
    return ev.porcentaje * urgencia * peso_dificultad


def generar_calendario(
    evaluaciones: list[dict[str, Any]], horas_por_dia: float, fecha_inicio: str) -> list[dict[str, Any]]:
    """Genera un calendario priorizado día a día, intercalando evaluaciones.

    - El dia de la entrega no cuenta: el ultimo dia de estudio es el anterior.
    - Cada dia se recalcula la prioridad y las horas se reparten en bloques de
      BLOQUE_HORAS: primero una vuelta por evaluacion (por prioridad) y luego
      el resto proporcional a la prioridad.
    - Una evaluacion nunca recibe más que sus horas_restantes.
    - Devuelve un bloque por evaluacion y dia, ordenado por fecha.
    """
    if horas_por_dia <= 0 or not evaluaciones:
        return []

    # Obtener el inicio del calendario en el formato YYYY-MM-DD
    inicio = date.fromisoformat(fecha_inicio)

    items: list[tuple[Evaluacion, date]] = []
    pendientes: dict[int, float] = {}
    metodos: dict[int, dict[str, str]] = {}

    # Obtener los datos de las evaluaciones
    for datos in evaluaciones:
        # Si ya fue completamente asignada
        if int(datos.get("completada", 0)):
            continue

        ev = a_evaluacion(datos) # convierte los datos a Evaluacion
        entrega = date.fromisoformat(ev.fecha_entrega)

        if entrega <= inicio or ev.horas_restantes <= EPS:
            continue  # ya realizada, sin días disponibles o sin horas por cubrir

        items.append((ev, entrega))
        pendientes[ev.id] = ev.horas_restantes
        metodos[ev.id] = recomendar_metodo(ev.materia, ev.dificultad, ev.tipo)

    # No se asigno ninguna evaluacion
    if not items:
        return []

    # Obtener el ultimo dia
    ultimo_dia = max(entrega for _, entrega in items) - timedelta(days=1)
    calendario: list[dict[str, Any]] = []

    dia = inicio
    while dia <= ultimo_dia:
        if all(horas <= EPS for horas in pendientes.values()):
            break

        # Evaluaciones activas hoy (aún no realizadas y con horas pendientes)
        prioridades: dict[int, float] = {}
        activas: list[tuple[Evaluacion, date]] = []
        for ev, entrega in items:
            if entrega > dia and pendientes[ev.id] > EPS:
                prioridades[ev.id] = calcular_prioridad(ev, (entrega - dia).days)
                activas.append((ev, entrega))
        activas.sort(key=lambda t: (-prioridades[t[0].id], t[1], t[0].id))
        orden = [ev for ev, _ in activas]

        # Reparto de las horas del día en bloques
        libres = float(horas_por_dia)
        turnos = {ev.id: 0 for ev in orden}
        asignado = {ev.id: 0.0 for ev in orden}
        while libres > EPS:
            candidatas = [ev for ev in orden if pendientes[ev.id] > EPS]
            if not candidatas:
                break
            nuevas = [ev for ev in candidatas if turnos[ev.id] == 0]
            if nuevas:
                elegida = nuevas[0]  # 'orden' ya viene por prioridad descendente
            else:
                elegida = max(
                    candidatas,
                    key=lambda e: prioridades[e.id] / (1 + turnos[e.id]),
                )
            horas = min(BLOQUE_HORAS, libres, pendientes[elegida.id])
            pendientes[elegida.id] -= horas
            libres -= horas
            turnos[elegida.id] += 1
            asignado[elegida.id] += horas

        for ev in orden:
            if asignado[ev.id] > EPS:
                calendario.append(
                    {
                        "fecha": dia.isoformat(),
                        "evaluacion_id": ev.id,
                        "materia": ev.materia,
                        "horas_asignadas": round(asignado[ev.id], 2),
                        "prioridad": round(prioridades[ev.id], 2),
                        "metodo": dict(metodos[ev.id]),
                        "estado": "pendiente",
                    }
                )

        dia += timedelta(days=1)

    return calendario


def reajustar_calendario(
    evaluaciones: list[dict[str, Any]],
    fecha_incumplida: str,
    horas_por_dia: float,
) -> dict[str, Any]:
    """Recalcula el calendario cuando el estudiante incumple un día de estudio.

    TODO (rama feat/planner): recalcular desde el día siguiente y detectar si requiere Modo Rescate.
    """
    raise NotImplementedError("Pendiente de implementar en la rama feat/planner.")


def modo_rescate(
    evaluaciones: list[dict[str, Any]],
    horas_totales_disponibles: float,
) -> dict[str, Any]:
    """Optimiza la distribución de horas (Greedy / Programación Dinámica) para maximizar la nota.

    TODO (rama feat/planner): implementar optimización real tipo Mochila 0/1 o Greedy por ratio %/hora.
    """
    raise NotImplementedError("Pendiente de implementar en la rama feat/planner.")
