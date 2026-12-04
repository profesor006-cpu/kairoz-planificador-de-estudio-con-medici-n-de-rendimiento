"""Tema visual de Kronova para Streamlit: paleta, tipografía, modo claro/oscuro y logos.

Autor base: Jose (rama feat/ui-streamlit)
Pulido táctil e interacciones CSS (rama feat/ui-polish): Jcosmic
Basado en la Guía de identidad visual v1 (assets/ contiene los SVG de marca).
"""

from __future__ import annotations

import base64
from pathlib import Path
from string import Template

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Paleta de marca
INDIGO = "#25285F"
PIZARRA = "#3F5B9B"
NIEBLA = "#8E8CD8"
GLACIAR = "#6FA8E8"
ESCARCHA = "#F6F7FC"
TEXTO = "#1E2150"
SUPERFICIE_CLARA = "#DCDDF2"

TEMAS: dict[str, dict[str, str]] = {
    "claro": {
        "fondo": ESCARCHA,
        "superficie": SUPERFICIE_CLARA,
        "tarjeta_fondo": "#FBFBFE",
        "texto": TEXTO,
        "titulo": INDIGO,
        "suave": PIZARRA,
        "borde": SUPERFICIE_CLARA,
        "boton": INDIGO,
        "boton_texto": ESCARCHA,
        "acento": GLACIAR,
        "progreso_relleno": INDIGO,
        "progreso_pista": SUPERFICIE_CLARA,
        "enlace": PIZARRA,
        "sombra_contacto": "rgba(37, 40, 95, 0.08)",
        "sombra_difusa": "rgba(37, 40, 95, 0.10)",
        "sombra_hover": "rgba(37, 40, 95, 0.16)",
        "sombra_interna": "rgba(37, 40, 95, 0.16)",
        "brillo_superior": "rgba(255, 255, 255, 0.30)",
        "hover_suave": "rgba(63, 91, 155, 0.10)",
        "foco_anillo": "rgba(111, 168, 232, 0.35)",
    },
    "oscuro": {
        "fondo": INDIGO,
        "superficie": TEXTO,
        "tarjeta_fondo": TEXTO,
        "texto": ESCARCHA,
        "titulo": ESCARCHA,
        "suave": "#C7CBE8",
        "borde": PIZARRA,
        "boton": GLACIAR,
        "boton_texto": TEXTO,
        "acento": GLACIAR,
        "progreso_relleno": GLACIAR,
        "progreso_pista": PIZARRA,
        "enlace": GLACIAR,
        "sombra_contacto": "rgba(10, 12, 34, 0.34)",
        "sombra_difusa": "rgba(10, 12, 34, 0.42)",
        "sombra_hover": "rgba(10, 12, 34, 0.56)",
        "sombra_interna": "rgba(10, 12, 34, 0.48)",
        "brillo_superior": "rgba(246, 247, 252, 0.14)",
        "hover_suave": "rgba(142, 140, 216, 0.16)",
        "foco_anillo": "rgba(111, 168, 232, 0.42)",
    },
}

LOGOS: dict[str, dict[str, str]] = {
    "claro": {"logotipo": "kronova-logotipo.svg", "isotipo": "kronova-isotipo.svg"},
    "oscuro": {
        "logotipo": "kronova-logotipo-negativo.svg",
        "isotipo": "kronova-isotipo-negativo.svg",
    },
}

CSS = Template(
    """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=IBM+Plex+Sans:wght@400;500&display=swap');

:root {
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes kronova-asentar {
  from { opacity:0; transform:scale(0.98); }
  to { opacity:1; transform:scale(1); }
}

@keyframes kronova-fade {
  from { opacity:0; }
  to { opacity:1; }
}

/* Base y ergonomía */
html, body { overscroll-behavior:none; }
.stApp { background:$fondo; color:$texto; font-family:'IBM Plex Sans',sans-serif; }
.stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp td, .stApp th, .stApp [data-testid="stMarkdownContainer"] { font-family:'IBM Plex Sans',sans-serif; }
.stApp p, .stApp li, .stApp label, .stApp summary, .stApp td,
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stMetricLabel"] p,
.stApp [data-testid="stMetricValue"] { color:$texto; }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p,
.stApp small { color:$suave !important; opacity:1 !important; }
.stApp [data-testid="stTooltipIcon"] svg { stroke:$suave !important; color:$suave !important; }
.stApp [data-testid="stCheckbox"] label, .stApp [data-testid="stCheckbox"] p { color:$texto !important; }
.stApp a, .stApp a:visited { color:$enlace !important; text-decoration:underline; text-underline-offset:2px; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp [data-testid="stMetricValue"] {
  font-family:'Bricolage Grotesque',sans-serif !important; color:$titulo !important; font-weight:600; }
.stApp h1, .stApp h2, .stApp h3 { text-wrap:balance; }
.stApp h1 { font-weight:800; font-size:2rem; }
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stTable"] td {
  font-variant-numeric:tabular-nums; }
.stApp .block-container { max-width:1100px; padding-top:2.5rem; }
.stApp hr { border-color:$borde; }

/* Cabecera y barra lateral */
[data-testid="stHeader"] { background:$fondo; }
[data-testid="stSidebar"] { background:$superficie; border-right:1px solid $borde; }
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] *,
[data-testid="collapsedControl"] * { color:$texto !important; }
#MainMenu, footer, [data-testid="InputInstructions"] { display:none !important; }

/* Botones táctiles (respuesta asimétrica: 220ms spring en reposo/hover, 85ms seco al clic) */
.stApp button {
  min-height:44px;
  touch-action:manipulation;
  user-select:none;
  -webkit-tap-highlight-color:transparent;
}
.stApp button:focus-visible { outline:2px solid $acento; outline-offset:2px; }

.stApp button[data-testid^="stBaseButton-primary"], .stApp button[kind="primary"] {
  background:$boton;
  border:1px solid $boton;
  border-radius:10px;
  box-shadow:inset 0 1px 0 $brillo_superior, 0 1px 2px $sombra_contacto, 0 4px 10px $sombra_difusa;
  transition:transform 220ms var(--ease-spring), box-shadow 220ms var(--ease-out),
    filter 160ms var(--ease-out), border-color 160ms var(--ease-out);
}
.stApp button[data-testid^="stBaseButton-primary"] *, .stApp button[kind="primary"] * {
  color:$boton_texto !important; }
.stApp button[data-testid^="stBaseButton-primary"]:active:not(:disabled),
.stApp button[kind="primary"]:active:not(:disabled) {
  transform:translateY(0.5px) scale(0.965);
  box-shadow:inset 0 1px 3px $sombra_interna;
  transition:transform 85ms var(--ease-out), box-shadow 85ms var(--ease-out);
}

.stApp button[data-testid^="stBaseButton-secondary"], .stApp button[kind="secondary"] {
  background:transparent;
  border:1px solid $borde;
  border-radius:10px;
  transition:transform 210ms var(--ease-spring), background-color 160ms var(--ease-out),
    border-color 160ms var(--ease-out), box-shadow 210ms var(--ease-out);
}
.stApp button[data-testid^="stBaseButton-secondary"] *, .stApp button[kind="secondary"] * {
  color:$texto !important; }
.stApp button[data-testid^="stBaseButton-secondary"]:active:not(:disabled),
.stApp button[kind="secondary"]:active:not(:disabled) {
  transform:translateY(0.5px) scale(0.97);
  box-shadow:inset 0 1px 2px $sombra_interna;
  transition:transform 85ms var(--ease-out), box-shadow 85ms var(--ease-out);
}

[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] {
  border-color:transparent; justify-content:flex-start; }
[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] {
  justify-content:flex-start; }

/* Entradas, selectores, datepickers y popovers (alto contraste en modo claro y oscuro) */
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="textarea"],
.stApp [data-baseweb="select"] > div, .stApp [data-testid="stNumberInputContainer"],
.stApp [data-testid="stDateInput"] [data-baseweb="input"],
.stApp [data-testid="stDateInput"] [data-baseweb="input"] > div {
  background-color:$superficie !important;
  border-color:$borde !important;
  border-radius:10px;
  color:$texto !important;
  transition:border-color 150ms var(--ease-out), box-shadow 150ms var(--ease-out);
}
.stApp [data-baseweb="input"]:focus-within, .stApp [data-baseweb="base-input"]:focus-within,
.stApp [data-baseweb="textarea"]:focus-within, .stApp [data-baseweb="select"] > div:focus-within,
.stApp [data-testid="stNumberInputContainer"]:focus-within {
  border-color:$acento !important;
  box-shadow:0 0 0 3px $foco_anillo !important;
}
.stApp input, .stApp textarea, .stApp [data-testid="stNumberInput"] input,
.stApp [data-testid="stDateInput"] input {
  background-color:$superficie !important;
  color:$texto !important;
  -webkit-text-fill-color:$texto !important;
  caret-color:$acento !important;
}
.stApp input::placeholder, .stApp textarea::placeholder {
  color:$suave !important;
  -webkit-text-fill-color:$suave !important;
  opacity:0.85 !important;
}
.stApp [data-testid="stDateInput"] svg, .stApp [data-baseweb="select"] svg {
  fill:$texto !important;
  color:$texto !important;
}
.stApp [data-testid="stNumberInputStepDown"], .stApp [data-testid="stNumberInputStepUp"] {
  background-color:$superficie !important;
  color:$texto !important;
  border-color:$borde !important;
}
.stApp [data-testid="stNumberInputStepDown"] svg, .stApp [data-testid="stNumberInputStepUp"] svg {
  fill:$texto !important;
}
.stApp [data-baseweb="select"] * { color:$texto !important; }

/* Popovers nativos (dropdowns y calendario de date_input) */
body [data-baseweb="popover"],
body [data-baseweb="popover"] > div,
body [data-baseweb="popover"] [data-baseweb="menu"],
body [data-baseweb="popover"] ul,
body [data-baseweb="popover"] [data-baseweb="calendar"],
body [data-baseweb="popover"] [data-baseweb="calendar"] > div,
body [data-baseweb="popover"] [data-baseweb="calendar"] header,
body [data-baseweb="popover"] [data-baseweb="calendar"] [role="grid"],
body [data-baseweb="popover"] [data-baseweb="calendar"] [role="row"],
body [data-baseweb="popover"] [data-baseweb="calendar"] [role="gridcell"],
body [data-baseweb="popover"] [data-baseweb="calendar"] button {
  background-color:$superficie !important;
  color:$texto !important;
}
body [data-baseweb="popover"] > div {
  border:1px solid $borde !important;
  border-radius:12px !important;
}
body [data-baseweb="popover"] li,
body [data-baseweb="popover"] [data-baseweb="calendar"] * {
  color:$texto !important;
}
body [data-baseweb="popover"] svg { fill:$texto !important; color:$texto !important; }
body [data-baseweb="popover"] [aria-selected="true"],
body [data-baseweb="popover"] [aria-selected="true"]::after {
  background-color:$boton !important;
  color:$boton_texto !important;
  border-radius:8px !important;
}
body [data-baseweb="popover"] [aria-disabled="true"] {
  color:$suave !important;
  opacity:0.45 !important;
}
body [data-baseweb="popover"] li:hover {
  background-color:$hover_suave !important;
}

/* Barras de progreso y sliders (alto contraste en modo claro y oscuro) */
.stApp [data-testid="stProgress"] [data-baseweb="progress-bar"] > div,
.stApp [data-testid="stProgress"] [data-baseweb="progress-bar"] > div > div {
  background-color:$progreso_pista !important;
  border-radius:999px !important;
}
.stApp [data-testid="stProgress"] [data-baseweb="progress-bar"] > div > div > div {
  background-color:$progreso_relleno !important;
  border-radius:999px !important;
}
.stApp [data-testid="stSlider"] [data-testid="stSliderTickBarMin"],
.stApp [data-testid="stSlider"] [data-testid="stSliderTickBarMax"],
.stApp [data-testid="stSlider"] [data-testid="stSliderThumbValue"] {
  color:$texto !important;
}
.stApp [data-testid="stSlider"] [data-baseweb="slider"] > div > div {
  background-color:$progreso_pista !important;
}
.stApp [data-testid="stSlider"] [role="slider"] {
  background-color:$progreso_relleno !important;
  border-color:$progreso_relleno !important;
}

/* Pestañas, expanders, contenedores y métricas con profundidad */
.stApp button[data-baseweb="tab"] {
  color:$texto;
  border-radius:8px 8px 0 0;
  transition:background-color 150ms var(--ease-out), color 150ms var(--ease-out);
}
.stApp [data-testid="stTabs"] button[aria-label] {
  background-color:$fondo !important;
  color:$texto !important;
}
.stApp [data-testid="stTabs"] button[aria-label] svg { fill:$texto !important; }
.stApp [data-baseweb="tab-highlight"] { background-color:$acento !important; }
.stApp [data-baseweb="tab-border"] { background-color:$borde !important; }

.stApp [data-testid="stExpander"] {
  background-color:$tarjeta_fondo;
  border:1px solid $borde;
  border-radius:12px;
  box-shadow:0 1px 2px $sombra_contacto;
  transition:border-color 160ms var(--ease-out), box-shadow 200ms var(--ease-out);
}
.stApp [data-testid="stExpander"] summary * { color:$texto; }

.stApp [data-testid="stVerticalBlockBorderWrapper"] {
  background-color:$tarjeta_fondo;
  border-color:$borde !important;
  border-radius:12px;
  box-shadow:inset 0 1px 0 $brillo_superior, 0 1px 2px $sombra_contacto, 0 4px 10px $sombra_difusa;
  transition:transform 210ms var(--ease-out), box-shadow 210ms var(--ease-out), border-color 160ms var(--ease-out);
}

.stApp [data-testid="stMetric"] {
  background-color:$tarjeta_fondo;
  border:1px solid $borde;
  border-radius:12px;
  padding:0.9rem 1rem;
  box-shadow:inset 0 1px 0 $brillo_superior, 0 1px 2px $sombra_contacto, 0 4px 10px $sombra_difusa;
  transition:transform 210ms var(--ease-out), box-shadow 210ms var(--ease-out), border-color 160ms var(--ease-out);
}

/* Avisos: una sola familia de color (borde limpio uniforme, sin barra lateral gruesa) */
.stApp [data-testid="stAlert"] {
  background:$tarjeta_fondo;
  border:1px solid $borde;
  border-radius:12px;
  box-shadow:inset 0 1px 0 $brillo_superior, 0 1px 2px $sombra_contacto;
  animation:kronova-asentar 180ms var(--ease-out) both;
}
.stApp [data-testid="stAlertContainer"] { background:transparent !important; border:none !important; }
.stApp [data-testid="stAlert"] * { color:$texto !important; }

/* Tablas (HTML, para que respeten el tema) */
.stApp [data-testid="stTable"] table, .kronova-tabla { width:100%; border-collapse:collapse; color:$texto; font-size:0.93rem; }
.stApp [data-testid="stTable"] th, .kronova-tabla th { background:$superficie; color:$titulo; font-weight:500;
  text-align:left; border-bottom:1px solid $borde; padding:0.65rem 0.75rem; white-space:nowrap; }
.stApp [data-testid="stTable"] td, .kronova-tabla td { border-bottom:1px solid $borde; padding:0.65rem 0.75rem; font-variant-numeric:tabular-nums; }
.stApp [data-testid="stTable"] tbody tr, .kronova-tabla tbody tr { transition:background-color 150ms var(--ease-out); }
.kronova-tabla-wrap { width:100%; overflow-x:auto; border:1px solid $borde; border-radius:12px; background:$tarjeta_fondo;
  box-shadow:inset 0 1px 0 $brillo_superior, 0 1px 2px $sombra_contacto; margin-bottom:1rem; }
.kronova-pill { display:inline-block; padding:0.2rem 0.65rem; border-radius:999px; font-size:0.8rem; font-weight:500; white-space:nowrap; }
.kronova-pill-pendiente { background:$hover_suave; color:$titulo; border:1px solid $borde; }
.kronova-pill-completada { background:$boton; color:$boton_texto; border:1px solid $boton; }
.kronova-pill-vencida { background:transparent; color:$suave; border:1px dashed $suave; }

/* Hovers protegidos contra "hover pegado" en dispositivos táctiles */
@media (hover: hover) and (pointer: fine) {
  .stApp button[data-testid^="stBaseButton-primary"]:hover:not(:disabled):not(:active),
  .stApp button[kind="primary"]:hover:not(:disabled):not(:active) {
    transform:translateY(-1.5px) scale(1.018);
    filter:brightness(1.06);
    box-shadow:inset 0 1px 0 $brillo_superior, 0 2px 4px $sombra_contacto, 0 8px 18px $sombra_hover;
  }
  .stApp button[data-testid^="stBaseButton-secondary"]:hover:not(:disabled):not(:active),
  .stApp button[kind="secondary"]:hover:not(:disabled):not(:active) {
    transform:translateY(-1px) scale(1.012);
    background-color:$hover_suave;
    border-color:$acento;
    box-shadow:0 2px 8px $sombra_contacto;
  }
  [data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"]:hover:not(:disabled):not(:active) {
    transform:translateX(2px);
    background-color:$hover_suave;
    border-color:transparent;
    box-shadow:none;
  }
  [data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"]:hover:not(:disabled):not(:active) {
    transform:translateY(-1px);
    filter:brightness(1.05);
  }
  .stApp [data-testid="stMetric"]:hover {
    transform:translateY(-2px);
    border-color:$acento !important;
    box-shadow:inset 0 1px 0 $brillo_superior, 0 3px 6px $sombra_contacto, 0 10px 20px $sombra_hover;
  }
  .stApp [data-testid="stExpander"]:hover {
    border-color:$acento;
  }
  .stApp button[data-baseweb="tab"]:hover {
    background-color:$hover_suave;
  }
  .stApp [data-testid="stTable"] tbody tr:hover, .kronova-tabla tbody tr:hover {
    background-color:$hover_suave;
  }
}

/* Higiene táctil móvil (evita auto-zoom en iOS) */
@media (pointer: coarse) {
  .stApp input, .stApp textarea, .stApp select { font-size:16px !important; }
}

/* Respeto real por prefers-reduced-motion */
@media (prefers-reduced-motion: reduce) {
  .stApp [data-testid="stAlert"] { animation:kronova-fade 140ms ease-out both; }
  .stApp button, .stApp [data-testid="stMetric"],
  .stApp [data-testid="stVerticalBlockBorderWrapper"],
  .stApp [data-testid="stExpander"] {
    transition:background-color 120ms ease, border-color 120ms ease !important;
  }
  .stApp button:hover, .stApp button:active, .stApp [data-testid="stMetric"]:hover {
    transform:none !important;
  }
}
"""
)


def tema_actual() -> str:
    """Devuelve 'claro' u 'oscuro' según el estado de la sesión."""
    return "oscuro" if st.session_state.get("modo_oscuro", False) else "claro"


def ruta_logo(tipo: str, tema: str | None = None) -> Path:
    """Ruta del SVG de marca. tipo: 'logotipo' o 'isotipo'. La versión negativa va sobre fondo oscuro."""
    return ASSETS_DIR / LOGOS[tema or tema_actual()][tipo]


def aplicar_tema() -> None:
    """Inyecta la tipografía y los colores del tema activo."""
    css = CSS.safe_substitute(TEMAS[tema_actual()])
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def mostrar_logo_lateral() -> None:
    """Logotipo horizontal arriba a la izquierda; con la barra plegada (móvil) queda solo el isotipo."""
    logotipo, isotipo = ruta_logo("logotipo"), ruta_logo("isotipo")
    if logotipo.exists() and isotipo.exists():
        st.logo(str(logotipo), icon_image=str(isotipo), size="large")


def logo_centrado(tipo: str = "logotipo", ancho: int = 240) -> None:
    """Muestra el logo centrado (pantalla de ingreso). Si falta el archivo, usa el nombre en texto."""
    ruta = ruta_logo(tipo)
    if not ruta.exists():
        st.markdown("## Kronova")
        return
    datos = base64.b64encode(ruta.read_bytes()).decode("ascii")
    st.markdown(
        f'<div style="text-align:center;margin:1rem 0 0.5rem">'
        f'<img src="data:image/svg+xml;base64,{datos}" width="{ancho}" alt="Kronova"></div>',
        unsafe_allow_html=True,
    )


def alternar_tema() -> None:
    """Callback del botón de tema."""
    st.session_state["modo_oscuro"] = not st.session_state.get("modo_oscuro", False)


def boton_tema(clave: str) -> None:
    """Botón para cambiar entre modo claro y oscuro."""
    oscuro = st.session_state.get("modo_oscuro", False)
    st.button(
        "Modo claro" if oscuro else "Modo oscuro",
        key=clave,
        icon=":material/light_mode:" if oscuro else ":material/dark_mode:",
        on_click=alternar_tema,
        use_container_width=True,
    )