"""Dashboard Formativo — narrativa didáctica scroll guiado."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from lib import data, kpis, ml_models, simulator, style

st.set_page_config(
    page_title="Formativo — Cueros del Sur",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

with open(Path(__file__).parent.parent / "assets" / "style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def seccion(numero: int, titulo: str):
    st.markdown(f"---")
    st.markdown(f"## {numero}. {titulo}")


def pregunta(texto: str):
    st.markdown(
        f'<div class="pregunta-inicial">❓ {texto}</div>',
        unsafe_allow_html=True,
    )


def ia_explico(texto: str):
    st.markdown(
        f'<div style="background:#E8F5E9;border-left:4px solid {style.SUCCESS};'
        f'padding:12px 16px;border-radius:6px;margin:12px 0">'
        f'<b>🤖 Lo que ha hecho la IA:</b> {texto}</div>',
        unsafe_allow_html=True,
    )


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 🎓 Dashboard Formativo — IA para la Marroquinería")
st.markdown(
    "**Cueros del Sur S.L.** · Este espacio muestra cómo la Inteligencia Artificial "
    "analiza datos reales de una empresa de marroquinería. Cada sección: pregunta → datos → modelo → interpretación."
)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 1 — CALIDAD DE DATOS
# ════════════════════════════════════════════════════════════════════════════
seccion(1, "¿Por qué la calidad de los datos importa?")
pregunta("¿Qué pasa si le damos a la IA datos incorrectos?")

st.markdown(
    "Antes de entrenar cualquier modelo, los datos deben ser correctos. "
    "En este proyecto, la auditoría detectó un error crítico: los precios de venta "
    "estaban calculados de forma incorrecta, lo que hacía que pareciera que la empresa tenía pérdidas cuando en realidad tiene beneficios."
)

col1a, col2a = st.columns(2)
with col1a:
    st.markdown("**Datos INCORRECTOS (versión v1 — antes de auditoría)**")
    df_malo = pd.DataFrame({
        "Métrica": ["Ingresos totales", "Margen bruto", "Productos en pérdida", "Clientes rentables"],
        "Valor (erróneo)": ["294.318 €", "−120.807 €", "12 de 20", "3 de 15"],
    })
    st.dataframe(df_malo, use_container_width=True, hide_index=True)
    st.error("La IA con estos datos diría: 'Empresa en crisis, descatalogad 12 productos'")

with col2a:
    st.markdown("**Datos CORRECTOS (versión v2 — validada)**")
    df_bueno = pd.DataFrame({
        "Métrica": ["Ingresos totales", "Margen bruto", "Productos en pérdida", "Clientes rentables"],
        "Valor (correcto)": ["459.813 €", "+117.796 €", "2 de 20", "11 de 15"],
    })
    st.dataframe(df_bueno, use_container_width=True, hide_index=True)
    st.success("Con datos correctos: 'Empresa con margen positivo, solo 2 productos a revisar'")

ia_explico(
    "La IA detectó la inconsistencia al comparar las transacciones de la tabla 'ventas' "
    "con los precios de catálogo. El error era una doble aplicación del factor de descuento "
    "por cliente, que hacía que los ingresos parecieran un 36% menores de lo real."
)

with st.expander("🔍 Para saber más: el error técnico que cambió todo"):
    st.markdown("""
    **Error Crítico 1 — Precio de venta mal calculado:**

    La versión incorrecta calculaba el precio medio por producto así:
    ```sql
    -- INCORRECTO: aplica factor_precio dos veces
    SELECT AVG(precio_unitario * factor_precio) FROM ventas JOIN clientes...
    ```

    La tabla `ventas` **ya guarda el precio real de transacción** (PVP × factor negociado).
    Multiplicar de nuevo por `factor_precio` hacía que los ingresos parecieran un 36% menores.

    **Corrección v2:**
    ```sql
    -- CORRECTO: precio de transacción real está ya en la tabla
    SELECT SUM(importe_total) FROM ventas
    ```

    **Impacto:** Pasamos de "−120.807 € de pérdida" a "+117.796 € de margen positivo".
    Un error de SQL que cambió completamente el diagnóstico de la empresa.
    """)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 2 — COSTE REAL DE FABRICACIÓN
# ════════════════════════════════════════════════════════════════════════════
seccion(2, "Caso 1: ¿Cuánto cuesta de verdad fabricar un bolso?")
pregunta("El precio de venta es 320 €... ¿pero cuánto me cuesta hacerlo?")

df_costes = data.costes_reales()
prod_sec2 = st.selectbox(
    "Elige un producto para ver su escandallo completo:",
    df_costes["nombre"].tolist(),
    key="prod_sec2",
)
fila_s2 = df_costes[df_costes["nombre"] == prod_sec2].iloc[0]

col_s2a, col_s2b = st.columns([2, 3])
with col_s2a:
    st.markdown(f"### {prod_sec2}")
    st.markdown(f"**Categoría:** {fila_s2['categoria']} — {fila_s2['gama']}")

    datos_coste = {
        "Componente": ["Materiales", "Mano de obra directa", "Total coste", "Precio venta real", "Margen €", "Margen %"],
        "Valor": [
            f"{fila_s2['coste_material_unitario']:.2f} €",
            f"{fila_s2['coste_mo_unitario']:.2f} €",
            f"{fila_s2['coste_total_real']:.2f} €",
            f"{fila_s2['precio_efectivo_medio']:.2f} €",
            f"{fila_s2['margen_bruto_eur']:.2f} €",
            f"{fila_s2['margen_pct']:.1f}%",
        ],
    }
    df_coste_detalle = pd.DataFrame(datos_coste)
    st.dataframe(df_coste_detalle, use_container_width=True, hide_index=True)

with col_s2b:
    fig_s2 = go.Figure(go.Waterfall(
        name="Desglose coste → precio",
        orientation="v",
        measure=["relative", "relative", "total", "relative", "total"],
        x=["Materiales", "Mano de obra", "Coste total", "Margen", "Precio venta"],
        y=[
            fila_s2["coste_material_unitario"],
            fila_s2["coste_mo_unitario"],
            0,
            fila_s2["margen_bruto_eur"],
            0,
        ],
        connector={"line": {"color": style.ACCENT}},
        decreasing={"marker": {"color": style.DANGER}},
        increasing={"marker": {"color": style.SUCCESS}},
        totals={"marker": {"color": style.PRIMARY}},
        text=[
            f"{fila_s2['coste_material_unitario']:.1f}€",
            f"{fila_s2['coste_mo_unitario']:.1f}€",
            f"{fila_s2['coste_total_real']:.1f}€",
            f"{fila_s2['margen_bruto_eur']:.1f}€",
            f"{fila_s2['precio_efectivo_medio']:.1f}€",
        ],
        textposition="outside",
    ))
    style.apply_theme(fig_s2, title="De coste a precio: composición del valor", height=340)
    st.plotly_chart(fig_s2, use_container_width=True)

ia_explico(
    "La IA cruzó 6 tablas: escandallos (qué materiales lleva cada producto), "
    "materiales (precio de cada uno), registros de producción (tiempo real empleado), "
    "operarios (salario), ventas (precio real cobrado) y clientes (canal). "
    "En 3 segundos calcula lo que antes requería una hoja de cálculo manual."
)

with st.expander("🔍 Para saber más: las 6 tablas que cruza la IA"):
    st.markdown("""
    Para calcular el coste real de un bolso, la IA ejecuta esta lógica:

    1. **Tabla `escandallos`** → qué materiales usa cada producto y en qué cantidad
    2. **Tabla `materiales`** → precio actual de cada material
    3. **Tabla `registros_produccion`** → cuántas horas reales tardó cada operario
    4. **Tabla `operarios`** → salario bruto anual (÷ 2.080 horas = coste/hora)
    5. **Tabla `ventas`** → precio real de transacción cobrado al cliente
    6. **Tabla `clientes`** → canal de venta (online, mayorista, pop-up...)

    El coste de mano de obra se calcula como:
    ```
    Coste MO = SUM(tiempo_real × salario/2080) / SUM(unidades_ok)
    ```

    **Por qué 2.080 horas:** 52 semanas × 40 horas/semana = jornada laboral completa anual.
    """)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 3 — ESTIMACIÓN DE TIEMPOS
# ════════════════════════════════════════════════════════════════════════════
seccion(3, "Caso 2: ¿Cuánto tarda en hacerse un lote?")
pregunta("Si voy a fabricar 100 bolsos, ¿cuántas horas necesito planificar?")

col_s3a, col_s3b = st.columns(2)
with col_s3a:
    prod_s3 = st.selectbox("Elige un producto:", df_costes["nombre"].tolist(), key="prod_s3")
    id_prod_s3 = df_costes[df_costes["nombre"] == prod_s3]["id_producto"].values[0]
    n_uds_s3 = st.slider("Número de unidades del lote:", 10, 500, 100, 10)

with col_s3b:
    pred_t = ml_models.predecir_tiempo_produccion(id_prod_s3, n_uds_s3)
    if "error" not in pred_t:
        st.markdown(f"### Estimación para {n_uds_s3} unidades de '{prod_s3}'")
        ct1, ct2, ct3 = st.columns(3)
        ct1.metric("Horas estimadas", f"{pred_t['tiempo_estimado_horas']:.1f} h")
        ct2.metric("Desviación ±", f"{pred_t['desviacion_horas']:.1f} h")
        ct3.metric("Basado en", f"{pred_t['n_observaciones']} registros reales")

# Comparativa estándar vs real
st.markdown("##### ¿Por qué los tiempos estándar están mal calibrados?")
df_ts = ml_models.tiempo_estandar_vs_real()
if not df_ts.empty and len(df_ts) > 0:
    df_ts_plot = df_ts.dropna(subset=["tiempo_real_medio_horas"]).head(10)
    fig_ts = go.Figure()
    fig_ts.add_trace(go.Bar(
        name="Tiempo estándar (h/ud)",
        x=df_ts_plot["nombre"],
        y=df_ts_plot["tiempo_estandar_horas"],
        marker_color=style.WARNING,
    ))
    fig_ts.add_trace(go.Bar(
        name="Tiempo real medio (h/ud)",
        x=df_ts_plot["nombre"],
        y=df_ts_plot["tiempo_real_medio_horas"],
        marker_color=style.PRIMARY,
    ))
    fig_ts.update_layout(
        **style.base_layout(title="Tiempo estándar vs real por producto (horas/unidad)"),
        barmode="group", height=340,
        xaxis_tickangle=-30,
    )
    st.plotly_chart(fig_ts, use_container_width=True)

ia_explico(
    "Comparando 500 registros de producción real contra los tiempos estándar del sistema, "
    "la IA detectó que todos los operarios trabajan entre un 70% y 78% más rápido de lo que "
    "dicen los estándares. Esto significa que el sistema de planificación trabaja con datos "
    "que sobreestiman el tiempo en unas 4 veces."
)

with st.expander("🔍 Para saber más: el modelo de estimación de tiempos"):
    st.markdown("""
    **Cómo funciona la estimación:**

    1. Tomamos todos los registros reales de producción del producto seleccionado
    2. Calculamos horas reales por unidad producida: `tiempo_real / unidades_ok`
    3. La media nos da el tiempo esperado por unidad
    4. La desviación estándar × √N nos da la incertidumbre del lote

    **El modelo aprende del histórico de 500 registros.** No predice el futuro, sino que
    extrapola el rendimiento pasado. Si contratamos a un operario nuevo o cambiamos el
    proceso, habría que recalibrar.

    **Sobre la desviación:** Con la raíz cuadrada de N, la estimación mejora con lotes
    más grandes (ley de los grandes números).
    """)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 4 — PREDICCIÓN DE PRECIOS
# ════════════════════════════════════════════════════════════════════════════
seccion(4, "Caso 3: ¿Va a subir el precio de tu materia prima?")
pregunta("El forro de seda que uso ha subido un 7% este año... ¿seguirá subiendo?")

df_mats_s4 = data.materiales()[["id_material", "nombre"]].copy()
mat_s4_label = st.selectbox(
    "Elige un material:",
    (df_mats_s4["nombre"] + " (" + df_mats_s4["id_material"] + ")").tolist(),
    index=0,
    key="mat_s4",
)
id_mat_s4 = mat_s4_label.split("(")[-1].rstrip(")")

pred_s4 = ml_models.predecir_precio_material(id_mat_s4, 12)

if "error" not in pred_s4:
    if not pred_s4["significativo"]:
        st.warning(
            f"⚠️ Para este material, el modelo no encuentra una tendencia estadísticamente "
            f"significativa (p={pred_s4['p_value']:.3f}). "
            "Esto no significa que el precio no vaya a cambiar — significa que "
            "no tenemos suficientes datos o que el precio fluctúa de forma irregular."
        )

    cp1, cp2, cp3, cp4 = st.columns(4)
    cp1.metric("Precio actual", f"{pred_s4['precio_actual']:.2f} €")
    cp2.metric("Predicción 12m", f"{pred_s4['prediccion']['precio'].iloc[-1]:.2f} €",
               delta=f"{pred_s4['variacion_pct_12m']:+.1f}%",
               delta_color="inverse" if pred_s4['variacion_pct_12m'] > 0 else "normal")
    cp3.metric("R² (bondad del ajuste)", f"{pred_s4['r2']:.3f}")
    cp4.metric("p-valor", f"{pred_s4['p_value']:.4f}",
               delta="Significativo" if pred_s4["significativo"] else "No significativo",
               delta_color="normal" if pred_s4["significativo"] else "inverse")

    fig_s4 = go.Figure()
    hist = pred_s4["historico"]
    predi = pred_s4["prediccion"]

    fig_s4.add_trace(go.Scatter(
        x=hist["fecha"], y=hist["precio"],
        name="Precio histórico real", mode="lines+markers",
        line=dict(color=style.PRIMARY, width=2.5),
        marker=dict(size=6),
    ))
    fig_s4.add_trace(go.Scatter(
        x=predi["fecha"], y=predi["precio"],
        name="Predicción IA", mode="lines+markers",
        line=dict(color=style.DANGER, width=2.5, dash="dash"),
        marker=dict(size=8, symbol="diamond"),
    ))
    fig_s4.add_trace(go.Scatter(
        x=pd.concat([predi["fecha"], predi["fecha"][::-1]]),
        y=pd.concat([predi["ci_upper"], predi["ci_lower"][::-1]]),
        fill="toself",
        fillcolor="rgba(198,40,40,0.12)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Intervalo de confianza 95%",
    ))
    fig_s4.add_vline(
        x=hist["fecha"].max(),
        line_dash="dot", line_color=style.SECONDARY,
        annotation_text="Hoy",
        annotation_position="top",
    )
    style.apply_theme(fig_s4, title=f"Predicción de precio: {mat_s4_label}", height=400)
    st.plotly_chart(fig_s4, use_container_width=True)

ia_explico(
    "La IA aplica una regresión lineal sobre el histórico de precios de compra. "
    "Encuentra la 'línea de tendencia' que mejor se ajusta a los datos pasados "
    "y la prolonga hacia el futuro. La banda sombreada es el intervalo de confianza: "
    "hay un 95% de probabilidades de que el precio real quede dentro de esa zona."
)

with st.expander("🔍 Para saber más: regresión lineal en lenguaje claro"):
    st.markdown("""
    **¿Qué es una regresión lineal?**

    Imagina que pones todos tus precios de compra en un papel cuadriculado y dibujas
    una línea recta que pase lo más cerca posible de todos los puntos. Eso es la regresión lineal.

    - **R² (R cuadrado):** Mide qué tan bien se ajusta la línea.
      - R²=1.0 → la línea pasa por todos los puntos exactamente
      - R²=0.0 → los puntos no siguen ninguna tendencia
      - R²=0.91 para el forro seda → muy buen ajuste, tendencia clara

    - **p-valor:** Mide si la tendencia es real o podría ser casualidad.
      - p < 0.05 → "hay menos de 5% de probabilidades de que esto sea suerte"
      - p = 0.28 (forro microfibra) → podría ser casualidad, no fiable

    **Limitaciones importantes (señaladas en la auditoría):**
    - La regresión lineal asume que la tendencia continuará igual → puede fallar ante cambios de mercado
    - Solo tenemos ~2 años de datos → pocas observaciones para ciertos materiales
    - No incluye factores externos: inflación, geopolítica, estacionalidad del sector curtido
    - **Solo 2 de los 5 materiales analizados tienen modelos estadísticamente fiables**
    """)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 5 — DETECCIÓN DE INEFICIENCIAS
# ════════════════════════════════════════════════════════════════════════════
seccion(5, "Caso 4: ¿Dónde se pierde dinero sin que nadie lo vea?")
pregunta("¿Hay operarios trabajando peor sin que me haya dado cuenta?")

df_ef_s5 = data.eficiencia_operarios().copy()
df_ef_s5["eficiencia_pct"] = 100 + df_ef_s5["desviacion_media_pct"]
df_ef_s5["operario"] = df_ef_s5["nombre"] + " " + df_ef_s5["apellidos"]

fig_s5 = px.scatter(
    df_ef_s5,
    x="eficiencia_pct",
    y="pct_rechazo",
    color="seccion",
    size="unidades_ok",
    size_max=35,
    text="nombre",
    color_discrete_sequence=style.COLOR_SEQ,
    hover_data={"operario": True, "seccion": True, "eficiencia_pct": ":.1f", "pct_rechazo": ":.1f"},
    labels={
        "eficiencia_pct": "Eficiencia % (respecto a tiempo estándar)",
        "pct_rechazo": "% de unidades rechazadas",
        "seccion": "Sección",
    },
)
fig_s5.update_traces(textposition="top center", textfont_size=9)
fig_s5.add_vline(x=100, line_dash="dash", line_color=style.SECONDARY,
                 annotation_text="Estándar 100%")
fig_s5.add_hline(y=5, line_dash="dash", line_color=style.DANGER,
                 annotation_text="Umbral rechazo 5%", annotation_position="right")
style.apply_theme(fig_s5, title="Mapa de eficiencia y calidad por operario", height=420)
st.plotly_chart(fig_s5, use_container_width=True)

st.markdown("""
**¿Cómo leer este gráfico?**
- **Eje horizontal:** Eficiencia. Todos los operarios están por encima del 100%
  (trabajan más rápido que el estándar). Esto nos dice que los estándares están mal calibrados.
- **Eje vertical:** Tasa de rechazo. Cuanto más abajo, mejor calidad.
- **Tamaño del círculo:** Volumen de producción.
- **El cuadrante ideal:** Derecha y abajo (alta eficiencia + baja tasa de rechazo).
""")

# Caso concreto
peor_eficiencia = df_ef_s5.sort_values("eficiencia_pct").iloc[0]
st.markdown(f"""
**Caso concreto extraído de los datos reales:**

El operario con menor eficiencia relativa es **{peor_eficiencia['operario']}**
(sección {peor_eficiencia['seccion']}), con una eficiencia del
**{peor_eficiencia['eficiencia_pct']:.1f}%** y una tasa de rechazo del
**{peor_eficiencia['pct_rechazo']:.1f}%**.

Esto **no significa que trabaje mal** — significa que trabaja
{abs(peor_eficiencia['desviacion_media_pct']):.0f}% más lento que sus compañeros.
Puede ser una persona recién incorporada, en formación, o asignada a las piezas más complejas.
**La IA detecta el patrón; tú decides la causa y la acción.**
""")

ia_explico(
    "La IA calculó para cada operario: (tiempo estándar esperado − tiempo real) / tiempo estándar. "
    "Cuando este número es negativo, el operario va más rápido de lo esperado. "
    "Cruzar esto con la tasa de rechazo permite detectar si alguien va rápido pero con baja calidad, "
    "o lento y con calidad impecable."
)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 6 — SIMULADOR DIDÁCTICO
# ════════════════════════════════════════════════════════════════════════════
seccion(6, "Caso 5: ¿Y si bajo la calidad de la piel para subir el margen?")
pregunta("Tengo una piel más barata disponible. ¿Vale la pena cambiarla?")

st.markdown("""
Vamos a ver paso a paso qué pasa cuando sustituimos el material principal de un bolso
por uno de menor coste. La IA calculará automáticamente el impacto en margen.
""")

st.markdown("**Paso 1:** Elige el producto que quieres analizar")
prod_s6 = st.selectbox("Producto:", df_costes["nombre"].tolist(), key="prod_s6")
id_prod_s6 = df_costes[df_costes["nombre"] == prod_s6]["id_producto"].values[0]

st.markdown("**Paso 2:** Elige el material alternativo")
df_mats_s6 = data.materiales()[["id_material", "nombre", "precio_unitario", "gama"]].copy()
df_mats_s6["label"] = (
    df_mats_s6["nombre"] + " — " +
    df_mats_s6["precio_unitario"].apply(lambda x: f"{x:.2f} €") +
    " (" + df_mats_s6["gama"] + ")"
)
mat_s6_label = st.selectbox("Material alternativo:", df_mats_s6["label"].tolist(), key="mat_s6")
id_mat_s6 = df_mats_s6[df_mats_s6["label"] == mat_s6_label]["id_material"].values[0]

st.markdown("**Paso 3:** ¿Cuánto podría subir la merma con el nuevo material?")
merma_s6 = st.select_slider(
    "Incremento de merma esperado:",
    options=[0, 10, 20, 30, 50],
    value=0,
    format_func=lambda x: f"+{x}% de merma",
)

res_s6 = simulator.simular_cambio_material(id_prod_s6, id_mat_s6, merma_s6)

if "error" not in res_s6:
    st.markdown("---")
    st.markdown("**Resultado:**")
    cs1, cs2, cs3 = st.columns(3)
    delta_c_s6 = res_s6["delta_coste"]
    cs1.metric(
        "Cambio en coste",
        f"{res_s6['coste_nuevo']:.2f} €",
        delta=f"{delta_c_s6:+.2f} € vs actual",
        delta_color="inverse" if delta_c_s6 > 0 else "normal",
    )
    cs2.metric(
        "Margen antes",
        f"{res_s6['margen_base_pct']:.1f}%",
    )
    cs3.metric(
        "Margen después",
        f"{res_s6['margen_nuevo_pct']:.1f}%",
        delta=f"{res_s6['delta_margen_pct']:+.1f}%",
        delta_color="normal" if res_s6["delta_margen_pct"] >= 0 else "inverse",
    )

    if res_s6["margen_nuevo_pct"] < 0:
        st.error(
            "Con este cambio, el producto entraría en pérdidas. "
            "Estarías vendiéndolo por debajo de su coste de producción."
        )
    elif res_s6["margen_nuevo_pct"] < 15:
        st.warning(
            "El margen quedaría por debajo del mínimo recomendado (15%). "
            "Analiza si el ahorro compensa el riesgo de perder calidad."
        )
    else:
        st.success(
            f"El cambio mejora el margen en {res_s6['delta_margen_pct']:+.1f} puntos. "
            "Considera también el impacto en la percepción de calidad del cliente."
        )

ia_explico(
    "La IA recalculó el escandallo completo del producto: qué materiales usa, cuánto cuesta cada uno, "
    "y cuánto aumentaría el coste de merma si la nueva piel tiene peor rendimiento. "
    "La mano de obra se mantiene igual porque el proceso de corte y cosido no cambia. "
    "El resultado es instantáneo y reproducible."
)

with st.expander("🔍 Para saber más: cómo se calcula el coste de merma"):
    st.markdown(f"""
    **Metodología declarada (informe v2, sección 7):**

    El coste de merma por simulación se calcula como:
    ```
    coste_merma_por_incidente = total_merma_del_producto / número_de_incidencias_históricas
    ```

    Por ejemplo, para el Bolso Tote Sevilla (PRD001):
    - Total mermas históricas: 348,16 €
    - Número de incidencias: 7
    - Coste por incidente base: 49,74 €

    Si el nuevo material tiene un 10% más de merma:
    - Coste por incidente nuevo: 49,74 € × 1,10 = 54,71 €

    **Limitación importante:** Este es un coste por incidente, no por unidad producida.
    Si la producción escala mucho, habría que recalibrar el modelo con más datos.
    """)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 7 — LO QUE LA IA NO HACE
# ════════════════════════════════════════════════════════════════════════════
seccion(7, "Lo que la IA NO hace (y es importante que sepas)")
pregunta("¿Puedo fiarme de todo lo que me diga la IA?")

st.markdown("""
La IA es una herramienta muy potente para detectar patrones en datos históricos,
pero hay cosas que **ningún modelo puede hacer por ti**.
Este es quizás el apartado más importante de todo el dashboard.
""")

limitaciones = [
    {
        "titulo": "La IA no toma decisiones",
        "detalle": "La IA te dice 'este cliente tiene margen negativo'. Tú decides si renegociar, "
                   "eliminar el contrato, o mantenerlo por razones estratégicas. La responsabilidad "
                   "de la decisión es siempre humana.",
        "emoji": "⚖️",
    },
    {
        "titulo": "La IA no conoce el contexto de negocio",
        "detalle": "Que un cliente tenga margen negativo puede ser una inversión estratégica "
                   "(acceso a un mercado, visibilidad de marca, prueba piloto). Los datos no "
                   "capturan estos matices. Solo tú los conoces.",
        "emoji": "🧠",
    },
    {
        "titulo": "La IA no valida la calidad de los datos",
        "detalle": "Si los datos de entrada están mal (como ocurrió en la v1 de este proyecto), "
                   "el análisis estará mal. La IA aprende de lo que le das. 'Garbage in, garbage out'. "
                   "Siempre hay que auditar los resultados.",
        "emoji": "🗑️",
    },
    {
        "titulo": "Las predicciones tienen incertidumbre",
        "detalle": "La predicción de precios de materiales asume que la tendencia histórica continuará. "
                   "Una crisis de suministros, un cambio de proveedor, o un acuerdo comercial pueden "
                   "invalidar el modelo de un día para otro.",
        "emoji": "📉",
    },
    {
        "titulo": "La IA no sabe de artesanía",
        "detalle": "Los datos pueden decir que una piel más barata mantiene el margen. "
                   "La IA no puede evaluar si esa piel tiene el tacto, el olor, o la durabilidad "
                   "que tus clientes esperan. El criterio profesional del artesano es irreemplazable.",
        "emoji": "🤝",
    },
    {
        "titulo": "Los modelos se quedan obsoletos",
        "detalle": "Un modelo entrenado con datos de 2024–2026 puede no ser válido en 2028. "
                   "Los patrones de producción, los precios de mercado y los hábitos de compra "
                   "evolucionan. Los modelos necesitan reentrenamiento periódico.",
        "emoji": "⏰",
    },
]

for lim in limitaciones:
    with st.expander(f"{lim['emoji']} {lim['titulo']}"):
        st.markdown(lim["detalle"])

st.info(
    "**Conclusión:** La IA en este proyecto es un copiloto, no un piloto. "
    "Te da información más rápida y completa que cualquier hoja de cálculo, "
    "pero el juicio final sobre qué hacer con esa información es siempre tuyo."
)

# ════════════════════════════════════════════════════════════════════════════
# SECCIÓN 8 — CONFIDENCIALIDAD Y SEGURIDAD
# ════════════════════════════════════════════════════════════════════════════
seccion(8, "Confidencialidad y seguridad de los datos")
pregunta("¿Puedo enviar mis datos de producción a una IA en internet?")

st.markdown("""
Este es un tema crítico para cualquier empresa que quiera usar IA con datos reales.
Antes de usar herramientas de IA (ChatGPT, Copilot, Claude...) con datos de tu empresa,
hay que entender los riesgos.
""")

col_r1, col_r2 = st.columns(2)

with col_r1:
    st.markdown("#### ⚠️ Riesgos de los sistemas abiertos")
    riesgos = [
        "Los datos enviados a IA públicas pueden usarse para entrenar futuros modelos",
        "Precios de venta, márgenes y clientes son información competitiva sensible",
        "Los salarios y datos de operarios están protegidos por el RGPD",
        "Un proveedor podría ver tu estructura de costes si filtras datos sin anonimizar",
        "Las integraciones de terceros pueden almacenar consultas indefinidamente",
    ]
    for r in riesgos:
        st.markdown(f"• {r}")

with col_r2:
    st.markdown("#### ✅ Buenas prácticas")
    buenas = [
        "Usa modelos de IA desplegados en tu propia infraestructura para datos sensibles",
        "Anonimiza los datos antes de enviarlos: 'Producto A' en vez de 'Bolso Crossbody Cádiz'",
        "Lee los términos de uso de cualquier herramienta de IA antes de usarla",
        "Define qué datos son públicos, internos y confidenciales en tu empresa",
        "Este dashboard funciona en local — los datos nunca salen de tu red",
        "Aplica control de acceso: solo los roles que necesitan cada métrica deben verla",
    ]
    for b in buenas:
        st.markdown(f"• {b}")

st.success(
    "**Este dashboard está diseñado para funcionar en local o en un entorno privado.** "
    "Los datos de Cueros del Sur S.L. nunca se envían a ningún servidor externo. "
    "Todo el cálculo ocurre en tu máquina o en tu servidor privado de Streamlit."
)

with st.expander("🔍 Para saber más: RGPD y datos de empleados"):
    st.markdown("""
    El **Reglamento General de Protección de Datos (RGPD)** establece que los datos
    de empleados (salarios, rendimiento, identificación) son datos personales y requieren:

    1. **Base legal** para su tratamiento (relación laboral, interés legítimo)
    2. **Información al empleado** sobre cómo se usan sus datos
    3. **Limitación de acceso** — solo quien necesite los datos para su función
    4. **Derecho de acceso y rectificación** — el empleado puede solicitar sus datos

    En el contexto de este dashboard: los datos de eficiencia individual por operario
    son datos personales. Si este dashboard se expone a terceros, considera anonimizar
    los nombres y mostrar solo datos agregados por sección.
    """)

st.markdown(
    '<p style="text-align:center; color:#BCAAA4; font-size:0.8em; margin-top:60px">'
    'Cueros del Sur S.L. · Dashboard Formativo · Datos validados post-auditoría · Mayo 2026<br>'
    'Todos los cálculos son reproducibles desde cueros_del_sur.db'
    '</p>',
    unsafe_allow_html=True,
)
