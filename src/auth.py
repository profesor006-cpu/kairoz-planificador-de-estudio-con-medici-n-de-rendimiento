"""Autenticación de estudiantes (registro e ingreso) para Kronova.

Autor: Jose (rama feat/ui-streamlit)
Las contraseñas nunca se guardan en texto plano: se almacena un hash PBKDF2-SHA256 con sal
en la columna `hash_contrasena` con el formato `pbkdf2_sha256$iteraciones$sal$hash`.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
from typing import Any

from .database import crear_estudiante, obtener_estudiante_por_correo

PREFIJO = "pbkdf2_sha256"
ITERACIONES = 200_000
LONGITUD_MINIMA = 8
RE_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
FRANJAS = ("Mañana", "Tarde", "Noche")

# Claves de session_state que pertenecen a la sesión de un estudiante
CLAVES_SESION = ("estudiante", "seccion", "plan_reajustado")


def hashear_contrasena(contrasena: str) -> str:
    """Genera el hash con sal aleatoria. También lo usa cargar_datos_demo() en database.py."""
    sal = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, ITERACIONES)
    return f"{PREFIJO}${ITERACIONES}${sal.hex()}${digest.hex()}"


def verificar_contrasena(contrasena: str, almacenado: str) -> bool:
    """Compara la contraseña escrita contra el hash guardado (tiempo constante)."""
    try:
        prefijo, iteraciones, sal_hex, hash_hex = almacenado.split("$")
        if prefijo != PREFIJO:
            return False
        calculado = hashlib.pbkdf2_hmac(
            "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal_hex), int(iteraciones)
        )
        return hmac.compare_digest(calculado, bytes.fromhex(hash_hex))
    except (ValueError, AttributeError):
        return False


def _publico(estudiante: dict[str, Any]) -> dict[str, Any]:
    """Copia del estudiante sin el hash, para guardarla en session_state."""
    return {k: v for k, v in estudiante.items() if k != "hash_contrasena"}


def iniciar_sesion(correo: str, contrasena: str) -> tuple[dict[str, Any] | None, str]:
    """Valida las credenciales. Retorna (estudiante, "") si son correctas o (None, mensaje)."""
    correo = correo.strip().lower()
    if not correo or not contrasena:
        return None, "Escribe tu correo y tu contraseña para ingresar."
    estudiante = obtener_estudiante_por_correo(correo)
    if estudiante is None or not verificar_contrasena(contrasena, estudiante["hash_contrasena"]):
        return None, "No encontramos una cuenta con esos datos. Revisa tu correo y contraseña, o crea tu cuenta."
    return _publico(estudiante), ""


def validar_registro(
    nombre: str, correo: str, contrasena: str, confirmacion: str, carrera: str
) -> str:
    """Retorna un mensaje con el primer problema encontrado, o '' si los datos son válidos."""
    if len(nombre.strip()) < 2:
        return "Escribe tu nombre."
    if not RE_CORREO.match(correo.strip()):
        return "Revisa tu correo: parece que le falta algo."
    if len(carrera.strip()) < 2:
        return "Cuéntanos qué carrera estudias."
    if len(contrasena) < LONGITUD_MINIMA:
        return f"Tu contraseña necesita al menos {LONGITUD_MINIMA} caracteres."
    if contrasena != confirmacion:
        return "Las contraseñas no coinciden."
    return ""


def registrar_estudiante(
    nombre: str,
    correo: str,
    contrasena: str,
    confirmacion: str,
    carrera: str,
    horas_disponibles_dia: float,
    franja_preferida: str,
) -> tuple[dict[str, Any] | None, str]:
    """Crea la cuenta y devuelve el estudiante listo para iniciar sesión, o (None, mensaje)."""
    problema = validar_registro(nombre, correo, contrasena, confirmacion, carrera)
    if problema:
        return None, problema

    correo = correo.strip().lower()
    mensaje_duplicado = "Ya existe una cuenta con ese correo. Ingresa con tu contraseña."
    if obtener_estudiante_por_correo(correo) is not None:
        return None, mensaje_duplicado
    try:
        crear_estudiante(
            nombre, correo, hashear_contrasena(contrasena), carrera,
            horas_disponibles_dia, franja_preferida,
        )
    except sqlite3.IntegrityError:  # correo UNIQUE: carrera entre dos registros simultáneos
        return None, mensaje_duplicado

    estudiante = obtener_estudiante_por_correo(correo)
    return (_publico(estudiante), "") if estudiante else (None, "No pudimos crear tu cuenta. Inténtalo de nuevo.")
