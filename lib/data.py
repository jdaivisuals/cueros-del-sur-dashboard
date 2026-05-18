"""Acceso unificado a BD y CSVs validados v2. Única fuente de verdad."""
import sqlite3
from pathlib import Path
import pandas as pd
import streamlit as st

# Rutas relativas al directorio dashboard/ (raíz del repositorio)
_HERE = Path(__file__).parent.parent
DB_PATH = _HERE / "cueros_del_sur.db"
V2_DIR = _HERE / "output" / "v2"


def _conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ── CSVs validados v2 ─────────────────────────────────────────────────────────

@st.cache_data(ttl=3600)
def costes_reales() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "01_costes_reales.csv")


@st.cache_data(ttl=3600)
def eficiencia_operarios() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "02_eficiencia_operarios.csv")


@st.cache_data(ttl=3600)
def analisis_mermas() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "03_analisis_mermas.csv")


@st.cache_data(ttl=3600)
def prediccion_precios() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "04_prediccion_precios.csv")


@st.cache_data(ttl=3600)
def rentabilidad_clientes() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "05_rentabilidad_cliente.csv")


@st.cache_data(ttl=3600)
def inventario_optimizado() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "06_inventario_optimizado.csv")


@st.cache_data(ttl=3600)
def simulacion_pieles() -> pd.DataFrame:
    return pd.read_csv(V2_DIR / "07_simulacion_pieles.csv")


# ── Tablas de la BD ───────────────────────────────────────────────────────────

@st.cache_data(ttl=3600)
def ventas() -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM ventas", _conn(), parse_dates=["fecha"])
    return df


@st.cache_data(ttl=3600)
def productos() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM productos", _conn())


@st.cache_data(ttl=3600)
def clientes() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM clientes", _conn())


@st.cache_data(ttl=3600)
def materiales() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM materiales", _conn())


@st.cache_data(ttl=3600)
def proveedores() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM proveedores", _conn())


@st.cache_data(ttl=3600)
def compras() -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM compras", _conn(), parse_dates=["fecha"])
    return df


@st.cache_data(ttl=3600)
def registros_produccion() -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM registros_produccion", _conn(), parse_dates=["fecha"])
    return df


@st.cache_data(ttl=3600)
def mermas_bd() -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM mermas", _conn(), parse_dates=["fecha"])
    return df


@st.cache_data(ttl=3600)
def operarios() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM operarios", _conn())


@st.cache_data(ttl=3600)
def ordenes_produccion() -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM ordenes_produccion", _conn(), parse_dates=["fecha_inicio", "fecha_fin"])
    return df


@st.cache_data(ttl=3600)
def escandallos() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM escandallos", _conn())


@st.cache_data(ttl=3600)
def inventario_bd() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM inventario", _conn())


# ── Helpers ───────────────────────────────────────────────────────────────────

@st.cache_data(ttl=3600)
def ventas_con_producto() -> pd.DataFrame:
    """Ventas enriquecidas con nombre de producto y cliente."""
    sql = """
    SELECT v.*, p.nombre AS nombre_producto, p.categoria,
           c.nombre AS nombre_cliente, c.tipo AS tipo_cliente
    FROM ventas v
    JOIN productos p ON v.id_producto = p.id_producto
    JOIN clientes c ON v.id_cliente = c.id_cliente
    """
    df = pd.read_sql(sql, _conn(), parse_dates=["fecha"])
    return df


@st.cache_data(ttl=3600)
def ventas_con_coste() -> pd.DataFrame:
    """Ventas enriquecidas con coste unitario v2 para calcular margen real."""
    v = ventas_con_producto()
    c = costes_reales()[["id_producto", "coste_total_real", "margen_pct"]]
    df = v.merge(c, on="id_producto", how="left")
    df["coste_linea"] = df["cantidad"] * df["coste_total_real"]
    df["margen_linea"] = df["importe_total"] - df["coste_linea"]
    df["mes"] = df["fecha"].dt.to_period("M")
    return df


def ultimo_mes_con_datos() -> str:
    """Devuelve el último mes que tiene datos de ventas (formato YYYY-MM)."""
    df = ventas()
    return str(df["fecha"].dt.to_period("M").max())
