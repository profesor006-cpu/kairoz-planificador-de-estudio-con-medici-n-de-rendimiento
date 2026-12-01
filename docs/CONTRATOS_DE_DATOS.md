# Contratos de Datos — Proyecto Kronova (SIC 2026)

Este documento define los **formatos exactos de entrada, salida y tablas** entre los módulos de Kronova para que todo el equipo (Juan, Sonia, Jose y Yosgluis) pueda programar en paralelo desde el Día 1 usando datos de prueba (*mocks*) sin bloqueos ni conflictos de integración.

---

## 1. Contrato de Datos del Dataset Limpio (`src/data_loader.py`)
**Responsable:** Sonia → **Consume:** Juan (`analytics.py`) y Yosgluis (`app.py`)

* **Archivo crudo:** `data/exam_scores_raw.csv` (*Exam Score Prediction Dataset* de Kaggle)
* **Archivo limpio de salida:** `data/clean_data.csv`

### Columnas exactas de `data/clean_data.csv`
Todas las columnas deben estar en **minúsculas (`snake_case`)**, sin espacios laterales y con tipos validados:

| Columna | Tipo | Rango / Valores esperados | Notas de limpieza |
| :--- | :--- | :--- | :--- |
| `student_id` | `int` / `str` | Único | Sin duplicados |
| `age` | `int` | `15` – `35` | Validar enteros positivos |
| `gender` | `str` | `"male"`, `"female"`, `"other"` | Normalizar a minúsculas |
| `course` | `str` | Nombre del curso/materia | Limpiar espacios (`strip`) |
| `study_hours` | `float` | `>= 0.0` | Redondear a 2 decimales |
| `class_attendance` | `float` | `0.0` – `100.0` | Porcentaje de asistencia |
| `internet_access` | `str` | `"yes"`, `"no"` | Normalizar a minúsculas |
| `sleep_hours` | `float` | `0.0` – `24.0` | Validar rango lógico |
| `sleep_quality` | `str` | `"poor"`, `"average"`, `"good"` | Normalizar a minúsculas |
| `study_method` | `str` | `"coaching"`, `"online videos"`, `"self-study"`, `"group study"`, `"mixed"` | Normalizar a minúsculas |
| `facility_rating` | `str` | `"low"`, `"medium"`, `"high"` | Normalizar a minúsculas |
| `exam_difficulty` | `str` | `"easy"`, `"moderate"`, `"hard"` | Normalizar a minúsculas |
| `exam_score` | `float` | `0.0` – `100.0` | Nota final del examen |
| `performance_band` *(derivada)* | `str` | `"Bajo"` (< 60), `"Medio"` (60–79.9), `"Alto"` (>= 80) | Columna calculada por Sonia |

### Funciones obligatorias en `src/data_loader.py`
```python
def limpiar_dataset(
    ruta_crudo: str = "data/exam_scores_raw.csv",
    ruta_salida: str = "data/clean_data.csv"
) -> pd.DataFrame:
    """Carga el CSV crudo, elimina duplicados/nulos, valida rangos, crea performance_band y guarda clean_data.csv."""

def cargar_datos(ruta: str = "data/clean_data.csv") -> pd.DataFrame:
    """Devuelve el DataFrame limpio listo para usar en analytics.py y app.py."""
```

---

## 2. Contrato de Base de Datos SQLite (`src/database.py`)
**Responsable:** Juan (esquema + seed) / Yosgluis (conexión en Streamlit)  
**Archivo de BD:** `data/kronova.db`

### Esquema de tablas (3 tablas)

```sql
CREATE TABLE IF NOT EXISTS estudiantes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    carrera TEXT NOT NULL,
    horas_disponibles_dia REAL NOT NULL DEFAULT 3.0,
    franja_preferida TEXT NOT NULL DEFAULT 'Mañana', -- 'Mañana' | 'Tarde' | 'Noche'
    es_demo INTEGER NOT NULL DEFAULT 0               -- 1 = precargado demo, 0 = usuario real
);

CREATE TABLE IF NOT EXISTS evaluaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estudiante_id INTEGER NOT NULL,
    materia TEXT NOT NULL,
    tipo TEXT NOT NULL,               -- 'Examen' | 'Proyecto' | 'Taller' | 'Exposición'
    fecha_entrega TEXT NOT NULL,      -- Formato ISO: 'YYYY-MM-DD'
    porcentaje REAL NOT NULL,         -- 1.0 a 100.0
    dificultad INTEGER NOT NULL,      -- 1 (muy fácil) a 5 (muy difícil)
    horas_estimadas REAL NOT NULL,    -- Horas necesarias para prepararla
    horas_completadas REAL NOT NULL DEFAULT 0.0,
    completada INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id)
);

CREATE TABLE IF NOT EXISTS sesiones_estudio (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estudiante_id INTEGER NOT NULL,
    evaluacion_id INTEGER,
    fecha TEXT NOT NULL,              -- Formato ISO: 'YYYY-MM-DD'
    franja_horaria TEXT NOT NULL,     -- 'Mañana' | 'Tarde' | 'Noche'
    duracion_horas REAL NOT NULL,
    metodo_usado TEXT NOT NULL,       -- 'coaching' | 'online videos' | 'self-study' | 'group study' | 'mixed'
    eficiencia INTEGER NOT NULL,      -- 1 (baja) a 5 (muy alta)
    cumplida INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id),
    FOREIGN KEY (evaluacion_id) REFERENCES evaluaciones(id)
);
```

### Funciones obligatorias en `src/database.py`
```python
def inicializar_db(ruta_db: str = "data/kronova.db") -> None: ...
def cargar_datos_demo(ruta_db: str = "data/kronova.db") -> None: ... # Inserta 3–5 estudiantes demo si la BD está vacía
def obtener_estudiantes() -> list[dict]: ...
def crear_estudiante(nombre: str, carrera: str, horas_disponibles_dia: float, franja_preferida: str) -> int: ...
def obtener_evaluaciones(estudiante_id: int) -> list[dict]: ...
def guardar_evaluacion(estudiante_id: int, evaluacion: dict) -> int: ...
def registrar_sesion(estudiante_id: int, sesion: dict) -> int: ...
def obtener_sesiones_df(estudiante_id: int) -> pd.DataFrame: ...
```

---

## 3. Contrato del Motor del Planificador (`src/planner.py`)
**Responsable:** Jose → **Consume:** Yosgluis (`app.py`) y Juan (`main.py`)

### Formato estándar de una Evaluación (entrada)
```json
{
  "id": 1,
  "materia": "Cálculo II",
  "tipo": "Examen",
  "fecha_entrega": "2026-12-05",
  "porcentaje": 30.0,
  "dificultad": 4,
  "horas_estimadas": 8.0,
  "horas_completadas": 2.0
}
```

### Funciones / métodos obligatorios en `src/planner.py`

1. **Recomendación de método de estudio:**
```python
def recomendar_metodo(materia: str, dificultad: int, tipo: str) -> dict:
    """
    Retorna:
    {
        "area": "Ciencias naturales"
        "modalidad": "mixed", # Alineado al dataset: coaching | online videos | self-study | group study | mixed
        "tecnica": "Pomodoro (25/5) + Práctica guiada y Active Recall",
        "metodo": "Resumenes y sintesis"
        "motivo": "Para evaluaciones de dificultad alta (4-5), combinar práctica activa y guía reduce bloqueos."
    }
    """
```

2. **Generación de calendario priorizado:**
```python
def generar_calendario(
    evaluaciones: list[dict],
    horas_por_dia: float,
    fecha_inicio: str  # 'YYYY-MM-DD'
) -> list[dict]:
    """
    Retorna lista ordenada por fecha de bloques diarios:
    [
        {
            "fecha": "2026-11-28",
            "evaluacion_id": 1,
            "materia": "Cálculo II",
            "horas_asignadas": 2.0,
            "prioridad": 8.75,
            "metodo": {"modalidad": "mixed", "tecnica": "...", "motivo": "..."},
            "estado": "pendiente"
        }
    ]
    """
```

3. **Reajuste automático ante incumplimiento:**
```python
def reajustar_calendario(
    evaluaciones: list[dict],
    fecha_incumplida: str,   # 'YYYY-MM-DD' que no se pudo estudiar
    horas_por_dia: float
) -> dict:
    """
    Retorna:
    {
        "calendario": [...],          # Nuevo calendario recalculado desde el día siguiente
        "horas_pendientes": 12.0,
        "horas_disponibles": 10.0,
        "requiere_modo_rescate": True,
        "alerta": "El tiempo restante no alcanza para cubrir todas las horas; se recomienda activar Modo Rescate."
    }
    """
```

4. **Modo Rescate (Greedy / Programación Dinámica):**
```python
def modo_rescate(
    evaluaciones: list[dict],
    horas_totales_disponibles: float
) -> dict:
    """
    Maximiza el porcentaje de nota recuperable con las horas disponibles (tipo Mochila 0/1 o Greedy).
    Retorna:
    {
        "seleccionadas": [...],          # Evaluaciones priorizadas con horas asignadas
        "descartadas_o_reducidas": [...],# Evaluaciones que quedan fuera o con esfuerzo mínimo
        "porcentaje_cubierto": 80.0,     # Suma de % de valor asegurado
        "horas_usadas": 9.5,
        "horas_disponibles": 10.0,
        "recomendacion": "Prioriza Cálculo II (30%) y Física (25%)..."
    }
    """
```

---

## 4. Contrato del Módulo de Análisis (`src/analytics.py`)
**Responsable:** Juan → **Consume:** Yosgluis (`app.py`) y Sonia (gráficos PNG para PPT/Word)

Todas las funciones de gráficos devuelven un objeto `matplotlib.figure.Figure` (para mostrar directo en Streamlit con `st.pyplot(fig)`) y, si `guardar=True`, exportan el PNG en `outputs/`.

```python
def resumen_general(df: pd.DataFrame) -> dict:
    """
    Retorna KPIs clave para tarjetas de Streamlit y conclusiones del Word/PPT:
    {
        "total_registros": 20000,
        "nota_promedio": 62.5,
        "mejor_metodo": "coaching",
        "curso_mas_dificil": "...",
        "corr_horas_nota": 0.72,
        "corr_asistencia_nota": 0.45
    }
    """

def graficar_rendimiento_por_curso(df: pd.DataFrame, guardar: bool = True): ...
    # Exporta: outputs/01_rendimiento_cursos.png

def graficar_horas_y_asistencia(df: pd.DataFrame, guardar: bool = True): ...
    # Exporta: outputs/02_horas_asistencia.png

def graficar_metodos_y_dificultad(df: pd.DataFrame, guardar: bool = True): ...
    # Exporta: outputs/03_metodos_dificultad.png

def graficar_rangos_rendimiento(df: pd.DataFrame, guardar: bool = True): ...
    # Exporta: outputs/04_rangos_rendimiento.png

def graficar_eficiencia_horaria(sesiones_df: pd.DataFrame, guardar: bool = True): ...
    # Alimentado por SQLite (sesiones_estudio) -> Exporta: outputs/05_eficiencia_horaria.png
```
