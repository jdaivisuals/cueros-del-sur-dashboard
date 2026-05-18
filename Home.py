"""Landing page — elección entre Dashboard Operativo y Formativo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st
from lib import style, kpis, data

st.set_page_config(
    page_title="Cueros del Sur — IA Dashboard",
    page_icon="🧳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS global
with open(Path(__file__).parent / "assets" / "style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
col_logo, col_titulo = st.columns([1, 5])
with col_logo:
    st.markdown("## 🧳")
with col_titulo:
    st.markdown("# Cueros del Sur S.L.")
    st.markdown("**Centro de Análisis de Inteligencia Artificial** · Jerez de la Frontera")

st.markdown("---")

# ── KPIs globales del período ─────────────────────────────────────────────────
st.markdown("### Resumen del período analizado (Ene 2024 – May 2026)")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Ingresos totales", f"{kpis.INGRESOS_TOTALES:,.0f} €")
c2.metric("Margen bruto", f"{kpis.MARGEN_BRUTO_TOTAL:,.0f} €", f"{kpis.MARGEN_BRUTO_PCT:.1f}%")
c3.metric("Productos en pérdida", "2 / 20", delta="PRD004, PRD008", delta_color="inverse")
c4.metric("Clientes rentables", "11 / 15", delta="4 en déficit", delta_color="inverse")
c5.metric("Materiales sin stock", "4 materiales", delta="Riesgo parada HOY", delta_color="inverse")

st.markdown("---")

# ── Tarjetas de navegación ────────────────────────────────────────────────────
st.markdown("### ¿Qué quieres hacer hoy?")

col1, col2 = st.columns(2, gap="large")

with col1:
    st.markdown("""
    <div style="background: white; border-radius: 14px; padding: 28px;
                box-shadow: 0 4px 16px rgba(93,64,55,0.15);
                border-top: 6px solid #5D4037; height: 280px;">
        <h2 style="color:#5D4037; margin-top:0">📊 Dashboard Operativo</h2>
        <p style="color:#5D4037; font-size:1.05em">
            Para uso diario por dirección y producción.
        </p>
        <ul style="color:#3E2723">
            <li>KPIs de negocio en tiempo real</li>
            <li>Costes y márgenes por producto</li>
            <li>Eficiencia de operarios y secciones</li>
            <li>Análisis de mermas y alertas</li>
            <li>Simulador de escenarios</li>
        </ul>
        <p style="color:#8D6E63; font-size:0.9em; margin-top:12px">
            ⏱ 30 segundos para saber cómo va el negocio
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.page_link("pages/1_📊_Operativo.py", label="Abrir Dashboard Operativo →", icon="📊")

with col2:
    st.markdown("""
    <div style="background: white; border-radius: 14px; padding: 28px;
                box-shadow: 0 4px 16px rgba(93,64,55,0.15);
                border-top: 6px solid #8D6E63; height: 280px;">
        <h2 style="color:#8D6E63; margin-top:0">🎓 Dashboard Formativo</h2>
        <p style="color:#5D4037; font-size:1.05em">
            Para formación y divulgación del sector.
        </p>
        <ul style="color:#3E2723">
            <li>¿Por qué la calidad de datos importa?</li>
            <li>Cómo la IA calcula costes reales</li>
            <li>Predicción de precios con ML</li>
            <li>Detección de ineficiencias</li>
            <li>Lo que la IA NO puede hacer</li>
        </ul>
        <p style="color:#8D6E63; font-size:0.9em; margin-top:12px">
            🎯 Ideal para talleres y formación profesional
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.page_link("pages/2_🎓_Formativo.py", label="Abrir Dashboard Formativo →", icon="🎓")

st.markdown("---")

# ── Alertas rápidas ───────────────────────────────────────────────────────────
from lib import alerts
with st.expander("⚠️ Ver alertas activas ahora", expanded=False):
    alertas = alerts.generar_alertas()
    conteo = alerts.contar_alertas_por_severidad(alertas)
    ca, cm, cb = st.columns(3)
    ca.metric("🔴 Alertas ALTAS", conteo["ALTA"])
    cm.metric("🟠 Alertas MEDIAS", conteo["MEDIA"])
    cb.metric("🔵 Alertas BAJAS", conteo["BAJA"])

    for a in [x for x in alertas if x["severidad"] == "ALTA"][:3]:
        st.markdown(
            f'<div class="alert-alta"><b>{a["titulo"]}</b> — {a["dato"]}</div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<p style="text-align:center; color:#BCAAA4; font-size:0.8em; margin-top:40px">'
    'Cueros del Sur S.L. · Análisis IA v2 · Datos validados post-auditoría · Mayo 2026'
    '</p>',
    unsafe_allow_html=True,
)
