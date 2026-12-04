<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/kronova-logotipo-negativo.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/kronova-logotipo.svg">
    <img alt="Kronova" src="assets/kronova-logotipo.svg" width="280">
  </picture>

  <p><strong>Planificador de estudio con análisis de rendimiento académico</strong></p>
  <p>Proyecto Final · Módulo 1 de Python · Samsung Innovation Campus 2026</p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.12+-25285F?style=flat-square&logo=python&logoColor=F6F7FC" alt="Python 3.12+">
    <img src="https://img.shields.io/badge/Streamlit-App_Web-3F5B9B?style=flat-square&logo=streamlit&logoColor=F6F7FC" alt="Streamlit">
    <img src="https://img.shields.io/badge/SQLite-Persistencia_Local-25285F?style=flat-square&logo=sqlite&logoColor=F6F7FC" alt="SQLite">
    <img src="https://img.shields.io/badge/Pandas_%26_Matplotlib-Analítica-3F5B9B?style=flat-square&logo=pandas&logoColor=F6F7FC" alt="Pandas y Matplotlib">
    <img src="https://img.shields.io/badge/Docker-Listo_para_despliegue-6FA8E8?style=flat-square&logo=docker&logoColor=1E2150" alt="Docker">
  </p>
</div>

---

## Qué resuelve Kronova

Los calendarios tradicionales son agendas pasivas: te recuerdan **cuándo** tienes un examen, pero no te dicen **cómo repartir tus horas**, **con qué técnica estudiar** ni **qué hacer cuando te atrasas y el tiempo ya no alcanza**.

**Kronova** une planificación adaptativa y análisis estadístico real en una sola aplicación web (100 % Python, sin cajas negras ni Machine Learning fuera de alcance):

- **Planifica y reajusta automáticamente:** distribuye bloques de estudio por prioridad (valor porcentual, urgencia y dificultad) y recalcula el plan completo si fallas un día.
- **Modo Rescate (algoritmo Greedy):** cuando el tiempo disponible no alcanza para todo, prioriza las evaluaciones con mayor rendimiento de nota por hora invertida.
- **Recomienda cómo estudiar:** adapta modalidad, técnica y método según el área de la materia, el tipo de evaluación y su dificultad.
- **Analítica en dos capas:** cruza **20.000 registros académicos reales** con **tu propio historial en SQLite** para comparar tus hábitos contra el Top 20 %, simular escenarios «¿Qué pasa si...?» y detectar tus horas de mayor eficiencia.

---

## Funcionalidades principales

| Vista | Qué ofrece al estudiante |
| :--- | :--- |
| **Ingreso y cuentas** | Registro e inicio de sesión con contraseñas cifradas (`PBKDF2-SHA256` con sal) y 4 perfiles demo precargados. |
| **Perfil y evaluaciones** | Índice de carga semanal (con acceso directo a Modo Rescate), ajuste de disponibilidad, CRUD completo de evaluaciones, barras de progreso visual, registro de calificaciones (`0–20`) con promedio ponderado acumulado por materia y recomendación de método por evaluación. |
| **Calendario y reajuste** | Cronograma diario priorizado, reajuste automático ante días incumplidos, registro de sesiones reales y exportación a **Google/Apple Calendar (`.ics`)**, **Excel (`.csv`)** y **Reporte semanal imprimible a PDF (`.html`)**. |
| **Modo Rescate** | Optimización Greedy bajo restricción de horas: separa evaluaciones cubiertas, de esfuerzo mínimo y sin cubrir, mostrando el porcentaje total de nota asegurado. |
| **Panel de análisis** | 7 pestañas: **Simulador «¿Qué pasa si...?» y Benchmark Top 20 %**, Resumen estadístico, Rendimiento por curso, Horas y asistencia, Métodos y dificultad, Rangos de rendimiento y **Tu eficiencia horaria personal**. |
| **Identidad y accesibilidad** | Modo claro y modo oscuro con logotipo adaptativo, diseño responsivo para escritorio y móvil, e interacciones táctiles con soporte para `prefers-reduced-motion`. |

---

## Estrategia de datos (2 capas)

1. **Capa poblacional (Kaggle):** *Exam Score Prediction Dataset* (`20.000` registros × `14` columnas tras limpieza en `src/data_loader.py` con columna derivada `performance_band`: `Bajo`, `Medio`, `Alto`).  
   Fuente: [Exam Score Prediction Dataset (Kaggle)](https://www.kaggle.com/datasets/kundanbedmutha/exam-score-prediction-dataset).
2. **Capa personalizada (SQLite):** `data/kronova.db` con 4 tablas relacionales (`estudiantes`, `materias`, `evaluaciones`, `sesiones_estudio`) e integridad referencial (`PRAGMA foreign_keys = ON`, `ON DELETE CASCADE`).

### Muestra de visualizaciones generadas

| Métodos de estudio y dificultad | Eficiencia horaria personalizada |
| :---: | :---: |
| ![Métodos y dificultad](outputs/03_metodos_dificultad.png) | ![Eficiencia horaria](outputs/05_eficiencia_horaria.png) |

---

## Inicio rápido

### Opción 1 · Ejecución local (Python 3.12+)

```bash
# 1. Clonar el repositorio y entrar a la carpeta
git clone https://github.com/profesor006-cpu/kairoz-planificador-de-estudio-con-medici-n-de-rendimiento.git
cd kairoz-planificador-de-estudio-con-medici-n-de-rendimiento

# 2. (Opcional) Crear y activar entorno virtual
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Levantar la aplicación web
streamlit run app.py
```

### Opción 2 · Ejecución con Docker (1 solo contenedor)

```bash
docker compose up --build
```

En ambos casos, abre **`http://localhost:8501`** en tu navegador.  
El volumen `./data:/app/data` en `docker-compose.yaml` conserva la base de datos SQLite al reiniciar el contenedor.

---

## Perfiles de demostración precargados

Al iniciar por primera vez, Kronova crea automáticamente `data/kronova.db` con 4 cuentas listas para probar (contraseña común: **`123456Y`**):

| Estudiante | Correo | Carrera | Disponibilidad | Franja más eficiente |
| :--- | :--- | :--- | :---: | :---: |
| Camila Rojas | `camila@example.com` | Ingeniería en Sistemas | 3.5 h / día | Mañana |
| Mateo Vargas | `mateo@example.com` | Ciencia de Datos | 2.5 h / día | Noche |
| Valentina Díaz | `valentina@example.com` | Administración | 3.0 h / día | Tarde |
| Diego Morales | `diego@example.com` | Ingeniería Industrial | 2.0 h / día | Mañana |

---

## Arquitectura del repositorio

```text
kronova/
├── .streamlit/
│   └── config.toml                 # Tema oficial de Kronova y configuración del cliente
├── assets/                         # Logotipos e isotipos SVG (claro y negativo)
├── data/
│   ├── exam_scores_raw.csv         # Dataset crudo de Kaggle (20.000 registros)
│   ├── clean_data.csv              # Dataset limpio con columna performance_band
│   └── kronova.db                  # Base SQLite local (autogenerada, ignorada por Git)
├── docs/
│   └── CONTRATOS_DE_DATOS.md       # Contratos exactos entre módulos y esquema SQLite
├── outputs/                        # 5 gráficas PNG generadas con Matplotlib
├── src/
│   ├── __init__.py
│   ├── analytics.py                # KPIs, 5 gráficas, simulador y benchmark Top 20 %
│   ├── auth.py                     # Registro, login y hashing PBKDF2-SHA256
│   ├── data_loader.py              # Limpieza, validación de rangos y carga con Pandas
│   ├── database.py                 # Persistencia SQLite (4 tablas, CRUD y seed demo)
│   ├── planner.py                  # POO, recomendación de método, calendario, reajuste y Modo Rescate
│   └── theme.py                    # Sistema visual claro/oscuro e interacciones táctiles CSS
├── app.py                          # Aplicación web principal en Streamlit
├── main.py                         # Punto de entrada CLI para pruebas de integración
├── Dockerfile                      # Imagen Python 3.12-slim en puerto 8501
├── docker-compose.yaml             # Despliegue local con volumen persistente en ./data
├── requirements.txt                # Dependencias del proyecto
└── README.md
```

---

## Identidad visual

Definida bajo una paleta fría, tipografía geométrica + técnica (`Bricolage Grotesque` + `IBM Plex Sans`) y tono directo, calmado y en «tú» (sin emojis en interfaz ni colores alarmistas):

| Token | Hex | Uso |
| :--- | :---: | :--- |
| Índigo medianoche | `#25285F` | Color primario, títulos y fondo en modo oscuro |
| Azul pizarra | `#3F5B9B` | Series secundarias, textos auxiliares y bordes oscuros |
| Violeta niebla | `#8E8CD8` | Series de apoyo y gráficos |
| Azul glaciar | `#6FA8E8` | Acento puntual, foco, barras de progreso y botones en modo oscuro |
| Blanco escarcha | `#F6F7FC` | Fondo principal en modo claro y texto en modo oscuro |
| Superficie clara | `#DCDDF2` | Barra lateral, inputs y bordes suaves |

---

## Flujo de trabajo en Git

- **`main`:** rama estable reservada para hitos y entrega final.
- **`develop`:** rama de integración donde convergen todas las funcionalidades probadas.
- **Ramas de trabajo:** `feat/data-cleaning`, `feat/analytics`, `planner`, `feat/UI`, `feat/database`, `feat/docker`, `feat/ui-polish`, `feat/demo-extras`, `feat/executive-features`.

---

## Equipo Kronova (SIC 2026)

| Integrante | Rol y módulos principales |
| :--- | :--- |
| **Juan (`Jcosmic`)** | Liderazgo técnico, arquitectura, contratos de datos, módulo de analítica (`src/analytics.py`), simulador/benchmark, pulido táctil, exportación (`.ics`/`.csv`/HTML) e integración. |
| **Jose Quintana** | Motor del planificador (`src/planner.py`: métodos, calendario, reajuste y Modo Rescate), interfaz base en Streamlit (`app.py`), autenticación (`src/auth.py`) y sistema visual (`src/theme.py`, SVGs). |
| **Yosgluis** | Esquema relacional ampliado y CRUD completo en SQLite (`src/database.py`), contenedorización (`Dockerfile` y `docker-compose.yaml` con volumen persistente). |
| **Sonia (`Eveligret`)** | Exploración, validación y limpieza del dataset poblacional (`src/data_loader.py` / `data/clean_data.csv`), documentación y presentación del proyecto. |
