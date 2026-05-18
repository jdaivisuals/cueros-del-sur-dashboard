"""Modelos de predicción reutilizables — metodología del informe v2."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from scipy import stats
import streamlit as st
from lib import data


@st.cache_data(ttl=3600)
def predecir_precio_material(id_material: str, horizonte_meses: int = 12) -> dict:
    """
    Regresión lineal sobre histórico de compras del material.
    Devuelve predicción, banda de confianza, R², p-value y flag de fiabilidad.
    Metodología idéntica a la del informe v2.
    """
    df = data.compras()
    df_mat = df[df["id_material"] == id_material].copy()

    if len(df_mat) < 4:
        return {"error": "Datos insuficientes para modelar este material"}

    df_mat = df_mat.sort_values("fecha")
    df_mat["t"] = (df_mat["fecha"] - df_mat["fecha"].min()).dt.days

    X = df_mat["t"].values.reshape(-1, 1)
    y = df_mat["precio_unitario_real"].values

    modelo = LinearRegression()
    modelo.fit(X, y)

    # R² y p-value
    y_pred = modelo.predict(X)
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0

    n = len(y)
    t_stat = modelo.coef_[0] / (np.sqrt(ss_res / (n - 2)) / np.sqrt(np.sum((X.flatten() - X.mean()) ** 2) + 1e-9))
    p_value = float(2 * (1 - stats.t.cdf(abs(t_stat), df=n - 2)))

    # Predicción futura
    t_max = df_mat["t"].max()
    dias_pred = [t_max + 30 * i for i in range(1, horizonte_meses + 1)]
    fechas_pred = [df_mat["fecha"].max() + pd.Timedelta(days=30 * i) for i in range(1, horizonte_meses + 1)]
    precios_pred = modelo.predict(np.array(dias_pred).reshape(-1, 1))

    # Intervalo de confianza 95%
    mse = ss_res / max(n - 2, 1)
    x_mean = X.mean()
    se_pred = np.sqrt(mse * (1 + 1 / n + (np.array(dias_pred) - x_mean) ** 2 / np.sum((X.flatten() - x_mean) ** 2 + 1e-9)))
    t_crit = stats.t.ppf(0.975, df=n - 2)
    ci_upper = precios_pred + t_crit * se_pred
    ci_lower = precios_pred - t_crit * se_pred

    precio_actual = float(df_mat["precio_unitario_real"].iloc[-1])
    precio_12m = float(precios_pred[-1]) if horizonte_meses >= 12 else float(precios_pred[-1])
    variacion_pct = (precio_12m - precio_actual) / precio_actual * 100 if precio_actual > 0 else 0

    significativo = p_value < 0.05

    return {
        "id_material": id_material,
        "precio_actual": precio_actual,
        "r2": round(r2, 4),
        "p_value": round(p_value, 4),
        "significativo": significativo,
        "variacion_pct_12m": round(variacion_pct, 2),
        "historico": df_mat[["fecha", "precio_unitario_real"]].rename(
            columns={"precio_unitario_real": "precio"}
        ),
        "prediccion": pd.DataFrame({
            "fecha": fechas_pred,
            "precio": precios_pred,
            "ci_upper": ci_upper,
            "ci_lower": ci_lower,
        }),
    }


@st.cache_data(ttl=3600)
def predecir_tiempo_produccion(id_producto: str, n_unidades: int) -> dict:
    """
    Estima horas de producción para un lote basándose en el histórico real.
    Devuelve tiempo_estimado y desviación estándar.
    """
    df_rp = data.registros_produccion()
    df_ord = data.ordenes_produccion()

    df = df_rp.merge(df_ord[["id_orden", "id_producto"]], on="id_orden", how="left")
    df_prod = df[df["id_producto"] == id_producto].copy()

    if len(df_prod) < 3:
        return {"error": "Sin suficiente histórico para este producto"}

    df_prod = df_prod[df_prod["unidades_ok"] > 0]
    df_prod["horas_por_unidad"] = df_prod["tiempo_real_horas"] / df_prod["unidades_ok"]

    media = float(df_prod["horas_por_unidad"].mean())
    std = float(df_prod["horas_por_unidad"].std())

    return {
        "id_producto": id_producto,
        "n_unidades": n_unidades,
        "tiempo_estimado_horas": round(media * n_unidades, 2),
        "desviacion_horas": round(std * np.sqrt(n_unidades), 2),
        "horas_por_unidad_media": round(media, 4),
        "n_observaciones": len(df_prod),
    }


@st.cache_data(ttl=3600)
def tiempo_estandar_vs_real() -> pd.DataFrame:
    """Comparativa tiempo estándar vs tiempo real medio por producto."""
    df_rp = data.registros_produccion()
    df_ord = data.ordenes_produccion()
    df_prod = data.productos()

    df = df_rp.merge(df_ord[["id_orden", "id_producto"]], on="id_orden", how="left")
    df = df[df["unidades_ok"] > 0].copy()
    df["h_por_ud"] = df["tiempo_real_horas"] / df["unidades_ok"]

    real_mean = df.groupby("id_producto")["h_por_ud"].mean().reset_index()
    real_mean.columns = ["id_producto", "tiempo_real_medio_horas"]

    resultado = df_prod[["id_producto", "nombre", "tiempo_estandar_horas"]].merge(
        real_mean, on="id_producto", how="left"
    )
    resultado["desviacion_pct"] = (
        (resultado["tiempo_real_medio_horas"] - resultado["tiempo_estandar_horas"])
        / resultado["tiempo_estandar_horas"]
        * 100
    )
    return resultado
