"""Lógica del simulador de escenarios — metodología validada v2."""
import pandas as pd
import numpy as np
from lib import data


def simular_cambio_material(
    id_producto: str,
    id_material_nuevo: str,
    incremento_merma_pct: float = 0.0,
) -> dict:
    """
    Simula el impacto de sustituir el material principal de un producto.
    incremento_merma_pct: % adicional de coste merma (0=sin cambio, 10=+10%).
    Metodología: misma que CSV07 (merma por incidente, MO real).
    """
    costes = data.costes_reales()
    mats = data.materiales()
    esc = data.escandallos()
    mermas_raw = data.mermas_bd()

    fila_base = costes[costes["id_producto"] == id_producto]
    if fila_base.empty:
        return {"error": f"Producto {id_producto} no encontrado"}

    base = fila_base.iloc[0]

    mat_nuevo = mats[mats["id_material"] == id_material_nuevo]
    if mat_nuevo.empty:
        return {"error": f"Material {id_material_nuevo} no encontrado"}

    mat_nuevo = mat_nuevo.iloc[0]

    # Coste material nuevo: cantidad escandallo × precio actual material nuevo
    esc_prod = esc[esc["id_producto"] == id_producto]
    # Identificar material principal (el de mayor coste en el escandallo actual)
    mats_prod = esc_prod.merge(mats[["id_material", "precio_unitario", "nombre"]], on="id_material", how="left")
    mats_prod["coste_linea"] = mats_prod["cantidad"] * mats_prod["precio_unitario"]

    # Sustituimos el material de mayor coste por el nuevo
    mat_principal_id = mats_prod.sort_values("coste_linea", ascending=False).iloc[0]["id_material"]

    coste_mat_base = float(base["coste_material_unitario"])
    coste_mat_principal = float(
        mats_prod[mats_prod["id_material"] == mat_principal_id]["coste_linea"].sum()
    )
    coste_otros_mats = coste_mat_base - coste_mat_principal

    # Nuevo coste del material principal
    cantidad_principal = float(
        mats_prod[mats_prod["id_material"] == mat_principal_id]["cantidad"].sum()
    )
    nuevo_coste_principal = cantidad_principal * float(mat_nuevo["precio_unitario"])
    nuevo_coste_mat = coste_otros_mats + nuevo_coste_principal

    # Coste merma base (metodología CSV07: total_merma / incidencias)
    mermas_prod = mermas_raw[mermas_raw["id_producto"] == id_producto]
    n_incidencias = max(len(mermas_prod), 1)
    coste_merma_base = float(mermas_prod["coste_estimado_eur"].sum()) / n_incidencias

    coste_merma_nuevo = coste_merma_base * (1 + incremento_merma_pct / 100)

    coste_mo = float(base["coste_mo_unitario"])
    coste_nuevo_total = nuevo_coste_mat + coste_mo + coste_merma_nuevo
    precio_venta = float(base["precio_efectivo_medio"])

    margen_base_eur = float(base["margen_bruto_eur"])
    margen_nuevo_eur = precio_venta - coste_nuevo_total
    margen_base_pct = float(base["margen_pct"])
    margen_nuevo_pct = (margen_nuevo_eur / precio_venta * 100) if precio_venta > 0 else 0

    return {
        "id_producto": id_producto,
        "nombre_producto": str(base["nombre"]),
        "material_nuevo": str(mat_nuevo["nombre"]),
        "coste_base": float(base["coste_total_real"]),
        "coste_nuevo": coste_nuevo_total,
        "delta_coste": coste_nuevo_total - float(base["coste_total_real"]),
        "margen_base_eur": margen_base_eur,
        "margen_nuevo_eur": margen_nuevo_eur,
        "delta_margen_eur": margen_nuevo_eur - margen_base_eur,
        "margen_base_pct": margen_base_pct,
        "margen_nuevo_pct": margen_nuevo_pct,
        "delta_margen_pct": margen_nuevo_pct - margen_base_pct,
        "precio_venta": precio_venta,
    }


def simular_cambio_precio(id_producto: str, variacion_pvp_pct: float) -> dict:
    """
    Simula el impacto de cambiar el PVP de un producto en ±%.
    Devuelve nuevo margen unitario y proyección sobre ventas históricas.
    """
    costes = data.costes_reales()
    ventas_df = data.ventas()

    fila = costes[costes["id_producto"] == id_producto]
    if fila.empty:
        return {"error": f"Producto {id_producto} no encontrado"}
    fila = fila.iloc[0]

    precio_base = float(fila["precio_efectivo_medio"])
    precio_nuevo = precio_base * (1 + variacion_pvp_pct / 100)
    coste = float(fila["coste_total_real"])

    margen_base_eur = precio_base - coste
    margen_nuevo_eur = precio_nuevo - coste
    margen_base_pct = (margen_base_eur / precio_base * 100) if precio_base > 0 else 0
    margen_nuevo_pct = (margen_nuevo_eur / precio_nuevo * 100) if precio_nuevo > 0 else 0

    # Proyección sobre unidades históricas vendidas
    uds = int(ventas_df[ventas_df["id_producto"] == id_producto]["cantidad"].sum())
    margen_proyectado_base = margen_base_eur * uds
    margen_proyectado_nuevo = margen_nuevo_eur * uds
    delta_proyectado = margen_proyectado_nuevo - margen_proyectado_base

    return {
        "nombre": str(fila["nombre"]),
        "precio_base": precio_base,
        "precio_nuevo": precio_nuevo,
        "coste": coste,
        "margen_base_eur": margen_base_eur,
        "margen_nuevo_eur": margen_nuevo_eur,
        "margen_base_pct": margen_base_pct,
        "margen_nuevo_pct": margen_nuevo_pct,
        "unidades_historicas": uds,
        "margen_total_base": margen_proyectado_base,
        "margen_total_nuevo": margen_proyectado_nuevo,
        "delta_margen_total": delta_proyectado,
    }


def impacto_prediccion_en_top5(predicciones: dict) -> pd.DataFrame:
    """
    Aplica predicciones de precio futuro al coste de los 5 productos top
    y recalcula márgenes.
    predicciones: {id_material: precio_futuro}
    """
    costes = data.costes_reales()
    esc = data.escandallos()
    mats = data.materiales()
    ventas_df = data.ventas()

    # Top 5 por ingresos
    ingresos_prod = ventas_df.groupby("id_producto")["importe_total"].sum()
    top5 = ingresos_prod.nlargest(5).index.tolist()

    resultados = []
    for id_prod in top5:
        fila = costes[costes["id_producto"] == id_prod]
        if fila.empty:
            continue
        fila = fila.iloc[0]

        esc_p = esc[esc["id_producto"] == id_prod].merge(
            mats[["id_material", "precio_unitario"]], on="id_material", how="left"
        )
        esc_p["coste_linea"] = esc_p["cantidad"] * esc_p["precio_unitario"]

        # Aplicar predicciones
        coste_mat_nuevo = 0.0
        for _, row in esc_p.iterrows():
            precio_futuro = predicciones.get(row["id_material"], row["precio_unitario"])
            coste_mat_nuevo += row["cantidad"] * precio_futuro

        coste_nuevo = coste_mat_nuevo + float(fila["coste_mo_unitario"])
        precio = float(fila["precio_efectivo_medio"])
        margen_nuevo_pct = (precio - coste_nuevo) / precio * 100 if precio > 0 else 0

        resultados.append({
            "id_producto": id_prod,
            "nombre": fila["nombre"],
            "margen_actual_pct": float(fila["margen_pct"]),
            "margen_futuro_pct": margen_nuevo_pct,
            "delta_margen_pct": margen_nuevo_pct - float(fila["margen_pct"]),
        })

    return pd.DataFrame(resultados)


def tornado_sensibilidad(id_producto: str, rango_pct: float = 20.0) -> pd.DataFrame:
    """
    Análisis de sensibilidad: cuánto varía el margen si cada variable
    cambia ±rango_pct%. Útil para el gráfico tornado.
    """
    costes = data.costes_reales()
    fila = costes[costes["id_producto"] == id_producto]
    if fila.empty:
        return pd.DataFrame()
    fila = fila.iloc[0]

    precio = float(fila["precio_efectivo_medio"])
    coste_mat = float(fila["coste_material_unitario"])
    coste_mo = float(fila["coste_mo_unitario"])
    coste_total = float(fila["coste_total_real"])
    margen_base = precio - coste_total

    variables = {
        "Precio de venta": ("precio", precio),
        "Coste materiales": ("mat", coste_mat),
        "Coste mano de obra": ("mo", coste_mo),
    }

    rows = []
    for nombre_var, (tipo, valor_base) in variables.items():
        for signo, label in [(1, "up"), (-1, "down")]:
            delta_val = valor_base * rango_pct / 100 * signo
            if tipo == "precio":
                nuevo_precio = precio + delta_val
                nuevo_margen = nuevo_precio - coste_total
            elif tipo == "mat":
                nuevo_margen = precio - (coste_mat + delta_val) - coste_mo
            else:
                nuevo_margen = precio - coste_mat - (coste_mo + delta_val)

            rows.append({
                "variable": nombre_var,
                "escenario": f"{'+' if signo>0 else ''}{signo*rango_pct:.0f}%",
                "margen_eur": nuevo_margen,
                "delta_margen": nuevo_margen - margen_base,
            })

    return pd.DataFrame(rows)
