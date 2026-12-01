"""Tema visual de Kronova para Streamlit: paleta, tipografía, modo claro/oscuro y logos.

Autor: Jose (rama feat/ui-streamlit)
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
        "texto": TEXTO,
        "titulo": INDIGO,
        "suave": PIZARRA,
        "borde": SUPERFICIE_CLARA,
        "boton": INDIGO,
        "boton_texto": ESCARCHA,
        "acento": GLACIAR,
    },
    "oscuro": {
        "fondo": INDIGO,
        "superficie": TEXTO,
        "texto": ESCARCHA,
        "titulo": ESCARCHA,
        "suave": NIEBLA,
        "borde": PIZARRA,
        "boton": GLACIAR,
        "boton_texto": TEXTO,
        "acento": GLACIAR,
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

/* Base */
.stApp { background:$fondo; color:$texto; font-family:'IBM Plex Sans',sans-serif; }
.stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp td, .stApp th, .stApp [data-testid="stMarkdownContainer"] { font-family:'IBM Plex Sans',sans-serif; }
.stApp p, .stApp li, .stApp label, .stApp summary, .stApp td,
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stMetricLabel"] p,
.stApp [data-testid="stMetricValue"] { color:$texto; }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p,
.stApp small { color:$suave; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp [data-testid="stMetricValue"] {
  font-family:'Bricolage Grotesque',sans-serif !important; color:$titulo !important; font-weight:600; }
.stApp h1 { font-weight:800; font-size:2rem; }
.stApp .block-container { max-width:1100px; padding-top:2.5rem; }
.stApp hr { border-color:$borde; }

/* Cabecera y barra lateral */
[data-testid="stHeader"] { background:$fondo; }
[data-testid="stSidebar"] { background:$superficie; border-right:1px solid $borde; }
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] *,
[data-testid="collapsedControl"] * { color:$texto !important; }
#MainMenu, footer { visibility:hidden; }

/* Botones */
.stApp button[data-testid^="stBaseButton-primary"], .stApp button[kind="primary"] {
  background:$boton; border:1px solid $boton; border-radius:10px; }
.stApp button[data-testid^="stBaseButton-primary"] *, .stApp button[kind="primary"] * {
  color:$boton_texto !important; }
.stApp button[data-testid^="stBaseButton-secondary"], .stApp button[kind="secondary"] {
  background:transparent; border:1px solid $borde; border-radius:10px; }
.stApp button[data-testid^="stBaseButton-secondary"] *, .stApp button[kind="secondary"] * {
  color:$texto !important; }
[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] { border-color:transparent; justify-content:flex-start; }
[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] { justify-content:flex-start; }
.stApp button { min-height:44px; }

/* Entradas */
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="textarea"],
.stApp [data-baseweb="select"] > div { background-color:$superficie !important; border-color:$borde !important; border-radius:10px; }
.stApp input, .stApp textarea { color:$texto !important; -webkit-text-fill-color:$texto; }
.stApp [data-baseweb="select"] * { color:$texto; }
body [data-baseweb="popover"] [data-baseweb="menu"], body [data-baseweb="popover"] ul,
body [data-baseweb="calendar"] { background:$superficie !important; }
body [data-baseweb="popover"] li, body [data-baseweb="calendar"] * { color:$texto !important; }

/* Pestañas, expanders, contenedores, métricas */
.stApp button[data-baseweb="tab"] { color:$texto; }
.stApp [data-baseweb="tab-highlight"] { background-color:$acento !important; }
.stApp [data-baseweb="tab-border"] { background-color:$borde !important; }
.stApp [data-testid="stExpander"] { border:1px solid $borde; border-radius:12px; }
.stApp [data-testid="stExpander"] summary * { color:$texto; }
.stApp [data-testid="stVerticalBlockBorderWrapper"] { border-color:$borde !important; border-radius:12px; }
.stApp [data-testid="stMetric"] { border:1px solid $borde; border-radius:12px; padding:0.9rem 1rem; }

/* Avisos: una sola familia de color (la marca no usa tonos cálidos) */
.stApp [data-testid="stAlert"] { background:$superficie; border:1px solid $borde;
  border-left:4px solid $acento; border-radius:10px; }
.stApp [data-testid="stAlertContainer"] { background:transparent !important; border:none !important; }
.stApp [data-testid="stAlert"] * { color:$texto !important; }

/* Tablas (HTML, para que respeten el tema) */
.stApp [data-testid="stTable"] table { width:100%; border-collapse:collapse; color:$texto; }
.stApp [data-testid="stTable"] th { background:$superficie; color:$titulo; font-weight:500;
  text-align:left; border-bottom:1px solid $borde; }
.stApp [data-testid="stTable"] td { border-bottom:1px solid $borde; }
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