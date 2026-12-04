"""Persistencia local en SQLite (sqlite3) y datos de demostración para Kronova.

Autores: Jcosmic

"""

from __future__ import annotations

import os
import sqlite3
from typing import Any

import pandas as pd

DEFAULT_DB_PATH = "data/kronova.db"


def _conectar(ruta_db: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    # Realiza conexión con la base de datos
    os.makedirs(os.path.dirname(ruta_db) or ".", exist_ok=True)
    conn = sqlite3.connect(ruta_db)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def inicializar_db(ruta_db: str = DEFAULT_DB_PATH) -> None:
    """Crea las tablas principales de Kronova si aún no existen."""
    with _conectar(ruta_db) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS estudiantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                correo TEXT NOT NULL UNIQUE,
                hash_contrasena TEXT NOT NULL,
                carrera TEXT NOT NULL,
                horas_disponibles_dia REAL NOT NULL DEFAULT 3.0,
                franja_preferida TEXT NOT NULL DEFAULT 'Mañana',
                es_demo INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS materias(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                estudiante_id INTEGER NOT NULL,
                nombre TEXT NOT NULL,
                prioridad INTEGER NOT NULL,

                UNIQUE(estudiante_id, nombre),
                FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS evaluaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                estudiante_id INTEGER NOT NULL,
                materia_id INTEGER NOT NULL,
                tipo TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                fecha_entrega TEXT NOT NULL,
                porcentaje REAL NOT NULL,
                calificacion REAL CHECK((calificacion >= 0.00 AND calificacion <= 20.00) OR (calificacion >= 0.00 AND calificacion <= 10.00)), -- considerar nota entre 0 y 10 o 0 y 20
                dificultad INTEGER NOT NULL,
                horas_estimadas REAL NOT NULL,
                horas_completadas REAL NOT NULL DEFAULT 0.0,
                completada INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
                FOREIGN KEY (materia_id) REFERENCES materias(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS sesiones_estudio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                estudiante_id INTEGER NOT NULL,
                evaluacion_id INTEGER,
                fecha TEXT NOT NULL,
                franja_horaria TEXT NOT NULL,
                hora_inicio TEXT,
                hora_fin TEXT,
                duracion_horas REAL NOT NULL,
                metodo_usado TEXT NOT NULL,
                eficiencia INTEGER NOT NULL,
                cumplida BOOLEAN NOT NULL DEFAULT TRUE,
                FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
                FOREIGN KEY (evaluacion_id) REFERENCES evaluaciones(id) ON DELETE SET NULL
            );
            """
        )


def cargar_datos_demo(ruta_db: str = DEFAULT_DB_PATH) -> None:
    """Precarga 4 estudiantes de demostración con evaluaciones y sesiones si la BD está vacía."""
    inicializar_db(ruta_db)
    with _conectar(ruta_db) as conn:
        total = conn.execute("SELECT COUNT(*) FROM estudiantes").fetchone()[0]
        if total > 0:
            return

        # Import dentro de la función: src.auth importa este módulo y evita un import circular.
        from .auth import hashear_contrasena

        hash_demo = hashear_contrasena("123456Y")  # contraseña de los 4 perfiles demo
        estudiantes_demo = [
            ("Camila Rojas", "camila@example.com", hash_demo, "Ingeniería en Sistemas", 3.5, "Mañana", 1),
            ("Mateo Vargas", "mateo@example.com", hash_demo, "Ciencia de Datos", 2.5, "Noche", 1),
            ("Valentina Díaz", "valentina@example.com", hash_demo, "Administración", 3.0, "Tarde", 1),
            ("Diego Morales", "diego@example.com", hash_demo, "Ingeniería Industrial", 2.0, "Mañana", 1),
        ]
        cur = conn.cursor()
        ids: list[int] = []
        for est in estudiantes_demo:
            cur.execute(
                """
                INSERT INTO estudiantes (
                    nombre, correo, hash_contrasena, carrera,
                    horas_disponibles_dia, franja_preferida, es_demo
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                est,
            )
            ids.append(cur.lastrowid)

        materias_demo = [
            # Camila (ids[0])
            (ids[0], "Cálculo II", 5),
            (ids[0], "Programación en Python", 4),
            (ids[0], "Física I", 3),

            # Mateo (ids[1])
            (ids[1], "Estadística Aplicada", 5),
            (ids[1], "Bases de Datos", 4),

            # Valentina (ids[2])
            (ids[2], "Finanzas Corporativas", 5),
            (ids[2], "Marketing Digital", 3),

            # Diego (ids[3])
            (ids[3], "Investigación de Operaciones", 5),
            (ids[3], "Control de Calidad", 3),
        ]

        mapa_materias:dict[tuple[int, str], int] = {}
        for estudiante_id, nombre_materia, prioridad in materias_demo:
            cur.execute(
                """
                INSERT INTO materias(estudiante_id, nombre, prioridad)
                VALUES(?, ?, ?)
                """,
                (estudiante_id, nombre_materia, prioridad)
            )
            mapa_materias[(estudiante_id, nombre_materia)] =int(cur.lastrowid)

        evaluaciones_demo = [
            # Camila (id 1)
            (ids[0], mapa_materias[(ids[0], "Cálculo II")], "Examen", "Examen de Cálculo II", "2026-12-05", 30.0, None, 5, 8.0, 2.0, 0),
            (ids[0], mapa_materias[(ids[0], "Programación en Python")], "Proyecto", "Proyecto de Programación en Python", "2026-12-08", 25.0, None, 4, 6.0, 1.5, 0),
            (ids[0], mapa_materias[(ids[0], "Física I")], "Taller", "Taller de Física I", "2026-12-03", 15.0, None, 3, 4.0, 1.0, 0),

            # Mateo (id 2)
            (ids[1], mapa_materias[(ids[1], "Estadística Aplicada")], "Examen", "Examen de Estadística Aplicada", "2026-12-04", 35.0, None, 4, 7.0, 1.0, 0),
            (ids[1], mapa_materias[(ids[1], "Bases de Datos")], "Proyecto", "Proyecto de Bases de Datos", "2026-12-07", 30.0, None, 3, 5.0, 0.0, 0),

            # Valentina (id 3)
            (ids[2], mapa_materias[(ids[2], "Finanzas Corporativas")], "Examen", "Examen de Finanzas Corporativas", "2026-12-06", 40.0, None, 4, 6.0, 2.0, 0),
            (ids[2], mapa_materias[(ids[2], "Marketing Digital")], "Exposición", "Exposición de Marketing Digital", "2026-12-04", 20.0, None, 2, 3.0, 1.0, 0),

            # Diego (id 4)
            (ids[3], mapa_materias[(ids[3], "Investigación de Operaciones")], "Examen", "Examen de Investigación de Operaciones", "2026-12-03", 35.0, None, 5, 8.0, 0.5, 0),
            (ids[3], mapa_materias[(ids[3], "Control de Calidad")], "Taller", "Taller de Control de Calidad", "2026-12-05", 25.0, None, 3, 4.0, 0.0, 0),
        ]
        cur.executemany(
            """
            INSERT INTO evaluaciones
                (estudiante_id, materia_id, tipo, descripcion, fecha_entrega, porcentaje, calificacion, dificultad,
                 horas_estimadas, horas_completadas, completada)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            evaluaciones_demo,
        )

        sesiones_demo = [
            # Sesiones de Camila (mejor eficiencia en Mañana)
            (ids[0], 1, "2026-11-22", "Mañana", "08:00", "10:00", 2.0, "mixed", 5, 1),
            (ids[0], 2, "2026-11-23", "Mañana", "09:00", "10:30", 1.5, "online videos", 4, 1),
            (ids[0], 3, "2026-11-24", "Tarde", "15:00", "16:00", 1.0, "group study", 3, 1),
            (ids[0], 1, "2026-11-25", "Noche", "20:00", "21:30", 1.5, "self-study", 2, 1),

            # Sesiones de Mateo (mejor eficiencia en Noche)
            (ids[1], 4, "2026-11-23", "Mañana", "08:30", "09:30", 1.0, "self-study", 2, 1),
            (ids[1], 4, "2026-11-24", "Tarde", "16:00", "17:30", 1.5, "online videos", 3, 1),
            (ids[1], 5, "2026-11-25", "Noche", "20:00", "22:00", 2.0, "mixed", 5, 1),

            # Sesiones de Valentina (mejor eficiencia en Tarde)
            (ids[2], 6, "2026-11-23", "Tarde", "14:00", "16:00", 2.0, "coaching", 5, 1),
            (ids[2], 7, "2026-11-24", "Mañana", "10:00", "11:00", 1.0, "group study", 3, 1),
            (ids[2], 6, "2026-11-25", "Noche", "19:30", "20:30", 1.0, "self-study", 2, 1),

            # Sesiones de Diego (mejor eficiencia en Mañana)
            (ids[3], 8, "2026-11-24", "Mañana", "07:30", "09:00", 1.5, "coaching", 4, 1),
            (ids[3], 9, "2026-11-25", "Tarde", "15:00", "16:00", 1.0, "self-study", 3, 1),
        ]
        cur.executemany(
            """
            INSERT INTO sesiones_estudio
                (estudiante_id, evaluacion_id, fecha, franja_horaria, hora_inicio,
                 hora_fin, duracion_horas, metodo_usado, eficiencia, cumplida)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sesiones_demo,
        )


def obtener_estudiantes(ruta_db: str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Devuelve todos los estudiantes registrados como lista de diccionarios."""
    with _conectar(ruta_db) as conn:
        rows = conn.execute("SELECT * FROM estudiantes ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]


def crear_estudiante(
    nombre: str,
    correo: str,
    hash_contrasena: str,
    carrera: str,
    horas_disponibles_dia: float,
    franja_preferida: str = "Mañana",
    ruta_db: str = DEFAULT_DB_PATH,
) -> int:
    """Crea un estudiante nuevo y retorna su ID."""
    with _conectar(ruta_db) as conn:
        cur = conn.execute(
            """
            INSERT INTO estudiantes (
                nombre, correo, hash_contrasena, carrera,
                horas_disponibles_dia, franja_preferida, es_demo
            )
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (
                nombre.strip(),
                correo.strip().lower(),
                hash_contrasena,
                carrera.strip(),
                float(horas_disponibles_dia),
                franja_preferida,
            ),
        )
        return int(cur.lastrowid)

def obtener_estudiante_por_correo(
    correo: str, ruta_db: str = DEFAULT_DB_PATH
) -> dict[str, Any] | None:
    """Busca un estudiante por correo (sin distinguir mayúsculas). Retorna None si no existe."""
    with _conectar(ruta_db) as conn:
        row = conn.execute(
            "SELECT * FROM estudiantes WHERE correo = ?", (correo.strip().lower(),)
        ).fetchone()
        return dict(row) if row else None

def obtener_estudiante_por_id(id:int, ruta_db: str = DEFAULT_DB_PATH)->dict[str, Any] | None:
    # Retorna los datos de un estudiante, filtrando por su ID
    with _conectar(ruta_db) as conn:
        estudiante = conn.execute(
            """
            SELECT id, nombre, correo, carrera, horas_disponibles_dia, franja_preferida, es_demo
            FROM estudiantes
            WHERE id = ?;
            """,
            (id,)
        ).fetchone()

    return dict(estudiante) if estudiante else None

def eliminar_estudiante(id: int, ruta_db: str = DEFAULT_DB_PATH) -> bool:
    """Elimina un estudiante no demo de la base de datos (cascada en materias, evaluaciones y sesiones).

    Las cuentas de demostración (`es_demo = 1`) están protegidas y nunca se eliminan.
    Retorna True si se eliminó el registro o False si no existe o es cuenta demo.
    """
    with _conectar(ruta_db) as conn:
        cur = conn.execute(
            """
            DELETE FROM estudiantes
            WHERE id = ? AND es_demo = 0
            """,
            (id,),
        )
        return cur.rowcount > 0

def obtener_o_crear_materia(
    estudiante_id: int,
    nombre: str,
    prioridad: int = 3,
    ruta_db: str = DEFAULT_DB_PATH,
) -> int:
    # Obtiene el ID de una materia del estudiante o la crea si no existe.
    nombre_limpio = nombre.strip()
    with _conectar(ruta_db) as conn:
        row = conn.execute(
            "SELECT id FROM materias WHERE estudiante_id = ? AND nombre = ?",
            (estudiante_id, nombre_limpio),
        ).fetchone()
        if row:
            return int(row["id"])

        cur = conn.execute(
            "INSERT INTO materias (estudiante_id, nombre, prioridad) VALUES (?, ?, ?)",
            (estudiante_id, nombre_limpio, int(prioridad)),
        )
        return int(cur.lastrowid)

def obtener_evaluaciones(
    estudiante_id: int, ruta_db: str = DEFAULT_DB_PATH
) -> list[dict[str, Any]]:
    """Retorna las evaluaciones de un estudiante con el nombre y prioridad de su materia"""
    with _conectar(ruta_db) as conn:
        rows = conn.execute(
            """
            SELECT e.*, m.nombre AS materia, m.prioridad AS prioridad_materia
            FROM evaluaciones e
            INNER JOIN materias m ON e.materia_id = m.id
            WHERE e.estudiante_id = ?
            ORDER BY e.fecha_entrega ASC
            """,
            (estudiante_id,),
        ).fetchall()
        return [dict(r) for r in rows]

def registrar_calificacion(ID_evaluacion: int, ID_estudiante:int, ID_materia, calificacion:float, ruta_db:str = DEFAULT_DB_PATH):
    # Registra la calificación de una evaluación
    with _conectar(ruta_db) as conn:
        conn.execute(
            """
            UPDATE evaluaciones
            SET calificacion = ? 
            WHERE id = ? AND estudiante_id = ? AND materia_id = ?
            """,
            (calificacion, ID_evaluacion, ID_estudiante, ID_materia)
        )

def actualizar_estado_evaluacion(ID_evaluacion:int, ID_estudiante:int, ID_materia:int, estado:int, ruta_db:str=DEFAULT_DB_PATH):
    # Actualiza el estado de una evaluación de 'Pendiente' a 'Completada'
    with _conectar(ruta_db) as conn:
        conn.execute(
            """
            UPDATE evaluaciones
            SET completada = ?
            WHERE id = ? AND estudiante_id = ? AND materia_id = ?
            """,
            (estado, ID_evaluacion, ID_estudiante, ID_materia)
        )

def eliminar_evaluacion(ID_evaluacion:int, ID_estudiante:int, ID_materia:int, ruta_db:str=DEFAULT_DB_PATH):
    # Elimina la evaluación de una materia
    with _conectar(ruta_db) as conn:
        conn.execute(
            """
            DELETE FROM evaluaciones
            WHERE id = ? AND estudiante_id = ? AND materia_id = ?
            """,
            (ID_evaluacion, ID_estudiante, ID_materia)
        )

def guardar_evaluacion(
    estudiante_id: int, evaluacion: dict[str, Any], ruta_db: str = DEFAULT_DB_PATH
) -> int:
    """Inserta una nueva evaluación para un estudiante y retorna su ID"""
    materia_id = evaluacion.get("materia_id")
    if materia_id is None:
        materia_id = obtener_o_crear_materia(
            estudiante_id,
            evaluacion["materia"],
            int(evaluacion.get("prioridad_materia", 3)),
            ruta_db=ruta_db,
        )

    with _conectar(ruta_db) as conn:
        cur = conn.execute(
            """
            INSERT INTO evaluaciones
                (estudiante_id, materia_id, tipo, descripcion, fecha_entrega,
                 porcentaje, calificacion, dificultad, horas_estimadas,
                 horas_completadas, completada)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                estudiante_id,
                int(materia_id),
                evaluacion["tipo"],
                evaluacion.get("descripcion", f"{evaluacion['tipo']} de {evaluacion.get('materia', '')}").strip(),
                evaluacion["fecha_entrega"],
                float(evaluacion["porcentaje"]),
                float(evaluacion["calificacion"]) if evaluacion.get("calificacion") is not None else None,
                int(evaluacion["dificultad"]),
                float(evaluacion["horas_estimadas"]),
                float(evaluacion.get("horas_completadas", 0.0)),
                int(evaluacion.get("completada", 0)),
            ),
        )
        return int(cur.lastrowid)


def registrar_sesion(
    estudiante_id: int, sesion: dict[str, Any], ruta_db: str = DEFAULT_DB_PATH
) -> int:
    """Registra una sesión de estudio (cumplida o no) y retorna su ID."""
    with _conectar(ruta_db) as conn:
        cur = conn.execute(
            """
            INSERT INTO sesiones_estudio
                (estudiante_id, evaluacion_id, fecha, franja_horaria, hora_inicio, hora_fin,
                 duracion_horas,metodo_usado, eficiencia, cumplida)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
           (
                estudiante_id,
                sesion.get("evaluacion_id"),
                sesion["fecha"],
                sesion["franja_horaria"],
                sesion.get("hora_inicio"),
                sesion.get("hora_fin"),
                float(sesion["duracion_horas"]),
                sesion["metodo_usado"],
                int(sesion["eficiencia"]),
                int(sesion.get("cumplida", 1)),
            ),
        )
        return int(cur.lastrowid)


def obtener_sesiones_df(
    estudiante_id: int | None = None, ruta_db: str = DEFAULT_DB_PATH
) -> pd.DataFrame:
    """Retorna las sesiones de estudio en un DataFrame de Pandas (de un estudiante o globales)."""
    with _conectar(ruta_db) as conn:
        if estudiante_id is not None:
            query = "SELECT * FROM sesiones_estudio WHERE estudiante_id = ? ORDER BY fecha ASC"
            return pd.read_sql_query(query, conn, params=(estudiante_id,))
        return pd.read_sql_query("SELECT * FROM sesiones_estudio ORDER BY fecha ASC", conn)


def actualizar_horas_completadas(
    evaluacion_id: int, horas: float, ruta_db: str = DEFAULT_DB_PATH
) -> None:
    """Suma horas estudiadas a una evaluación y la marca completada al alcanzar las horas estimadas."""
    with _conectar(ruta_db) as conn:
        conn.execute(
            """
            UPDATE evaluaciones
            SET horas_completadas = horas_completadas + ?,
                completada = CASE
                    WHEN horas_completadas + ? >= horas_estimadas THEN 1 ELSE completada
                END
            WHERE id = ?
            """,
            (float(horas), float(horas), evaluacion_id),
        )


def actualizar_disponibilidad_estudiante(
    estudiante_id: int,
    horas_disponibles_dia: float,
    franja_preferida: str,
    ruta_db: str = DEFAULT_DB_PATH,
) -> None:
    """Actualiza las horas diarias disponibles y la franja preferida de un estudiante."""
    with _conectar(ruta_db) as conn:
        conn.execute(
            """
            UPDATE estudiantes
            SET horas_disponibles_dia = ?, franja_preferida = ?
            WHERE id = ?
            """,
            (float(horas_disponibles_dia), franja_preferida, int(estudiante_id)),
        )


def obtener_materias(
    estudiante_id: int, ruta_db: str = DEFAULT_DB_PATH
) -> list[dict[str, Any]]:
    """Devuelve las materias de un estudiante ordenadas por prioridad descendente y nombre."""
    with _conectar(ruta_db) as conn:
        rows = conn.execute(
            """
            SELECT id, estudiante_id, nombre, prioridad
            FROM materias
            WHERE estudiante_id = ?
            ORDER BY prioridad DESC, nombre ASC
            """,
            (int(estudiante_id),),
        ).fetchall()
        return [dict(r) for r in rows]


def actualizar_evaluacion(
    evaluacion_id: int,
    estudiante_id: int,
    fecha_entrega: str,
    porcentaje: float,
    dificultad: int,
    horas_estimadas: float,
    descripcion: str,
    ruta_db: str = DEFAULT_DB_PATH,
) -> None:
    """Actualiza fecha, porcentaje, dificultad, horas estimadas y descripción de una evaluación."""
    with _conectar(ruta_db) as conn:
        conn.execute(
            """
            UPDATE evaluaciones
            SET fecha_entrega = ?,
                porcentaje = ?,
                dificultad = ?,
                horas_estimadas = ?,
                descripcion = ?
            WHERE id = ? AND estudiante_id = ?
            """,
            (
                fecha_entrega,
                float(porcentaje),
                int(dificultad),
                float(horas_estimadas),
                descripcion.strip(),
                int(evaluacion_id),
                int(estudiante_id),
            ),
        )
