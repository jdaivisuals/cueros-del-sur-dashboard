"""Página de diagnóstico — verificación de integridad de datos vs informe v2."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
from lib import data, kpis, style

st.set_page_config(
    page_title="Diagnóstico — Cueros del Sur",
    page_icon="🔧",
    layout="wide",
)

st.markdown("# 🔧 Página de Diagnóstico")
st.markdown("Verifica que los datos cargados coinciden con el informe validado v2.")
st.warning(
    "Esta página es para uso interno de auditoría. "
    "No está enlazada desde la página principal. URL: `/99_🔧_Diagnóstico`"
)
st.markdown("---")

# ── Verificación de archivos ──────────────────────────────────────────────────
st.markdown("### 1. Estado de los archivos fuente")

archivos = {
    "Base de datos": data.DB_PATH,
    "Costes reales (v2)": data.V2_DIR / "01_costes_reales.csv",
    "Eficiencia operarios (v2)": data.V2_DIR / "02_eficiencia_operarios.csv",
    "Análisis mermas (v2)": data.V2_DIR / "03_analisis_mermas.csv",
    "Predicción precios (v2)": data.V2_DIR / "04_prediccion_precios.csv",
    "Rentabilidad clientes (v2)": data.V2_DIR / "05_rentabilidad_cliente.csv",
    "Inventario optimizado (v2)": data.V2_DIR / "06_inventario_optimizado.csv",
    "Simulación pieles (v2)": data.V2_DIR / "07_simulacion_pieles.csv",
}

filas_estado = []
for nombre, ruta in archivos.items():
    existe = ruta.exists()
    tamano = f"{ruta.stat().st_size / 1024:.1f} KB" if existe else "—"
    mtime = datetime.fromtimestamp(ruta.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if existe else "—"
    filas_estado.append({
        "Archivo": nombre,
        "Existe": "✅" if existe else "❌",
        "Tamaño": tamano,
        "Última modificación": mtime,
    })

st.dataframe(pd.DataFrame(filas_estado), use_container_width=True, hide_index=True)

# ── Totales clave ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 2. Verificación de totales clave vs informe v2")

VALORES_ESPERADOS = {
    "Ingresos totales (€)": (kpis.INGRESOS_TOTALES, 1.0),
    "Margen bruto total (€)": (kpis.MARGEN_BRUTO_TOTAL, 1.0),
    "Margen bruto %": (kpis.MARGEN_BRUTO_PCT, 0.1),
}

try:
    v_ventas = data.ventas()
    v_costes = data.costes_reales()
    v_clientes = data.rentabilidad_clientes()
    v_inv = data.inventario_optimizado()

    ingresos_calc = float(v_ventas["importe_total"].sum())
    margen_calc = float(v_clientes["margen_absoluto"].sum())
    margen_pct_calc = margen_calc / ingresos_calc * 100 if ingresos_calc > 0 else 0

    checks = [
        {
            "Métrica": "Ingresos totales",
            "Esperado (v2)": f"{kpis.INGRESOS_TOTALES:,.2f} €",
            "Calculado": f"{ingresos_calc:,.2f} €",
            "Diferencia": f"{abs(ingresos_calc - kpis.INGRESOS_TOTALES):.2f} €",
            "Estado": "✅ OK" if abs(ingresos_calc - kpis.INGRESOS_TOTALES) < 1.0 else "❌ DIVERGENCIA",
        },
        {
            "Métrica": "Margen bruto total",
            "Esperado (v2)": f"{kpis.MARGEN_BRUTO_TOTAL:,.2f} €",
            "Calculado": f"{margen_calc:,.2f} €",
            "Diferencia": f"{abs(margen_calc - kpis.MARGEN_BRUTO_TOTAL):.2f} €",
            "Estado": "✅ OK" if abs(margen_calc - kpis.MARGEN_BRUTO_TOTAL) < 1.0 else "❌ DIVERGENCIA",
        },
        {
            "Métrica": "Margen bruto %",
            "Esperado (v2)": f"{kpis.MARGEN_BRUTO_PCT:.1f}%",
            "Calculado": f"{margen_pct_calc:.2f}%",
            "Diferencia": f"{abs(margen_pct_calc - kpis.MARGEN_BRUTO_PCT):.2f}%",
            "Estado": "✅ OK" if abs(margen_pct_calc - kpis.MARGEN_BRUTO_PCT) < 0.2 else "❌ DIVERGENCIA",
        },
        {
            "Métrica": "Productos en pérdida",
            "Esperado (v2)": "2",
            "Calculado": str((v_costes["margen_pct"] < 0).sum()),
            "Diferencia": "—",
            "Estado": "✅ OK" if (v_costes["margen_pct"] < 0).sum() == 2 else "❌ DIVERGENCIA",
        },
        {
            "Métrica": "Clientes rentables",
            "Esperado (v2)": "11",
            "Calculado": str((v_clientes["margen_absoluto"] > 0).sum()),
            "Diferencia": "—",
            "Estado": "✅ OK" if (v_clientes["margen_absoluto"] > 0).sum() == 11 else "❌ DIVERGENCIA",
        },
        {
            "Métrica": "Materiales bajo mínimo",
            "Esperado (v2)": "4",
            "Calculado": str(v_inv["alerta"].str.contains("MINIMO", na=False).sum()),
            "Diferencia": "—",
            "Estado": "✅ OK" if v_inv["alerta"].str.contains("MINIMO", na=False).sum() == 4 else "❌ DIVERGENCIA",
        },
        {
            "Métrica": "Capital inventario total",
            "Esperado (v2)": "75.297,21 €",
            "Calculado": f"{v_inv['capital_inmovilizado_eur'].sum():,.2f} €",
            "Diferencia": f"{abs(v_inv['capital_inmovilizado_eur'].sum() - 75297.21):.2f} €",
            "Estado": "✅ OK" if abs(v_inv["capital_inmovilizado_eur"].sum() - 75297.21) < 1.0 else "❌ DIVERGENCIA",
        },
    ]

    df_checks = pd.DataFrame(checks)
    todos_ok = all("✅" in r["Estado"] for r in checks)
    if todos_ok:
        st.success("Todos los totales coinciden con el informe v2.")
    else:
        st.error("Hay divergencias. Revisa los campos marcados con ❌.")

    st.dataframe(df_checks, use_container_width=True, hide_index=True)

except Exception as e:
    st.error(f"Error al cargar datos: {e}")

# ── Integridad referencial ────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 3. Integridad referencial básica")

try:
    conn = sqlite3.connect(data.DB_PATH)
    checks_ref = []

    # Ventas → productos
    res = conn.execute(
        "SELECT COUNT(*) FROM ventas v LEFT JOIN productos p ON v.id_producto = p.id_producto WHERE p.id_producto IS NULL"
    ).fetchone()[0]
    checks_ref.append({"Check": "Ventas con producto inexistente", "Filas afectadas": res, "Estado": "✅ OK" if res == 0 else f"❌ {res} huérfanos"})

    # Ventas → clientes
    res = conn.execute(
        "SELECT COUNT(*) FROM ventas v LEFT JOIN clientes c ON v.id_cliente = c.id_cliente WHERE c.id_cliente IS NULL"
    ).fetchone()[0]
    checks_ref.append({"Check": "Ventas con cliente inexistente", "Filas afectadas": res, "Estado": "✅ OK" if res == 0 else f"❌ {res} huérfanos"})

    # Escandallos → productos
    res = conn.execute(
        "SELECT COUNT(*) FROM escandallos e LEFT JOIN productos p ON e.id_producto = p.id_producto WHERE p.id_producto IS NULL"
    ).fetchone()[0]
    checks_ref.append({"Check": "Escandallos con producto inexistente", "Filas afectadas": res, "Estado": "✅ OK" if res == 0 else f"❌ {res} huérfanos"})

    # Escandallos → materiales
    res = conn.execute(
        "SELECT COUNT(*) FROM escandallos e LEFT JOIN materiales m ON e.id_material = m.id_material WHERE m.id_material IS NULL"
    ).fetchone()[0]
    checks_ref.append({"Check": "Escandallos con material inexistente", "Filas afectadas": res, "Estado": "✅ OK" if res == 0 else f"❌ {res} huérfanos"})

    # Registros producción → órdenes
    res = conn.execute(
        "SELECT COUNT(*) FROM registros_produccion r LEFT JOIN ordenes_produccion o ON r.id_orden = o.id_orden WHERE o.id_orden IS NULL"
    ).fetchone()[0]
    checks_ref.append({"Check": "Registros producción con orden inexistente", "Filas afectadas": res, "Estado": "✅ OK" if res == 0 else f"❌ {res} huérfanos"})

    # Mermas → productos
    res = conn.execute(
        "SELECT COUNT(*) FROM mermas m LEFT JOIN productos p ON m.id_producto = p.id_producto WHERE p.id_producto IS NULL"
    ).fetchone()[0]
    checks_ref.append({"Check": "Mermas con producto inexistente", "Filas afectadas": res, "Estado": "✅ OK" if res == 0 else f"❌ {res} huérfanos"})

    conn.close()

    df_ref = pd.DataFrame(checks_ref)
    todos_ref_ok = all("✅" in r["Estado"] for r in checks_ref)
    if todos_ref_ok:
        st.success("Integridad referencial correcta: no hay registros huérfanos.")
    else:
        st.warning("Hay registros huérfanos. Ver detalle.")
    st.dataframe(df_ref, use_container_width=True, hide_index=True)

except Exception as e:
    st.error(f"Error en check de integridad: {e}")

# ── Fechas y cobertura ────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 4. Cobertura temporal de los datos")

try:
    conn = sqlite3.connect(data.DB_PATH)
    tablas_fechas = {
        "ventas": "fecha",
        "registros_produccion": "fecha",
        "mermas": "fecha",
        "compras": "fecha",
    }
    rows = []
    for tabla, col in tablas_fechas.items():
        r = conn.execute(f"SELECT MIN({col}), MAX({col}), COUNT(*) FROM {tabla}").fetchone()
        rows.append({"Tabla": tabla, "Fecha mínima": r[0], "Fecha máxima": r[1], "Registros": r[2]})
    conn.close()
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.markdown(f"**Último mes con datos de ventas:** `{data.ultimo_mes_con_datos()}`")
except Exception as e:
    st.error(f"Error: {e}")

# ── Firma ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    f'<p style="color:#BCAAA4; font-size:0.8em">'
    f'Diagnóstico ejecutado: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} · '
    f'BD: {data.DB_PATH} · v2: {data.V2_DIR}'
    f'</p>',
    unsafe_allow_html=True,
)
