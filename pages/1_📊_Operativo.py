"""Dashboard Operativo — uso diario, 6 tabs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from lib import data, kpis, alerts, style, simulator, ml_models, recommendations

st.set_page_config(
    page_title="Operativo — Cueros del Sur",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

with open(Path(__file__).parent.parent / "assets" / "style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Sidebar filtros globales ──────────────────────────────────────────────────
st.sidebar.markdown("## 🔍 Filtros globales")

df_ventas_full = data.ventas_con_coste()
fecha_min = df_ventas_full["fecha"].min().date()
fecha_max = df_ventas_full["fecha"].max().date()

rango = st.sidebar.date_input(
    "Rango de fechas",
    value=(fecha_min, fecha_max),
    min_value=fecha_min,
    max_value=fecha_max,
)
if isinstance(rango, (list, tuple)) and len(rango) == 2:
    f_ini, f_fin = pd.Timestamp(rango[0]), pd.Timestamp(rango[1])
else:
    f_ini, f_fin = pd.Timestamp(fecha_min), pd.Timestamp(fecha_max)

categorias = ["Todas"] + sorted(df_ventas_full["categoria"].dropna().unique().tolist())
cat_sel = st.sidebar.selectbox("Categoría de producto", categorias)

clientes_lista = ["Todos"] + sorted(df_ventas_full["nombre_cliente"].dropna().unique().tolist())
cli_sel = st.sidebar.selectbox("Cliente", clientes_lista)

# Aplicar filtros
df_f = df_ventas_full[
    (df_ventas_full["fecha"] >= f_ini) &
    (df_ventas_full["fecha"] <= f_fin)
]
if cat_sel != "Todas":
    df_f = df_f[df_f["categoria"] == cat_sel]
if cli_sel != "Todos":
    df_f = df_f[df_f["nombre_cliente"] == cli_sel]

st.sidebar.markdown("---")
st.sidebar.markdown(
    f"**Período activo:** {f_ini.strftime('%d/%m/%Y')} – {f_fin.strftime('%d/%m/%Y')}"
)
st.sidebar.markdown(f"**Ventas filtradas:** {len(df_f)} registros")

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 📊 Dashboard Operativo")
st.markdown("**Cueros del Sur S.L.** · Análisis validado post-auditoría v2")
st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
t1, t2, t3, t4, t5, t6 = st.tabs([
    "📈 Resumen",
    "💰 Costes y Márgenes",
    "🏭 Producción",
    "♻️ Mermas",
    "🔮 Simulador",
    "🚨 Alertas",
])

# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — RESUMEN
# ════════════════════════════════════════════════════════════════════════════
with t1:
    kpis_data = kpis.kpis_mes_actual_y_anterior()
    mes_actual = kpis_data["mes"]
    act = kpis_data["actual"]
    deltas = kpis_data["deltas"]
    alertas_activas = alerts.generar_alertas()
    n_alertas = len([a for a in alertas_activas if not a["revisada"]])

    st.markdown(f"#### KPIs del mes: **{mes_actual}**")
    c1, c2, c3, c4, c5, c6 = st.columns(6)

    def _fmt_delta(d):
        if d is None:
            return None
        return f"{d:+.1f}%"

    c1.metric("Ventas", f"{act['ventas']:,.0f} €", _fmt_delta(deltas.get("ventas")))
    c2.metric("Margen bruto", f"{act['margen_pct']:.1f}%", _fmt_delta(deltas.get("margen_pct")))
    c3.metric("Uds. OK", f"{act['uds_ok']:,}", _fmt_delta(deltas.get("uds_ok")))
    c4.metric("% Rechazo", f"{act['pct_rechazo']:.1f}%",
              _fmt_delta(deltas.get("pct_rechazo")), delta_color="inverse")
    c5.metric("Mermas mes", f"{act['mermas']:,.0f} €",
              _fmt_delta(deltas.get("mermas")), delta_color="inverse")
    c6.metric("Alertas activas", str(n_alertas),
              delta="Ver tab Alertas", delta_color="off")

    st.markdown("---")

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        evol = kpis.evolucion_mensual_ventas(12)
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=evol["mes_str"], y=evol["ventas"],
            name="Ventas €", marker_color=style.PRIMARY, opacity=0.85,
        ))
        fig.add_trace(go.Scatter(
            x=evol["mes_str"], y=evol["margen"],
            name="Margen €", yaxis="y2", line=dict(color=style.SUCCESS, width=2.5),
            mode="lines+markers",
        ))
        fig.update_layout(
            **style.base_layout(title="Evolución ventas y margen (12 meses)"),
            yaxis=dict(title="Ventas €", gridcolor=style.ACCENT),
            yaxis2=dict(title="Margen €", overlaying="y", side="right"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            height=360,
            barmode="overlay",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_g2:
        top5 = kpis.top_productos_margen(5)
        fig2 = px.bar(
            top5,
            x="margen_pct",
            y="nombre",
            orientation="h",
            color="margen_pct",
            color_continuous_scale=[[0, style.WARNING], [0.5, style.SECONDARY], [1, style.SUCCESS]],
            text=top5["margen_pct"].apply(lambda x: f"{x:.1f}%"),
            labels={"margen_pct": "Margen %", "nombre": ""},
        )
        fig2.update_traces(textposition="outside")
        style.apply_theme(fig2, title="Top 5 productos por margen %", height=360)
        fig2.update_coloraxes(showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    # Totales del período filtrado
    st.markdown("#### Totales período filtrado")
    total_v = df_f["importe_total"].sum()
    total_m = df_f["margen_linea"].sum()
    total_uds = df_f["cantidad"].sum()
    mg_pct = total_m / total_v * 100 if total_v > 0 else 0

    cc1, cc2, cc3, cc4 = st.columns(4)
    cc1.metric("Ventas totales", f"{total_v:,.0f} €")
    cc2.metric("Margen total", f"{total_m:,.0f} €")
    cc3.metric("Margen %", f"{mg_pct:.1f}%")
    cc4.metric("Unidades vendidas", f"{int(total_uds):,}")


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — COSTES Y MÁRGENES
# ════════════════════════════════════════════════════════════════════════════
with t2:
    st.markdown("#### Tabla completa de costes y márgenes por producto")

    umbral_rojo = st.slider(
        "Umbral margen bajo (rojo)",
        min_value=0, max_value=50, value=int(alerts.UMBRAL_MARGEN_BAJO_PCT),
        step=1, format="%d%%"
    )

    df_costes = kpis.tabla_costes_margenes().copy()

    def _color_margen(val):
        if isinstance(val, (int, float)):
            if val < umbral_rojo:
                return f"background-color: {style.DANGER}22; color: {style.DANGER}; font-weight:600"
            elif val < alerts.UMBRAL_MARGEN_AMARILLO_PCT:
                return f"background-color: {style.WARNING}22; color: {style.WARNING}"
            return f"color: {style.SUCCESS}"
        return ""

    cols_mostrar = ["nombre", "categoria", "gama", "coste_material_unitario",
                    "coste_mo_unitario", "coste_total_real", "precio_efectivo_medio",
                    "margen_bruto_eur", "margen_pct"]
    rename_map = {
        "nombre": "Producto", "categoria": "Cat.", "gama": "Gama",
        "coste_material_unitario": "Coste Mat. €",
        "coste_mo_unitario": "Coste MO €",
        "coste_total_real": "Coste Total €",
        "precio_efectivo_medio": "Precio Real €",
        "margen_bruto_eur": "Margen €",
        "margen_pct": "Margen %",
    }
    df_display = df_costes[cols_mostrar].rename(columns=rename_map)
    df_display = df_display.sort_values("Margen %", ascending=False)

    styled = df_display.style.map(_color_margen, subset=["Margen %"]).format({
        "Coste Mat. €": "{:.2f}",
        "Coste MO €": "{:.2f}",
        "Coste Total €": "{:.2f}",
        "Precio Real €": "{:.2f}",
        "Margen €": "{:.2f}",
        "Margen %": "{:.1f}",
    })
    st.dataframe(styled, use_container_width=True, height=520)

    st.markdown("---")
    st.markdown("#### Detalle de desglose de coste")

    prod_sel = st.selectbox(
        "Selecciona un producto para ver el desglose:",
        options=df_costes["nombre"].tolist(),
        key="prod_coste_detalle",
    )
    fila = df_costes[df_costes["nombre"] == prod_sel].iloc[0]

    col_d1, col_d2 = st.columns(2)
    with col_d1:
        componentes = {
            "Materiales": fila["coste_material_unitario"],
            "Mano de obra": fila["coste_mo_unitario"],
        }
        total_c = sum(componentes.values())
        fig_pie = px.pie(
            values=list(componentes.values()),
            names=list(componentes.keys()),
            color_discrete_sequence=[style.PRIMARY, style.SECONDARY],
            hole=0.45,
        )
        style.apply_theme(fig_pie, title=f"Desglose coste: {prod_sel}", height=300)
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_d2:
        st.markdown(f"**Producto:** {prod_sel}")
        st.markdown(f"**Categoría:** {fila['categoria']} — {fila['gama']}")
        st.markdown(f"**Coste total:** {fila['coste_total_real']:.2f} €")
        st.markdown(f"**Precio efectivo real:** {fila['precio_efectivo_medio']:.2f} €")
        margen_c = fila['margen_pct']
        color_m = style.DANGER if margen_c < umbral_rojo else (style.WARNING if margen_c < 25 else style.SUCCESS)
        st.markdown(
            f"**Margen:** <span style='color:{color_m};font-size:1.3em;font-weight:700'>"
            f"{margen_c:.1f}%</span> ({fila['margen_bruto_eur']:.2f} €/ud)",
            unsafe_allow_html=True,
        )
        if margen_c < 0:
            st.error("Este producto se vende por debajo de su coste de producción.")
        elif margen_c < umbral_rojo:
            st.warning(f"Margen por debajo del umbral configurado ({umbral_rojo}%).")


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — PRODUCCIÓN
# ════════════════════════════════════════════════════════════════════════════
with t3:
    st.markdown("#### Eficiencia de operarios por sección")

    df_ef = kpis.heatmap_operarios_secciones()
    secciones = sorted(df_ef["seccion"].unique())
    operarios_list = sorted(df_ef.apply(lambda r: f"{r['nombre']} {r['apellidos']}", axis=1).tolist())

    # Heatmap: operario × sección
    pivot = df_ef.copy()
    pivot["operario"] = pivot["nombre"] + " " + pivot["apellidos"]

    fig_heat = px.scatter(
        pivot,
        x="seccion",
        y="operario",
        color="eficiencia_pct",
        size=pivot["unidades_ok"].clip(lower=100),
        size_max=30,
        color_continuous_scale=[[0, style.DANGER], [0.45, style.WARNING], [0.6, style.SUCCESS], [1, "#1B5E20"]],
        range_color=[50, 130],
        hover_data={"pct_rechazo": True, "unidades_ok": True, "eficiencia_pct": ":.1f"},
        labels={"eficiencia_pct": "Eficiencia %", "seccion": "Sección", "operario": "Operario"},
    )
    style.apply_theme(fig_heat, title="Heatmap eficiencia operario × sección (verde >100%, rojo <90%)", height=460)
    st.plotly_chart(fig_heat, use_container_width=True)

    col_rk1, col_rk2 = st.columns(2)
    mejores, peores = kpis.ranking_operarios(5)

    with col_rk1:
        st.markdown("**Top 5 más eficientes**")
        mejores["operario"] = mejores["nombre"] + " " + mejores["apellidos"]
        st.dataframe(
            mejores[["operario", "seccion", "eficiencia_pct", "pct_rechazo"]].rename(columns={
                "operario": "Operario", "seccion": "Sección",
                "eficiencia_pct": "Eficiencia %", "pct_rechazo": "Rechazo %"
            }).reset_index(drop=True),
            use_container_width=True, hide_index=True,
        )

    with col_rk2:
        st.markdown("**Top 5 con menor eficiencia**")
        peores["operario"] = peores["nombre"] + " " + peores["apellidos"]
        st.dataframe(
            peores[["operario", "seccion", "eficiencia_pct", "pct_rechazo"]].rename(columns={
                "operario": "Operario", "seccion": "Sección",
                "eficiencia_pct": "Eficiencia %", "pct_rechazo": "Rechazo %"
            }).reset_index(drop=True),
            use_container_width=True, hide_index=True,
        )

    st.markdown("---")
    st.markdown("#### % Rechazo por sección")
    df_rec_sec = kpis.rechazo_por_seccion()
    fig_rec = px.bar(
        df_rec_sec,
        x="seccion", y="pct_rechazo",
        color="pct_rechazo",
        color_continuous_scale=[[0, style.SUCCESS], [0.5, style.WARNING], [1, style.DANGER]],
        text=df_rec_sec["pct_rechazo"].apply(lambda x: f"{x:.1f}%"),
        labels={"seccion": "Sección", "pct_rechazo": "% Rechazo"},
    )
    fig_rec.update_traces(textposition="outside")
    fig_rec.add_hline(
        y=alerts.UMBRAL_RECHAZO_PCT,
        line_dash="dash", line_color=style.DANGER,
        annotation_text=f"Umbral {alerts.UMBRAL_RECHAZO_PCT}%",
        annotation_position="top right",
    )
    style.apply_theme(fig_rec, title="Tasa de rechazo media por sección", height=320)
    fig_rec.update_coloraxes(showscale=False)
    st.plotly_chart(fig_rec, use_container_width=True)

    st.markdown("---")
    st.markdown("#### Nota sobre estándares de producción")
    st.warning(
        "**Atención:** Los tiempos estándar actuales sobreestiman el tiempo real en ~4× "
        "(los operarios trabajan un 70-78% más rápido que los estándares). "
        "Esto afecta a la planificación de capacidad. "
        "Ver Acción 4 del Informe Ejecutivo v2 para el plan de recalibración."
    )
    df_ts = ml_models.tiempo_estandar_vs_real()
    if not df_ts.empty:
        df_ts_show = df_ts[["nombre", "tiempo_estandar_horas", "tiempo_real_medio_horas", "desviacion_pct"]].rename(columns={
            "nombre": "Producto", "tiempo_estandar_horas": "Estándar (h)",
            "tiempo_real_medio_horas": "Real medio (h)", "desviacion_pct": "Desviación %",
        })
        st.dataframe(df_ts_show.round(3), use_container_width=True, hide_index=True)

    # ── Recomendaciones accionables ───────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 💡 Recomendaciones basadas en los datos")

    recs = recommendations.generar_recomendaciones(
        fecha_inicio=f_ini,
        fecha_fin=f_fin,
    )

    if not recs:
        st.info(
            "No se han detectado patrones que generen recomendaciones "
            "para el período seleccionado."
        )
    else:
        _sev_emoji = {"alta": "🔴", "media": "🟠", "baja": "🔵"}
        _sev_label = {"alta": "ALTA", "media": "MEDIA", "baja": "BAJA"}

        for rec in recs:
            css_cls = f"alert-{rec.severidad}"
            badge = style.css_badge(_sev_label[rec.severidad])
            emoji = _sev_emoji.get(rec.severidad, "")

            st.markdown(
                f'<div class="{css_cls}">'
                f'<div class="rec-card-header">'
                f'{badge}&nbsp;{emoji} <strong>{rec.titulo}</strong>'
                f'</div>'
                f'<div class="rec-card-row">📊 <em>Diagnóstico:</em> {rec.diagnostico}</div>'
                f'<div class="rec-card-row">⚡ <em>Acción:</em> {rec.accion}</div>'
                f'<div class="rec-card-row">💰 <em>Impacto estimado:</em> {rec.impacto}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )


# ════════════════════════════════════════════════════════════════════════════
# TAB 4 — MERMAS
# ════════════════════════════════════════════════════════════════════════════
with t4:
    st.markdown("#### Análisis de mermas — período completo")

    col_m1, col_m2 = st.columns(2)

    with col_m1:
        # Gráfico Pareto
        df_pareto = kpis.pareto_mermas()
        fig_p = go.Figure()
        fig_p.add_trace(go.Bar(
            x=df_pareto["causa"],
            y=df_pareto["coste_estimado_eur"],
            name="Coste €",
            marker_color=style.PRIMARY,
            yaxis="y",
        ))
        fig_p.add_trace(go.Scatter(
            x=df_pareto["causa"],
            y=df_pareto["pct_acumulado"],
            name="% Acumulado",
            yaxis="y2",
            line=dict(color=style.DANGER, width=2.5),
            mode="lines+markers",
        ))
        fig_p.update_layout(
            **style.base_layout(title="Pareto de causas de merma"),
            yaxis=dict(title="Coste €", gridcolor=style.ACCENT),
            yaxis2=dict(title="% Acumulado", overlaying="y", side="right",
                        range=[0, 105], ticksuffix="%"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            height=360,
        )
        st.plotly_chart(fig_p, use_container_width=True)

    with col_m2:
        # Evolución temporal
        df_evol_m = kpis.evolucion_mermas_mensual()
        if not df_evol_m.empty:
            fig_em = px.area(
                df_evol_m,
                x="mes_str", y="coste_estimado_eur",
                color="causa",
                color_discrete_sequence=style.COLOR_SEQ,
                labels={"mes_str": "Mes", "coste_estimado_eur": "Coste merma €", "causa": "Causa"},
            )
            style.apply_theme(fig_em, title="Evolución mermas por causa", height=360)
            st.plotly_chart(fig_em, use_container_width=True)

    st.markdown("---")
    st.markdown("#### Productos con mayor coste de merma")

    df_mermas_prod = data.analisis_mermas().sort_values("coste_total", ascending=False)
    fig_mp = px.bar(
        df_mermas_prod.head(10),
        x="coste_total",
        y="nombre",
        orientation="h",
        color="pct_sobre_mat",
        color_continuous_scale=[[0, style.SUCCESS], [0.5, style.WARNING], [1, style.DANGER]],
        text=df_mermas_prod.head(10)["coste_total"].apply(lambda x: f"{x:.0f}€"),
        labels={"coste_total": "Coste merma €", "nombre": "", "pct_sobre_mat": "% sobre mat."},
        hover_data=["num_incidencias", "cantidad_pie2"],
    )
    fig_mp.update_traces(textposition="outside")
    style.apply_theme(fig_mp, title="Top 10 productos por coste de merma", height=360)
    st.plotly_chart(fig_mp, use_container_width=True)

    st.markdown("---")
    st.markdown("#### Simulador de ahorro en mermas")
    reduccion = st.slider(
        "Si consigo reducir las mermas un…", min_value=5, max_value=50, value=20, step=5,
        format="%d%%"
    )
    ahorro = kpis.ahorro_mermas(reduccion)
    total_mermas = float(data.mermas_bd()["coste_estimado_eur"].sum())
    col_ah1, col_ah2, col_ah3 = st.columns(3)
    col_ah1.metric("Merma total período", f"{total_mermas:,.0f} €")
    col_ah2.metric(f"Ahorro con reducción {reduccion}%", f"{ahorro:,.0f} €")
    col_ah3.metric("Merma residual", f"{total_mermas - ahorro:,.0f} €")


# ════════════════════════════════════════════════════════════════════════════
# TAB 5 — SIMULADOR DE ESCENARIOS
# ════════════════════════════════════════════════════════════════════════════
with t5:
    sub_a, sub_b, sub_c = st.tabs([
        "a) Cambio de material",
        "b) Cambio de precio de venta",
        "c) Predicción de coste futuro",
    ])

    # ── Sub-tab a: cambio de material ─────────────────────────────────────────
    with sub_a:
        st.markdown("#### Simular sustitución de material principal")
        df_prods = data.costes_reales()
        df_mats = data.materiales()

        col_sa1, col_sa2 = st.columns(2)
        with col_sa1:
            prod_sim = st.selectbox("Producto", df_prods["nombre"].tolist(), key="sim_prod")
            id_prod_sim = df_prods[df_prods["nombre"] == prod_sim]["id_producto"].values[0]

        with col_sa2:
            mat_options = df_mats[["id_material", "nombre", "precio_unitario"]].copy()
            mat_options["label"] = mat_options["nombre"] + f" ({mat_options['id_material']}) — {mat_options['precio_unitario'].round(2)} €"
            mat_sel_label = st.selectbox("Material alternativo", mat_options["label"].tolist(), key="sim_mat")
            id_mat_sim = mat_options[mat_options["label"] == mat_sel_label]["id_material"].values[0]

        merma_extra = st.slider(
            "¿Cuánto podría subir la merma con el nuevo material? (%)",
            min_value=0, max_value=50, value=0, step=5,
        )

        resultado = simulator.simular_cambio_material(id_prod_sim, id_mat_sim, merma_extra)

        if "error" in resultado:
            st.error(resultado["error"])
        else:
            st.markdown("---")
            cc1, cc2, cc3, cc4 = st.columns(4)
            delta_c = resultado["delta_coste"]
            delta_m = resultado["delta_margen_eur"]
            cc1.metric("Coste actual", f"{resultado['coste_base']:.2f} €")
            cc2.metric("Coste nuevo", f"{resultado['coste_nuevo']:.2f} €",
                       delta=f"{delta_c:+.2f} €", delta_color="inverse" if delta_c > 0 else "normal")
            cc3.metric("Margen actual", f"{resultado['margen_base_pct']:.1f}%")
            cc4.metric("Margen nuevo", f"{resultado['margen_nuevo_pct']:.1f}%",
                       delta=f"{resultado['delta_margen_pct']:+.1f}%",
                       delta_color="normal" if resultado['delta_margen_pct'] >= 0 else "inverse")

            # Tornado de sensibilidad
            df_tornado = simulator.tornado_sensibilidad(id_prod_sim, rango_pct=20.0)
            if not df_tornado.empty:
                st.markdown("##### Análisis de sensibilidad (impacto ±20% en cada variable)")
                fig_t = px.bar(
                    df_tornado,
                    x="delta_margen",
                    y="variable",
                    color="escenario",
                    orientation="h",
                    barmode="group",
                    color_discrete_map={"+20%": style.SUCCESS, "-20%": style.DANGER},
                    labels={"delta_margen": "Δ Margen €", "variable": ""},
                )
                style.apply_theme(fig_t, title="Tornado de sensibilidad del margen", height=280)
                st.plotly_chart(fig_t, use_container_width=True)

    # ── Sub-tab b: cambio de precio ───────────────────────────────────────────
    with sub_b:
        st.markdown("#### Simular cambio de precio de venta")
        df_prods2 = data.costes_reales()

        prod_b = st.selectbox("Producto", df_prods2["nombre"].tolist(), key="sim_b_prod")
        id_prod_b = df_prods2[df_prods2["nombre"] == prod_b]["id_producto"].values[0]

        variacion_pvp = st.slider(
            "Variación del PVP efectivo",
            min_value=-20, max_value=20, value=0, step=1, format="%d%%"
        )

        res_b = simulator.simular_cambio_precio(id_prod_b, float(variacion_pvp))
        if "error" in res_b:
            st.error(res_b["error"])
        else:
            cb1, cb2, cb3, cb4 = st.columns(4)
            cb1.metric("Precio actual", f"{res_b['precio_base']:.2f} €")
            cb2.metric("Precio nuevo", f"{res_b['precio_nuevo']:.2f} €",
                       delta=f"{res_b['precio_nuevo']-res_b['precio_base']:+.2f} €")
            cb3.metric("Margen actual", f"{res_b['margen_base_pct']:.1f}%")
            cb4.metric("Margen nuevo", f"{res_b['margen_nuevo_pct']:.1f}%",
                       delta=f"{res_b['margen_nuevo_pct']-res_b['margen_base_pct']:+.1f}%",
                       delta_color="normal" if res_b['margen_nuevo_pct'] >= res_b['margen_base_pct'] else "inverse")

            st.markdown("---")
            st.markdown("##### Proyección sobre unidades históricas vendidas")
            cp1, cp2, cp3 = st.columns(3)
            cp1.metric("Uds. históricas", f"{res_b['unidades_historicas']:,}")
            cp2.metric("Margen total actual", f"{res_b['margen_total_base']:,.0f} €")
            cp3.metric("Margen total proyectado", f"{res_b['margen_total_nuevo']:,.0f} €",
                       delta=f"{res_b['delta_margen_total']:+,.0f} €",
                       delta_color="normal" if res_b['delta_margen_total'] >= 0 else "inverse")

            # Gráfico cascada
            rangos = list(range(-20, 21, 5))
            resultados_rango = []
            for v in rangos:
                r = simulator.simular_cambio_precio(id_prod_b, float(v))
                if "error" not in r:
                    resultados_rango.append({"variacion": f"{v:+d}%", "margen_pct": r["margen_nuevo_pct"],
                                              "margen_total": r["margen_total_nuevo"]})

            df_rango = pd.DataFrame(resultados_rango)
            fig_rango = px.line(
                df_rango, x="variacion", y="margen_pct",
                markers=True, color_discrete_sequence=[style.PRIMARY],
                labels={"variacion": "Variación PVP", "margen_pct": "Margen %"},
            )
            style.apply_theme(fig_rango, title="Margen % vs variación de precio", height=300)
            st.plotly_chart(fig_rango, use_container_width=True)

    # ── Sub-tab c: predicción ML ──────────────────────────────────────────────
    with sub_c:
        st.markdown("#### Predicción ML de coste de materiales")
        df_mats_c = data.materiales()[["id_material", "nombre"]].copy()

        col_c1, col_c2 = st.columns(2)
        with col_c1:
            mat_c_label = st.selectbox(
                "Material",
                (df_mats_c["nombre"] + " (" + df_mats_c["id_material"] + ")").tolist(),
                key="sim_c_mat"
            )
            id_mat_c = mat_c_label.split("(")[-1].rstrip(")")
        with col_c2:
            horizonte = st.selectbox("Horizonte de predicción", [3, 6, 12], index=2, key="horizonte")

        pred = ml_models.predecir_precio_material(id_mat_c, horizonte)

        if "error" in pred:
            st.warning(pred["error"])
        else:
            if not pred["significativo"]:
                st.warning(
                    f"⚠️ Modelo NO significativo para este material "
                    f"(p={pred['p_value']:.3f} > 0.05, R²={pred['r2']:.3f}). "
                    "La predicción no es fiable para decisiones de compra."
                )
            else:
                st.success(
                    f"Modelo estadísticamente sólido: R²={pred['r2']:.3f}, p={pred['p_value']:.4f}"
                )

            mc1, mc2, mc3 = st.columns(3)
            mc1.metric("Precio actual", f"{pred['precio_actual']:.2f} €")
            mc2.metric(f"Precio en {horizonte}m", f"{pred['prediccion']['precio'].iloc[-1]:.2f} €",
                       delta=f"{pred['variacion_pct_12m']:+.1f}%",
                       delta_color="inverse" if pred['variacion_pct_12m'] > 0 else "normal")
            mc3.metric("R²", f"{pred['r2']:.3f}")

            # Gráfico histórico + predicción con banda de confianza
            fig_ml = go.Figure()
            hist = pred["historico"]
            predi = pred["prediccion"]

            fig_ml.add_trace(go.Scatter(
                x=hist["fecha"], y=hist["precio"],
                name="Histórico", mode="lines+markers",
                line=dict(color=style.PRIMARY, width=2),
            ))
            fig_ml.add_trace(go.Scatter(
                x=predi["fecha"], y=predi["precio"],
                name="Predicción", mode="lines+markers",
                line=dict(color=style.DANGER, width=2, dash="dash"),
            ))
            fig_ml.add_trace(go.Scatter(
                x=pd.concat([predi["fecha"], predi["fecha"][::-1]]),
                y=pd.concat([predi["ci_upper"], predi["ci_lower"][::-1]]),
                fill="toself",
                fillcolor=f"rgba(198,40,40,0.1)",
                line=dict(color="rgba(0,0,0,0)"),
                name="IC 95%",
            ))
            style.apply_theme(fig_ml, title=f"Predicción de precio: {mat_c_label}", height=380)
            st.plotly_chart(fig_ml, use_container_width=True)

            # Botón: aplicar predicción al top 5
            if pred["significativo"]:
                if st.button("Aplicar esta predicción a mis 5 productos top →"):
                    precio_futuro = float(predi["precio"].iloc[-1])
                    preds_dict = {id_mat_c: precio_futuro}
                    df_impacto = simulator.impacto_prediccion_en_top5(preds_dict)
                    if not df_impacto.empty:
                        st.markdown("##### Impacto en margen de los 5 productos top por ingresos")
                        fig_imp = go.Figure()
                        fig_imp.add_trace(go.Bar(
                            name="Margen actual %",
                            x=df_impacto["nombre"],
                            y=df_impacto["margen_actual_pct"],
                            marker_color=style.SECONDARY,
                        ))
                        fig_imp.add_trace(go.Bar(
                            name="Margen futuro %",
                            x=df_impacto["nombre"],
                            y=df_impacto["margen_futuro_pct"],
                            marker_color=style.PRIMARY,
                        ))
                        fig_imp.update_layout(
                            **style.base_layout(title=f"Impacto subida {mat_c_label} en top 5 productos"),
                            barmode="group", height=320,
                        )
                        st.plotly_chart(fig_imp, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 6 — ALERTAS
# ════════════════════════════════════════════════════════════════════════════
with t6:
    st.markdown("#### Alertas activas")

    if "alertas_revisadas" not in st.session_state:
        st.session_state["alertas_revisadas"] = set()

    todas_alertas = alerts.generar_alertas()
    conteo = alerts.contar_alertas_por_severidad(todas_alertas)

    calt1, calt2, calt3, calt4 = st.columns(4)
    calt1.metric("Total alertas", len(todas_alertas))
    calt2.metric("🔴 ALTAS", conteo["ALTA"])
    calt3.metric("🟠 MEDIAS", conteo["MEDIA"])
    calt4.metric("🔵 BAJAS", conteo["BAJA"])

    filtro_sev = st.multiselect(
        "Filtrar por severidad:",
        ["ALTA", "MEDIA", "BAJA"],
        default=["ALTA", "MEDIA"],
    )
    mostrar_revisadas = st.checkbox("Mostrar alertas marcadas como revisadas", value=False)

    st.markdown("---")
    severidad_color_class = {"ALTA": "alert-alta", "MEDIA": "alert-media", "BAJA": "alert-baja"}
    severidad_emoji = {"ALTA": "🔴", "MEDIA": "🟠", "BAJA": "🔵"}

    alertas_mostrar = [
        a for a in todas_alertas
        if a["severidad"] in filtro_sev
        and (mostrar_revisadas or a["id"] not in st.session_state["alertas_revisadas"])
    ]

    if not alertas_mostrar:
        st.success("No hay alertas activas para los filtros seleccionados.")

    for alerta in alertas_mostrar:
        revisada = alerta["id"] in st.session_state["alertas_revisadas"]
        css_class = severidad_color_class.get(alerta["severidad"], "")
        em = severidad_emoji.get(alerta["severidad"], "")

        with st.container():
            col_txt, col_btn = st.columns([5, 1])
            with col_txt:
                st.markdown(
                    f'<div class="{css_class}">'
                    f'<b>{em} {alerta["titulo"]}</b><br>'
                    f'<span style="font-size:0.9em">{alerta["descripcion"]}</span><br>'
                    f'<span style="font-size:0.85em; color:#555">📊 {alerta["dato"]}</span><br>'
                    f'<span style="font-size:0.85em; font-style:italic">💡 {alerta["accion"]}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            with col_btn:
                st.markdown("<br>", unsafe_allow_html=True)
                if not revisada:
                    if st.button("✓ Revisada", key=f"rev_{alerta['id']}"):
                        st.session_state["alertas_revisadas"].add(alerta["id"])
                        st.rerun()
                else:
                    st.markdown("✅ Revisada")
