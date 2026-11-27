"""Motor del Planificador de Estudio: POO, priorización, calendario, reajuste y Modo Rescate.

Autor base del contrato: Jcosmic
Ver especificación completa en docs/CONTRATOS_DE_DATOS.md (Sección 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class Evaluacion:
    """Representa una evaluación académica próxima del estudiante."""

    id: int
    materia: str
    tipo: str
    fecha_entrega: str  # Formato ISO: 'YYYY-MM-DD'
    porcentaje: float
    dificultad: int  # 1 a 5
    horas_estimadas: float
    horas_completadas: float = 0.0

    @property
    def horas_restantes(self) -> float:
        return max(0.0, self.horas_estimadas - self.horas_completadas)


def recomendar_metodo(dificultad: int, tipo: str) -> dict[str, str]:
    """Recomienda modalidad (alineada al dataset) y técnica de estudio según dificultad y tipo.

    TODO (rama feat/planner): refinar reglas según hallazgos del dataset y tipo de evaluación.
    """
    if dificultad >= 4:
        return {
            "modalidad": "mixed",
            "tecnica": "Pomodoro (25/5) + Práctica guiada y Active Recall",
            "motivo": "Para evaluaciones de dificultad alta (4-5), combinar práctica activa y guía mejora la retención.",
        }
    if dificultad == 3:
        return {
            "modalidad": "online videos",
            "tecnica": "Repaso espaciado + Ejercicios resueltos",
            "motivo": "Para dificultad media, reforzar conceptos con videos y ejercicios acelera la comprensión.",
        }
    return {
        "modalidad": "self-study",
        "tecnica": "Resúmenes breves + Mapas conceptuales",
        "motivo": "Para dificultad baja (1-2), el autoestudio estructurado es suficiente y eficiente.",
    }


def generar_calendario(
    evaluaciones: list[dict[str, Any]],
    horas_por_dia: float,
    fecha_inicio: str,
) -> list[dict[str, Any]]:
    """Genera un calendario priorizado día a día usando datetime y ordenamiento.

    TODO (rama feat/planner): implementar algoritmo completo de priorización y asignación diaria.
    """
    raise NotImplementedError("Pendiente de implementar en la rama feat/planner.")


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
