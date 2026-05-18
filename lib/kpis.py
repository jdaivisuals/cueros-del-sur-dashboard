"""Todas las fórmulas de KPI. Única fuente — las páginas solo presentan."""
import pandas as pd
import numpy as np
from typing import Optional
from lib import data


def ventas_periodo(df: pd.DataFrame, mes: Optional[str] = None) -> float:
    """Suma de importe_total. Si mes='2026-04', filtra ese mes."""
    if mes:
        df = df[df["fecha"].dt.to_period("M") == pd.Period(mes)]
    return float(df["importe_total"].sum())


def margen_bruto_periodo(df_vc: pd.DataFrame, mes: Optional[str] = None) -> tuple[float, float]:
    """Devuelve (margen_eur, margen_pct) para el período dado."""
    if mes:
        df_vc = df_vc[df_vc["fecha"].dt.to_period("M") == pd.Period(mes)]
    margen_eur = float(df_vc["margen_linea"].sum())
    ingresos = float(df_vc["importe_total"].sum())
    margen_pct = (margen_eur / ingresos * 100) if ingresos > 0 else 0.0
    return margen_eur, margen_pct


def unidades_ok_periodo(df_rp: pd.DataFrame, mes: Optional[str] = None) -> int:
    if mes:
        df_rp = df_rp[df_rp["fecha"].dt.to_period("M") == pd.Period(mes)]
    return int(df_rp["unidades_ok"].sum())


def pct_rechazo_periodo(df_rp: pd.DataFrame, mes: Optional[str] = None) -> float:
    if mes:
        df_rp = df_rp[df_rp["fecha"].dt.to_period("M") == pd.Period(mes)]
    total = df_rp["unidades_ok"].sum() + df_rp["unidades_rechazo"].sum()
    if total == 0:
        return 0.0
    return float(df_rp["unidades_rechazo"].sum() / total * 100)


def coste_mermas_periodo(df_m: pd.DataFrame, mes: Optional[str] = None) -> float:
    if mes:
        df_m = df_m[df_m["fecha"].dt.to_period("M") == pd.Period(mes)]
    return float(df_m["coste_estimado_eur"].sum())


def evolucion_mensual_ventas(n_meses: int = 12) -> pd.DataFrame:
    """Últimos n_meses de ventas y margen agrupados por mes."""
    df = data.ventas_con_coste()
    monthly = (
        df.groupby("mes")
        .agg(ventas=("importe_total", "sum"), margen=("margen_linea", "sum"))
        .reset_index()
    )
    monthly["mes_str"] = monthly["mes"].astype(str)
    monthly["margen_pct"] = monthly["margen"] / monthly["ventas"] * 100
    return monthly.tail(n_meses)


def top_productos_margen(n: int = 10) -> pd.DataFrame:
    """Top productos por margen %, ordenados desc, usando CSV v2."""
    df = data.costes_reales().copy()
    df = df.sort_values("margen_pct", ascending=False).head(n)
    return df


def tabla_costes_margenes() -> pd.DataFrame:
    """Tabla completa productos × costes × márgenes para Tab Costes."""
    return data.costes_reales().copy()


def heatmap_operarios_secciones() -> pd.DataFrame:
    """Eficiencia (%) operario × sección desde CSV v2."""
    df = data.eficiencia_operarios().copy()
    df["eficiencia_pct"] = 100 + df["desviacion_media_pct"]
    return df


def ranking_operarios(top_n: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (mejores, peores) operarios por eficiencia."""
    df = heatmap_operarios_secciones().sort_values("eficiencia_pct", ascending=False)
    mejores = df.head(top_n).copy()
    peores = df.tail(top_n).copy()
    return mejores, peores


def rechazo_por_seccion() -> pd.DataFrame:
    df = data.eficiencia_operarios().copy()
    return (
        df.groupby("seccion")
        .agg(pct_rechazo=("pct_rechazo", "mean"), unidades_ok=("unidades_ok", "sum"))
        .reset_index()
        .sort_values("pct_rechazo", ascending=False)
    )


def pareto_mermas() -> pd.DataFrame:
    """Causas de merma ordenadas por coste con % acumulado."""
    df_m = data.mermas_bd()
    pareto = (
        df_m.groupby("causa")["coste_estimado_eur"]
        .sum()
        .reset_index()
        .sort_values("coste_estimado_eur", ascending=False)
    )
    pareto["pct"] = pareto["coste_estimado_eur"] / pareto["coste_estimado_eur"].sum() * 100
    pareto["pct_acumulado"] = pareto["pct"].cumsum()
    return pareto


def evolucion_mermas_mensual() -> pd.DataFrame:
    df_m = data.mermas_bd().copy()
    df_m["mes"] = df_m["fecha"].dt.to_period("M")
    return (
        df_m.groupby(["mes", "causa"])["coste_estimado_eur"]
        .sum()
        .reset_index()
        .assign(mes_str=lambda x: x["mes"].astype(str))
    )


def ahorro_mermas(reduccion_pct: float) -> float:
    """€ ahorrados si se reduce el coste total de mermas un X%."""
    total = float(data.mermas_bd()["coste_estimado_eur"].sum())
    return total * reduccion_pct / 100


def kpis_mes_actual_y_anterior() -> dict:
    """Calcula los 6 KPIs del resumen para mes actual y anterior."""
    ultimo = data.ultimo_mes_con_datos()
    periodo = pd.Period(ultimo)
    anterior = str(periodo - 1)

    df_vc = data.ventas_con_coste()
    df_rp = data.registros_produccion()
    df_m = data.mermas_bd()

    def _kpis_mes(mes: str) -> dict:
        v_eur = ventas_periodo(data.ventas(), mes)
        margen_eur, margen_pct = margen_bruto_periodo(df_vc, mes)
        uds_ok = unidades_ok_periodo(df_rp, mes)
        pct_rech = pct_rechazo_periodo(df_rp, mes)
        mermas_eur = coste_mermas_periodo(df_m, mes)
        return dict(
            ventas=v_eur,
            margen_pct=margen_pct,
            margen_eur=margen_eur,
            uds_ok=uds_ok,
            pct_rechazo=pct_rech,
            mermas=mermas_eur,
        )

    actual = _kpis_mes(ultimo)
    ant = _kpis_mes(anterior)

    def delta(v_act, v_ant):
        if v_ant == 0:
            return None
        return (v_act - v_ant) / abs(v_ant) * 100

    return dict(
        mes=ultimo,
        actual=actual,
        anterior=ant,
        deltas={k: delta(actual[k], ant[k]) for k in actual},
    )


def inventario_alertas() -> pd.DataFrame:
    """Materiales con alerta BAJO_MINIMO del CSV validado."""
    df = data.inventario_optimizado()
    return df[df["alerta"].str.contains("MINIMO", na=False)].copy()


def cobertura_inventario() -> pd.DataFrame:
    """Todos los materiales con cobertura en días, ordenados asc."""
    return data.inventario_optimizado().sort_values("cobertura_dias")


def capital_inventario_total() -> float:
    return float(data.inventario_optimizado()["capital_inmovilizado_eur"].sum())


def top_5_productos_ingresos() -> pd.DataFrame:
    df = data.ventas_con_coste()
    return (
        df.groupby(["id_producto", "nombre_producto"])
        .agg(ingresos=("importe_total", "sum"), margen=("margen_linea", "sum"))
        .reset_index()
        .sort_values("ingresos", ascending=False)
        .head(5)
        .assign(margen_pct=lambda x: x["margen"] / x["ingresos"] * 100)
    )


def margen_por_cliente() -> pd.DataFrame:
    return data.rentabilidad_clientes().sort_values("margen_absoluto", ascending=False).copy()


COSTE_PARADA_HORA = 238.0  # €/hora — documentado en informe v2
MERMA_TOTAL_EUR = 8_137.0  # período completo — validado
INGRESOS_TOTALES = 459_813.0
MARGEN_BRUTO_TOTAL = 117_796.0
MARGEN_BRUTO_PCT = 25.6
