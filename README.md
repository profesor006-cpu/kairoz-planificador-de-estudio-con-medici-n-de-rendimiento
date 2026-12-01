# Kronova — Planificador de Estudio y Análisis de Rendimiento Académico

Proyecto Final del **Módulo 1 de Python (Samsung Innovation Campus 2026)**.

**Kronova** combina un planificador de estudio personalizado (con reajuste automático y *Modo Rescate*) con un módulo de análisis de datos en Pandas y Matplotlib para respaldar las recomendaciones de estudio y visualizar las horas de mayor eficiencia.

---

## Arquitectura y Estructura del Repositorio

```text
kronova/
├── data/                   # Dataset crudo, dataset limpio y kronova.db (autogenerada)
├── docs/
│   └── CONTRATOS_DE_DATOS.md  # Contratos exactos entre módulos y esquema SQLite
├── outputs/                # Gráficos PNG generados con Matplotlib
├── src/
│   ├── __init__.py
│   ├── data_loader.py      # Carga, validación y limpieza del dataset (Pandas)
│   ├── database.py         # Persistencia local en SQLite (sqlite3) + datos demo
│   ├── analytics.py        # Estadísticas descriptivas, correlaciones y gráficos
│   └── planner.py          # POO, calendario, métodos de estudio, reajuste y Modo Rescate
├── app.py                  # Interfaz principal en Streamlit (100% Python)
├── main.py                 # Punto de entrada CLI para pruebas e integración del pipeline
├── requirements.txt        # Dependencias de Python
└── README.md               # Documentación del proyecto
```

---

## Dataset Principal

* **Nombre:** Exam Score Prediction Dataset (Kaggle · 20,000 filas × 13 columnas)
* **Enlace:** https://www.kaggle.com/datasets/kundanbedmutha/exam-score-prediction-dataset
* **Ubicación esperada:** descargar el CSV y guardarlo como `data/exam_scores_raw.csv`.

---

## Instalación y Ejecución Local

1. Crear y activar un entorno virtual (opcional pero recomendado):
   ```bash
   python -m venv .venv
   # En Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   ```

2. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Inicializar la base de datos SQLite con perfiles de demostración y probar el pipeline CLI:
   ```bash
   python main.py
   ```

4. Levantar la aplicación web en Streamlit:
   ```bash
   streamlit run app.py
   ```

*(Próximamente: instrucciones de ejecución con Docker en el puerto `8501`.)*

---

## Flujo de Trabajo en GitHub

* `main`: rama estable para hitos y entrega final. **Nadie hace push directo a `main`.**
* `develop`: rama de integración del equipo. Todos los Pull Requests de las ramas `feat/*` se abren hacia `develop`.
* Ramas de trabajo:
  * `feat/data-cleaning`
  * `feat/analytics`
  * `feat/planner`
  * `feat/ui-streamlit`
  * `feat/docker`
  * `feat/database`

---

## Autoría y Equipo

* **Arquitectura inicial y repositorio:** Jcosmic
* **Equipo Kronova (SIC 2026):** Jcosmic (Juan), Sonia, Jose y Yosgluis.
