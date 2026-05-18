"""Tema visual común — paleta Cueros del Sur."""
import plotly.graph_objects as go
import plotly.express as px

# ── Paleta de color ───────────────────────────────────────────────────────────
PRIMARY = "#5D4037"       # marrón cuero oscuro
SECONDARY = "#8D6E63"     # marrón medio
ACCENT = "#D7CCC8"        # arena claro
BG_LIGHT = "#EFEBE9"      # fondo claro
TEXT_DARK = "#3E2723"     # texto oscuro
SUCCESS = "#388E3C"       # verde OK
WARNING = "#F57C00"       # naranja warning
DANGER = "#C62828"        # rojo error

COLOR_SEQ = [PRIMARY, SECONDARY, "#A1887F", "#BCAAA4", ACCENT, "#795548", "#6D4C41"]

SEVERITY_COLORS = {
    "ALTA": DANGER,
    "MEDIA": WARNING,
    "BAJA": "#1976D2",
}

# ── Plotly layout base ────────────────────────────────────────────────────────
def base_layout(**kwargs) -> dict:
    return dict(
        font=dict(family="Inter, Roboto, sans-serif", color=TEXT_DARK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=40, r=20, t=40, b=40),
        **kwargs,
    )


def apply_theme(fig: go.Figure, title: str = "", height: int = 380) -> go.Figure:
    fig.update_layout(
        **base_layout(title=dict(text=title, font=dict(size=15, color=PRIMARY))),
        height=height,
        xaxis=dict(gridcolor=ACCENT, linecolor=ACCENT),
        yaxis=dict(gridcolor=ACCENT, linecolor=ACCENT),
    )
    return fig


def bar_chart(df, x: str, y: str, title: str = "", color: str = PRIMARY,
              height: int = 380, horizontal: bool = False) -> go.Figure:
    if horizontal:
        fig = px.bar(df, x=y, y=x, orientation="h", color_discrete_sequence=[color])
    else:
        fig = px.bar(df, x=x, y=y, color_discrete_sequence=[color])
    return apply_theme(fig, title=title, height=height)


def line_chart(df, x: str, y: str | list, title: str = "", height: int = 380) -> go.Figure:
    if isinstance(y, list):
        fig = px.line(df, x=x, y=y, color_discrete_sequence=COLOR_SEQ)
    else:
        fig = px.line(df, x=x, y=y, color_discrete_sequence=[PRIMARY])
    fig.update_traces(line_width=2.5)
    return apply_theme(fig, title=title, height=height)


def kpi_delta_color(delta: float | None) -> str:
    """Devuelve color para el delta: verde si positivo, rojo si negativo."""
    if delta is None:
        return "normal"
    return "normal" if delta >= 0 else "inverse"


def margen_color(pct: float, umbral_bajo: float = 15.0, umbral_ok: float = 25.0) -> str:
    if pct < umbral_bajo:
        return DANGER
    elif pct < umbral_ok:
        return WARNING
    return SUCCESS


def css_badge(severidad: str) -> str:
    c = SEVERITY_COLORS.get(severidad, "#999")
    return f'<span style="background:{c};color:white;padding:2px 8px;border-radius:4px;font-size:0.78em;font-weight:600">{severidad}</span>'
