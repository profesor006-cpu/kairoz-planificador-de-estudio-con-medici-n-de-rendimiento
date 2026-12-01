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

# Margen al comparar horas asignadas contra horas pendientes. Las horas_asignadas
# del calendario vienen redondeadas a 2 decimales, y sin este margen un error de
# redondeo (ej. 0.005 h) se leería como "falta cubrir tiempo".
TOLERANCIA_COBERTURA = 0.01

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


def normalizar(texto: str) -> str:
    """Pasa a minúsculas, quita tildes (y la ñ) y colapsa espacios"""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.split())


def detectar_area(materia: str) -> str:
    """Devuelve el área de estudio de una materia, o AREA_GENERAL si no coincide"""
    texto = normalizar(materia)

    if not texto:
        return AREA_GENERAL
    for area, claves in PALABRAS_CLAVE.items():
        for clave in claves:
            if re.search(r"\b" + re.escape(clave), texto):
                return area
    return AREA_GENERAL


def nivel_dificultad(dificultad: int) -> int:
    """0 = baja (1-2), 1 = media (3), 2 = alta (4-5). Valores fuera de 1-5 se ajustan"""
    dificultad = max(1, min(5, int(dificultad)))

    if dificultad <= 2:
        return 0
    if dificultad == 3:
        return 1
    return 2


def recomendar_metodo(materia: str, dificultad: int, tipo: str) -> dict[str, str]:
    """Recomienda modalidad (alineada al dataset), técnica y método de estudio.

    Detecta el área de la materia por palabras clave y combina área y dificultad
    Retorna: {"area", "modalidad", "tecnica", "metodo", "motivo"}.
    """
    area = detectar_area(materia)
    modalidad, tecnica, metodo, motivo = RECOMENDACIONES[area][nivel_dificultad(dificultad)]
    nota = NOTA_POR_TIPO.get(normalizar(tipo), "")
    return {
        "area": area,
        "modalidad": modalidad,
        "tecnica": tecnica,
        "metodo": metodo,
        "motivo": f"{motivo} {nota}".strip(),
    }


def a_evaluacion(datos: dict[str, Any]) -> Evaluacion:
    """Convierte el diccionario del contrato en un objeto Evaluacion"""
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
    """porcentaje * urgencia (1 / días restantes) * peso de dificultad (1.1 a 1.5)"""
    urgencia = 1.0 / max(1, dias_restantes)
    peso_dificultad = 1.0 + max(1, min(5, ev.dificultad)) / 10
    return ev.porcentaje * urgencia * peso_dificultad


def generar_calendario(
    evaluaciones: list[dict[str, Any]], horas_por_dia: float, fecha_inicio: str) -> list[dict[str, Any]]:
    """Genera un calendario priorizado día a día, intercalando evaluaciones.

    - El dia de la entrega no cuenta: el ultimo dia de estudio es el anterior
    - Cada dia se recalcula la prioridad y las horas se reparten en bloques de
      BLOQUE_HORAS: primero una vuelta por evaluacion (por prioridad) y luego
      el resto proporcional a la prioridad
    - Una evaluacion nunca recibe más que sus horas_restantes
    - Devuelve un bloque por evaluacion y dia, ordenado por fecha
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


def filtrar_evaluaciones_vigentes(evaluaciones: list[dict[str, Any]], fecha_corte: date,
) -> list[tuple[Evaluacion, date]]:
    """Devuelve las evaluaciones que todavía requieren estudio después de fecha_corte.

    Una evaluación es vigente si cumple las tres condiciones:
      1. No está marcada como completada (campo opcional 'completada' de la BD)
      2. Su fecha de entrega es posterior a fecha_corte (si es igual o anterior,
         la evaluación ya ocurrió y no debe tomarse en cuenta).
      3. Aún tiene horas por estudiar (horas_estimadas - horas_completadas > 0)

    Retorna tuplas (Evaluacion, fecha_entrega como date) para no tener que
    volver a convertir el texto ISO de la fecha más adelante
    """
    vigentes: list[tuple[Evaluacion, date]] = []

    for datos in evaluaciones:
        # Condición 1: la BD ya la marca como terminada, no hay nada que planificar
        if int(datos.get("completada", 0)):
            continue

        ev = a_evaluacion(datos)
        entrega = date.fromisoformat(ev.fecha_entrega)

        # Condición 2: la entrega ya pasó (o es el propio día incumplido)
        if entrega <= fecha_corte:
            continue

        # Condición 3: ya se estudiaron todas las horas estimadas.
        if ev.horas_restantes <= EPS:
            continue

        vigentes.append((ev, entrega))
    return vigentes


def sumar_horas_asignadas(calendario: list[dict[str, Any]]) -> dict[int, float]:
    """Suma las horas que el calendario asignó a cada evaluación.

    Retorna un diccionario {evaluacion_id: horas_totales_asignadas}. Se usa para
    comparar lo que el calendario logró cubrir contra lo que realmente falta
    estudiar de cada evaluación
    """
    totales: dict[int, float] = {}

    for bloque in calendario:
        id_evaluacion = bloque["evaluacion_id"]
        totales[id_evaluacion] = totales.get(id_evaluacion, 0.0) + bloque["horas_asignadas"]
    return totales


def contar_dias_de_estudio(fecha_inicio: date, ultima_entrega: date) -> int:
    """Cuenta los días en que se puede estudiar: desde fecha_inicio hasta el día
    anterior a ultima_entrega, ambos incluidos (el día de entrega no cuenta)

    Ejemplo: inicio 2026-12-01 y entrega 2026-12-05 -> días 1, 2, 3 y 4 = 4 días.
    Si la entrega no queda después del inicio, devuelve 0
    """
    return max(0, (ultima_entrega - fecha_inicio).days)


def construir_alerta(materias_sin_cubrir: list[str], horas_pendientes: float,
    horas_disponibles: float) -> str:
    """Arma el mensaje de alerta que verá el estudiante.

    Hay dos causas posibles de que el calendario no alcance, y el mensaje las
    distingue para ser claro:
      - Déficit global: las horas pendientes superan todas las horas disponibles.
      - Conflicto de fechas: en total sí hay horas suficientes, pero algunas
        entregas están tan juntas que no se alcanzan a cubrir a tiempo
    Si no hay materias sin cubrir, no hay alerta y se devuelve cadena vacía
    """
    if not materias_sin_cubrir:
        return ""

    if horas_pendientes > horas_disponibles + TOLERANCIA_COBERTURA:
        base = (
            "El tiempo restante no alcanza para cubrir todas las horas; "
            "se recomienda activar Modo Rescate."
        )
    else:
        base = (
            "Algunas evaluaciones tienen fechas muy cercanas y no alcanzan a cubrirse; "
            "se recomienda activar Modo Rescate."
        )
    return f"{base} Sin cubrir: {', '.join(materias_sin_cubrir)}."


def reajustar_calendario(evaluaciones: list[dict[str, Any]], fecha_incumplida: str,
    horas_por_dia: float) -> dict[str, Any]:
    """Recalcula el calendario desde el día siguiente a un día de estudio incumplido.

    Cómo funciona (no recibe el calendario anterior a propósito):
      - El único registro de lo ya estudiado es 'horas_completadas' de cada
        evaluación. QUIEN LLAME a esta función debe haberlo actualizado con las
        sesiones cumplidas hasta antes de fecha_incumplida. El día incumplido no
        suma horas
      - Con eso, las horas pendientes de cada evaluación son 'horas_restantes'.
        Se genera un calendario nuevo desde el día siguiente con la misma
        prioridad de generar_calendario (porcentaje x urgencia x peso de
        dificultad), así que no se duplica ninguna lógica
      - El calendario devuelto solo contiene días POSTERIORES a fecha_incumplida;
        los días anteriores no cambian y el llamador los conserva

    Retorna un diccionario con:
      calendario            -> bloques nuevos (mismo formato que generar_calendario)
      horas_pendientes      -> suma de horas por estudiar de las evaluaciones vigentes
      horas_disponibles     -> horas totales que hay en la ventana de estudio
      requiere_modo_rescate -> True si alguna evaluación no queda cubierta
      alerta                -> mensaje para el estudiante ('' si no hace falta)
    """
    # Determinar desde cuándo se recalcula. El día incumplido ya pasó y
    # no se puede recuperar, así que se reinicia el día siguiente
    dia_incumplido = date.fromisoformat(fecha_incumplida)
    fecha_reinicio = dia_incumplido + timedelta(days=1)

    # Quedarse solo con lo que sigue vigente. Las evaluaciones cuya
    # entrega ya pasó (o fue el día incumplido) salen del cálculo
    vigentes = filtrar_evaluaciones_vigentes(evaluaciones, dia_incumplido)

    # Caso borde: si no queda nada vigente, no hay nada que reprogramar
    if not vigentes:
        return {
            "calendario": [],
            "horas_pendientes": 0.0,
            "horas_disponibles": 0.0,
            "requiere_modo_rescate": False,
            "alerta": "",
        }

    # Regenerar el calendario desde el día siguiente. generar_calendario
    # vuelve a aplicar sus propias reglas (ignora entregas ya pasadas, no
    # asigna más de horas_restantes, intercala por prioridad)
    calendario = generar_calendario(evaluaciones, horas_por_dia, fecha_reinicio.isoformat())

    # Medir cuánto falta estudiar contra cuánto tiempo hay.
    #   - horas_pendientes: todo lo que aún falta de las evaluaciones vigentes
    #   - horas_disponibles: capacidad total desde el día siguiente hasta el día
    #     previo a la entrega más lejana (con horas_por_dia <= 0 no hay capacidad)
    horas_pendientes = sum(ev.horas_restantes for ev, _ in vigentes)
    ultima_entrega = max(entrega for _, entrega in vigentes)
    dias_de_estudio = contar_dias_de_estudio(fecha_reinicio, ultima_entrega)
    horas_disponibles = max(0.0, float(horas_por_dia)) * dias_de_estudio

    # Verificar la cobertura evaluación por evaluación. Comparar solo los
    # totales no basta: dos exámenes en fechas contiguas pueden no caber aunque
    # sobren horas en la semana siguiente. Por eso se compara lo que el
    # calendario asignó a cada evaluación contra lo que le falta
    asignadas = sumar_horas_asignadas(calendario)
    materias_sin_cubrir = [
        ev.materia
        for ev, _ in vigentes
        if ev.horas_restantes - asignadas.get(ev.id, 0.0) > TOLERANCIA_COBERTURA
    ]

    # Si alguna evaluación quedó sin cubrir, se recomienda el Modo Rescate
    requiere_modo_rescate = bool(materias_sin_cubrir)

    return {
        "calendario": calendario,
        "horas_pendientes": round(horas_pendientes, 2),
        "horas_disponibles": round(horas_disponibles, 2),
        "requiere_modo_rescate": requiere_modo_rescate,
        "alerta": construir_alerta(materias_sin_cubrir, horas_pendientes, horas_disponibles),
    }


def calcular_porcentaje_por_hora(ev: Evaluacion) -> float:
    """Calcula cuántos puntos porcentuales de la nota rinde cada hora de estudio.

    Es el criterio del Greedy: una evaluación de 30 % que requiere 6 h rinde
    5 puntos por hora; una de 10 % que requiere 1 h rinde 10 puntos por hora y
    se prefiere. El llamador garantiza que horas_restantes > 0 (se filtran
    antes), por lo que no hay división entre cero.
    """
    return ev.porcentaje / ev.horas_restantes


def crear_item_rescate(ev: Evaluacion, horas_asignadas: float, estado: str) -> dict[str, Any]:
    """Arma el diccionario que describe una evaluación dentro del resultado del rescate.

    estado puede ser:
      - 'cubierta':  se estudiarán TODAS sus horas restantes (nota asegurada).
      - 'reducida':  recibe solo parte de las horas (esfuerzo mínimo, sin asegurar).
      - 'descartada': no recibe horas.
    Incluye la recomendación de estudio (recomendar_metodo) para que la interfaz
    muestre cómo estudiar cada materia sin hacer otra llamada.
    """
    return {
        "evaluacion_id": ev.id,
        "materia": ev.materia,
        "tipo": ev.tipo,
        "fecha_entrega": ev.fecha_entrega,
        "porcentaje": ev.porcentaje,
        "horas_asignadas": round(horas_asignadas, 2),
        "porcentaje_por_hora": round(calcular_porcentaje_por_hora(ev), 2),
        "estado": estado,
        "metodo": recomendar_metodo(ev.materia, ev.dificultad, ev.tipo),
    }


def construir_recomendacion_rescate(
    seleccionadas: list[dict[str, Any]],
    descartadas_o_reducidas: list[dict[str, Any]],
    horas_disponibles: float,
) -> str:
    """Redacta el mensaje de resumen que se muestra al estudiante.

    Cubre los casos límite primero (sin evaluaciones, sin horas, ninguna cabe) y
    luego arma el caso normal: qué priorizar, qué se estudia con esfuerzo mínimo
    y qué queda sin cubrir.
    """
    # Caso 1: no había nada pendiente que cubrir
    if not seleccionadas and not descartadas_o_reducidas:
        return "No hay evaluaciones pendientes por cubrir."

    # Caso 2: el estudiante no tiene horas para estudiar
    if horas_disponibles <= 0:
        return "No hay horas disponibles; no es posible cubrir ninguna evaluación."

    # Separar las que quedaron con esfuerzo mínimo de las que quedaron sin horas
    reducidas = [item for item in descartadas_o_reducidas if item["estado"] == "reducida"]
    descartadas = [item for item in descartadas_o_reducidas if item["estado"] == "descartada"]

    partes: list[str] = []
    if seleccionadas:
        # "seleccionadas" ya viene ordenada por porcentaje por hora, de mayor a menor
        prioridades = ", ".join(f"{i['materia']} ({i['porcentaje']:g}%)" for i in seleccionadas)
        partes.append(f"Prioriza {prioridades}.")
    else:
        # Caso 3: hay horas, pero ninguna evaluación cabe completa
        partes.append("Las horas disponibles no alcanzan para cubrir completa ninguna evaluación.")
    if reducidas:
        partes.append(f"Con esfuerzo mínimo: {', '.join(i['materia'] for i in reducidas)}.")
    if descartadas:
        partes.append(f"Sin cubrir: {', '.join(i['materia'] for i in descartadas)}.")
    return " ".join(partes)


def modo_rescate(
    evaluaciones: list[dict[str, Any]],
    horas_totales_disponibles: float,
) -> dict[str, Any]:
    """Elige qué evaluaciones cubrir cuando no alcanza el tiempo, para maximizar la nota.

    Algoritmo Greedy:
      1. Cada evaluación 'cuesta' sus horas_restantes y 'vale' su porcentaje.
      2. Se ordenan por porcentaje por hora (de mayor a menor); a igual valor,
         gana la que se entrega antes
      3. Se recorre ese orden y se cubre cada evaluación que quepa completa en
         las horas que quedan; si no cabe, se salta y se sigue con la siguiente
         (una más pequeña sí puede caber)
      4. Las horas sobrantes se reparten entre las no cubiertas como esfuerzo
         mínimo ('reducida'); eso NO suma al porcentaje cubierto

    Importante: esta función no recibe la fecha de hoy, así que el llamador debe
    enviar solo evaluaciones vigentes (con entrega futura)

    Retorna:
      seleccionadas            -> evaluaciones cubiertas completas, en orden de prioridad
      descartadas_o_reducidas  -> las demás, con 0 h (descartada) o parte de las horas (reducida)
      porcentaje_cubierto      -> suma del porcentaje de las evaluaciones cubiertas
      horas_usadas             -> horas asignadas en total (cubiertas + reducidas)
      horas_disponibles        -> horas con las que se contaba
      recomendacion            -> mensaje de resumen para el estudiante
    """
    # Normalizar las horas: un valor negativo se trata como 0 para no romper la lógica
    horas_disponibles = max(0.0, float(horas_totales_disponibles))
    horas_libres = horas_disponibles

    # Reunir las materias candidatas. Se omiten las marcadas como completadas y
    # las que ya no tienen horas por estudiar: no hay nada que rescatar en ellas
    candidatas: list[tuple[Evaluacion, date]] = []

    for datos in evaluaciones:
        if int(datos.get("completada", 0)):
            continue
        ev = a_evaluacion(datos)
        if ev.horas_restantes <= EPS:
            continue
        candidatas.append((ev, date.fromisoformat(ev.fecha_entrega)))

    # El '-' invierte el porcentaje por hora para que quede de mayor a menor; 
    # los empates se resuelven por fecha de entrega más cercana y, si persiste el empate, por id
    candidatas.sort(key=lambda par: (-calcular_porcentaje_por_hora(par[0]), par[1], par[0].id))

    # Se cubre toda evaluación que quepa completa y las que no caben se apartan
    seleccionadas: list[dict[str, Any]] = []
    no_cubiertas: list[Evaluacion] = []
    porcentaje_cubierto = 0.0

    for ev, _ in candidatas:
        if ev.horas_restantes <= horas_libres + EPS:
            seleccionadas.append(crear_item_rescate(ev, ev.horas_restantes, "cubierta"))
            horas_libres = max(0.0, horas_libres - ev.horas_restantes)
            porcentaje_cubierto += ev.porcentaje
        else:
            no_cubiertas.append(ev)

    # Repartir las horas sobrantes como esfuerzo mínimo. Como cada
    # evaluación no cubierta no cupo completa, las horas que sobran siempre son
    # menores que las que necesita; min() evita pasarse en cualquier caso
    descartadas_o_reducidas: list[dict[str, Any]] = []

    for ev in no_cubiertas:
        horas_minimas = min(ev.horas_restantes, horas_libres)
        if horas_minimas > EPS:
            descartadas_o_reducidas.append(crear_item_rescate(ev, horas_minimas, "reducida"))
            horas_libres = max(0.0, horas_libres - horas_minimas)
        else:
            descartadas_o_reducidas.append(crear_item_rescate(ev, 0.0, "descartada"))

    # Armar el resultado. Las horas usadas son lo disponible menos lo que sobró sin asignar
    horas_usadas = horas_disponibles - horas_libres
    return {
        "seleccionadas": seleccionadas,
        "descartadas_o_reducidas": descartadas_o_reducidas,
        "porcentaje_cubierto": round(porcentaje_cubierto, 2),
        "horas_usadas": round(horas_usadas, 2),
        "horas_disponibles": round(horas_disponibles, 2),
        "recomendacion": construir_recomendacion_rescate(
            seleccionadas, descartadas_o_reducidas, horas_disponibles
        ),
    }