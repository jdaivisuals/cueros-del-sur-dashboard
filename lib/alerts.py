"""Reglas de alertas — umbrales como constantes ajustables."""
import pandas as pd
from lib import data

# ── Umbrales configurables ────────────────────────────────────────────────────
UMBRAL_MARGEN_BAJO_PCT = 15.0        # % — margen por debajo de este valor → ALTA
UMBRAL_MARGEN_AMARILLO_PCT = 25.0    # % — warning antes del rojo
UMBRAL_EFICIENCIA_BAJA_PCT = 85.0   # % — operario por debajo → MEDIA
UMBRAL_RECHAZO_PCT = 5.0             # % — sección por encima → MEDIA
UMBRAL_SUBIDA_MATERIAL_PCT = 10.0   # % en 90 días → MEDIA
UMBRAL_COBERTURA_CRITICA_DIAS = 15.0 # días — inventario crítico → ALTA
UMBRAL_MESES_MARGEN_DECRECIENTE = 3  # meses consecutivos → ALTA

SEVERIDAD_ALTA = "ALTA"
SEVERIDAD_MEDIA = "MEDIA"
SEVERIDAD_BAJA = "BAJA"


def _alerta(id_alerta: str, severidad: str, titulo: str, descripcion: str,
            dato: str, accion: str, pagina: str = "") -> dict:
    return dict(
        id=id_alerta,
        severidad=severidad,
        titulo=titulo,
        descripcion=descripcion,
        dato=dato,
        accion=accion,
        pagina=pagina,
        revisada=False,
    )


def generar_alertas() -> list[dict]:
    alertas = []

    # ── 1. Stock por debajo de mínimo ─────────────────────────────────────────
    inv = data.inventario_optimizado()
    bajos = inv[inv["alerta"].str.contains("MINIMO", na=False)]
    for _, r in bajos.iterrows():
        cob = round(float(r["cobertura_dias"]), 1)
        alertas.append(_alerta(
            id_alerta=f"stock_{r['id_material']}",
            severidad=SEVERIDAD_ALTA,
            titulo=f"Stock crítico: {r['nombre']}",
            descripcion=f"{r['id_material']} — stock actual {r['stock_actual']} {r['unidad_medida']}, mínimo {r['stock_minimo']}",
            dato=f"Cobertura: {cob} días",
            accion="Lanzar pedido urgente al proveedor principal",
            pagina="Inventario",
        ))

    # ── 2. Producto con margen < umbral ───────────────────────────────────────
    costes = data.costes_reales()
    deficitarios = costes[costes["margen_pct"] < UMBRAL_MARGEN_BAJO_PCT]
    for _, r in deficitarios.iterrows():
        alertas.append(_alerta(
            id_alerta=f"margen_{r['id_producto']}",
            severidad=SEVERIDAD_ALTA,
            titulo=f"Margen insuficiente: {r['nombre']}",
            descripcion=f"Margen {r['margen_pct']:.1f}% (umbral: {UMBRAL_MARGEN_BAJO_PCT}%)",
            dato=f"Coste: {r['coste_total_real']:.2f}€ | Precio efectivo: {r['precio_efectivo_medio']:.2f}€",
            accion="Revisar escandallo, renegociar materiales o ajustar PVP",
            pagina="Costes y Márgenes",
        ))

    # ── 3. Operario con eficiencia < umbral ──────────────────────────────────
    ef = data.eficiencia_operarios()
    ef["eficiencia_pct"] = 100 + ef["desviacion_media_pct"]
    ineficientes = ef[ef["eficiencia_pct"] < UMBRAL_EFICIENCIA_BAJA_PCT]
    for _, r in ineficientes.iterrows():
        alertas.append(_alerta(
            id_alerta=f"eficiencia_{r['id_operario']}",
            severidad=SEVERIDAD_MEDIA,
            titulo=f"Baja eficiencia: {r['nombre']} {r['apellidos']}",
            descripcion=f"Eficiencia {r['eficiencia_pct']:.1f}% en sección {r['seccion']}",
            dato=f"% Rechazo: {r['pct_rechazo']:.1f}% | Unidades OK: {r['unidades_ok']}",
            accion="Revisar formación y asignación a sección",
            pagina="Producción",
        ))

    # ── 4. Sección con % rechazo > umbral ────────────────────────────────────
    ef_sec = ef.groupby("seccion").agg(pct_rechazo=("pct_rechazo", "mean")).reset_index()
    altas_rec = ef_sec[ef_sec["pct_rechazo"] > UMBRAL_RECHAZO_PCT]
    for _, r in altas_rec.iterrows():
        alertas.append(_alerta(
            id_alerta=f"rechazo_{r['seccion']}",
            severidad=SEVERIDAD_MEDIA,
            titulo=f"Alto rechazo en sección {r['seccion']}",
            descripcion=f"Tasa de rechazo media {r['pct_rechazo']:.1f}% (umbral: {UMBRAL_RECHAZO_PCT}%)",
            dato=f"Sección: {r['seccion']}",
            accion="Auditar proceso y equipamiento de la sección",
            pagina="Producción",
        ))

    # ── 5. Material con subida de precio > umbral en 90 días ──────────────────
    compras = data.compras()
    hoy = compras["fecha"].max()
    hace90 = hoy - pd.Timedelta(days=90)
    for mat_id in compras["id_material"].unique():
        df_m = compras[compras["id_material"] == mat_id].sort_values("fecha")
        reciente = df_m[df_m["fecha"] >= hace90]
        antiguo = df_m[df_m["fecha"] < hace90]
        if reciente.empty or antiguo.empty:
            continue
        p_rec = reciente["precio_unitario_real"].mean()
        p_ant = antiguo["precio_unitario_real"].mean()
        if p_ant > 0:
            subida = (p_rec - p_ant) / p_ant * 100
            if subida > UMBRAL_SUBIDA_MATERIAL_PCT:
                nombre_mat = data.materiales()
                nombre_mat = nombre_mat[nombre_mat["id_material"] == mat_id]["nombre"].values
                nombre_str = nombre_mat[0] if len(nombre_mat) > 0 else mat_id
                alertas.append(_alerta(
                    id_alerta=f"precio_{mat_id}",
                    severidad=SEVERIDAD_MEDIA,
                    titulo=f"Subida de precio: {nombre_str}",
                    descripcion=f"Precio subió {subida:.1f}% en los últimos 90 días",
                    dato=f"Precio anterior: {p_ant:.2f}€ → Precio actual: {p_rec:.2f}€",
                    accion="Considerar compra anticipada o buscar proveedor alternativo",
                    pagina="Predicción de Precios",
                ))

    # ── 6. Cliente top con margen decreciente 3 meses ────────────────────────
    vc = data.ventas_con_coste()
    cl_rentabilidad = data.rentabilidad_clientes()
    top_clientes = cl_rentabilidad.sort_values("ingresos_totales", ascending=False).head(5)["id_cliente"].tolist()

    for cli_id in top_clientes:
        df_cli = vc[vc["id_cliente"] == cli_id].copy()
        monthly = df_cli.groupby("mes")["margen_linea"].sum().reset_index()
        monthly = monthly.sort_values("mes").tail(UMBRAL_MESES_MARGEN_DECRECIENTE + 1)
        if len(monthly) >= UMBRAL_MESES_MARGEN_DECRECIENTE:
            deltas = monthly["margen_linea"].diff().dropna()
            if (deltas < 0).all():
                nombre_cli = data.clientes()
                nombre_cli = nombre_cli[nombre_cli["id_cliente"] == cli_id]["nombre"].values
                nombre_str = nombre_cli[0] if len(nombre_cli) > 0 else cli_id
                alertas.append(_alerta(
                    id_alerta=f"cliente_{cli_id}",
                    severidad=SEVERIDAD_ALTA,
                    titulo=f"Margen decreciente: {nombre_str}",
                    descripcion=f"Margen ha bajado {UMBRAL_MESES_MARGEN_DECRECIENTE} meses consecutivos",
                    dato=f"Tendencia últimos meses: {', '.join([f'{v:.0f}€' for v in monthly['margen_linea'].values])}",
                    accion="Revisar mix de productos y condiciones comerciales",
                    pagina="Rentabilidad Cliente",
                ))

    # ── 7. Cobertura < 15 días para materiales críticos ──────────────────────
    inv_crit = inv[
        (inv["cobertura_dias"] < UMBRAL_COBERTURA_CRITICA_DIAS) &
        (~inv["alerta"].str.contains("MINIMO", na=False))
    ]
    for _, r in inv_crit.iterrows():
        alertas.append(_alerta(
            id_alerta=f"cobertura_{r['id_material']}",
            severidad=SEVERIDAD_ALTA,
            titulo=f"Cobertura crítica: {r['nombre']}",
            descripcion=f"Solo {r['cobertura_dias']:.1f} días de cobertura (umbral: {UMBRAL_COBERTURA_CRITICA_DIAS} días)",
            dato=f"Stock: {r['stock_actual']} {r['unidad_medida']} | Consumo diario: {r['consumo_diario']:.1f}",
            accion="Planificar pedido urgente",
            pagina="Inventario",
        ))

    return alertas


def contar_alertas_por_severidad(alertas: list[dict]) -> dict:
    return {
        SEVERIDAD_ALTA: sum(1 for a in alertas if a["severidad"] == SEVERIDAD_ALTA),
        SEVERIDAD_MEDIA: sum(1 for a in alertas if a["severidad"] == SEVERIDAD_MEDIA),
        SEVERIDAD_BAJA: sum(1 for a in alertas if a["severidad"] == SEVERIDAD_BAJA),
    }
