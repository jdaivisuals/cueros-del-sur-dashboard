"""Motor de recomendaciones accionables para el dashboard de producción.

Umbrales ajustables (ver sección al principio del módulo):
  UMBRAL_CARGA_OPERARIO_PCT  — % de output de sección que marca sobrecarga (por defecto: 30)
  UMBRAL_EFICIENCIA_SECCION  — eficiencia media de sección por debajo de la cual se recomienda
                               análisis de causa raíz (por defecto: 90 %)
  UMBRAL_EFICIENCIA_ALTA     — eficiencia individual por encima de la cual se genera
                               recomendación positiva (por defecto: 110 %)
  UMBRAL_DESVIO_TEMPORAL     — multiplicador σ para detectar mes atípico (por defecto: 2.0)
  UMBRAL_DESVIACION_STD_PCT  — % en que el tiempo real supera al estándar para flagear
                               un producto como subestimado (por defecto: 20 %)
  SALARIO_HORA_MEDIO         — coste laboral €/h para estimaciones de impacto (por defecto: 18)
  HORAS_POR_UNIDAD_EST       — horas por unidad terminada usadas cuando no hay datos reales
                               de horas por sección (por defecto: 2.5)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from lib import data, kpis, style
from lib.alerts import UMBRAL_RECHAZO_PCT, UMBRAL_EFICIENCIA_BAJA_PCT

# ── Umbrales ajustables ───────────────────────────────────────────────────────
UMBRAL_CARGA_OPERARIO_PCT: float = 30.0   # % unidades/sección → sobrecarga
UMBRAL_EFICIENCIA_SECCION: float = 90.0   # % eficiencia media → causa raíz
UMBRAL_EFICIENCIA_ALTA: float = 110.0     # % eficiencia → referencia positiva
UMBRAL_DESVIO_TEMPORAL: float = 2.0       # σ para detectar mes outlier
UMBRAL_DESVIACION_STD_PCT: float = 20.0   # % desvío real>estándar → revisar estándar
SALARIO_HORA_MEDIO: float = 18.0          # €/hora coste laboral medio
HORAS_POR_UNIDAD_EST: float = 2.5         # h/unidad estimadas cuando no hay dato real
# ─────────────────────────────────────────────────────────────────────────────

_PRIORIDAD = {"alta": 0, "media": 1, "baja": 2}


@dataclass
class Recomendacion:
    titulo: str
    diagnostico: str
    accion: str
    impacto: str
    severidad: str   # "alta" | "media" | "baja"
    tipo: str        # clave interna para filtrado futuro


def generar_recomendaciones(
    fecha_inicio: Optional[pd.Timestamp] = None,
    fecha_fin: Optional[pd.Timestamp] = None,
) -> list[Recomendacion]:
    """Devuelve lista priorizada de recomendaciones calculadas sobre los datos live.

    Cada regla es independiente: si falla (datos insuficientes, excepción) simplemente
    no aporta recomendaciones — la página nunca rompe por un caso edge.
    """
    df_ef = kpis.heatmap_operarios_secciones()
    df_rechazo = kpis.rechazo_por_seccion()

    reglas = [
        lambda: _regla_operario_sobrecargado(df_ef),
        lambda: _regla_seccion_ineficiente(df_ef, fecha_inicio, fecha_fin),
        lambda: _regla_rechazo_alto(df_rechazo),
        lambda: _regla_operario_excelente(df_ef),
        lambda: _regla_cuello_temporal(fecha_inicio, fecha_fin),
        lambda: _regla_estandar_subestimado(),
    ]

    recs: list[Recomendacion] = []
    for regla in reglas:
        try:
            recs.extend(regla())
        except Exception:
            pass

    recs.sort(key=lambda r: _PRIORIDAD.get(r.severidad, 3))
    return recs


# ── Regla 1 — Operario sobrecargado en su sección ────────────────────────────

def _regla_operario_sobrecargado(df_ef: pd.DataFrame) -> list[Recomendacion]:
    """Un operario concentra >UMBRAL_CARGA_OPERARIO_PCT % del output de su sección."""
    if df_ef.empty:
        return []

    df = df_ef.copy()
    df["operario"] = df["nombre"] + " " + df["apellidos"]

    totales = df.groupby("seccion")["unidades_ok"].sum().rename("total_seccion")
    df = df.merge(totales, on="seccion")
    df["pct_carga"] = df["unidades_ok"] / df["total_seccion"] * 100

    n_por_seccion = df.groupby("seccion")["id_operario"].count().rename("n_operarios")
    df = df.merge(n_por_seccion, on="seccion")

    flagged = df[
        (df["pct_carga"] > UMBRAL_CARGA_OPERARIO_PCT) &
        (df["n_operarios"] > 1)
    ]
    if flagged.empty:
        return []

    recs = []
    for _, row in flagged.iterrows():
        horas_mes_est = row["unidades_ok"] * HORAS_POR_UNIDAD_EST
        horas_liberadas = horas_mes_est * 0.15
        ahorro_riesgo = horas_liberadas * SALARIO_HORA_MEDIO

        recs.append(Recomendacion(
            titulo=f"Redistribuir carga de {row['operario']} en {row['seccion']}",
            diagnostico=(
                f"{row['operario']} produce el {row['pct_carga']:.1f}% de las unidades "
                f"de la sección {row['seccion']} ({int(row['unidades_ok'])} de "
                f"{int(row['total_seccion'])} uds.). Supera el umbral del "
                f"{UMBRAL_CARGA_OPERARIO_PCT:.0f}%."
            ),
            accion=(
                f"Reasignar al menos el 15% de las órdenes de {row['operario']} en "
                f"{row['seccion']} a otro operario de la misma sección. "
                f"Revisar el plan de asignación semanal."
            ),
            impacto=(
                f"≈{horas_liberadas:.0f} h/mes redistribuidas · "
                f"reducción de dependencia de persona clave"
            ),
            severidad="media",
            tipo="carga_operario",
        ))
    return recs


# ── Regla 2 — Sección con eficiencia sostenida <90 % ─────────────────────────

def _regla_seccion_ineficiente(
    df_ef: pd.DataFrame,
    fecha_inicio: Optional[pd.Timestamp],
    fecha_fin: Optional[pd.Timestamp],
) -> list[Recomendacion]:
    """Eficiencia media de sección < UMBRAL_EFICIENCIA_SECCION durante el período."""
    if df_ef.empty:
        return []

    dias_periodo: Optional[int] = None
    if fecha_inicio is not None and fecha_fin is not None:
        dias_periodo = (pd.Timestamp(fecha_fin) - pd.Timestamp(fecha_inicio)).days

    # Solo aplica si el período es suficientemente largo para hablar de patrón sostenido
    if dias_periodo is not None and dias_periodo < 30:
        return []

    seccion_stats = (
        df_ef.groupby("seccion")
        .agg(
            eficiencia_media=("eficiencia_pct", "mean"),
            unidades_ok=("unidades_ok", "sum"),
        )
        .reset_index()
    )
    flagged = seccion_stats[seccion_stats["eficiencia_media"] < UMBRAL_EFICIENCIA_SECCION]
    if flagged.empty:
        return []

    mejor_seccion = seccion_stats.loc[seccion_stats["eficiencia_media"].idxmax()]

    recs = []
    for _, row in flagged.iterrows():
        eff = row["eficiencia_media"]
        extra_pct = (100.0 / eff) - 1.0
        horas_base = row["unidades_ok"] * HORAS_POR_UNIDAD_EST
        horas_extra = horas_base * extra_pct
        coste_sobretiempo = horas_extra * SALARIO_HORA_MEDIO
        periodo_str = f"{dias_periodo} días" if dias_periodo else "período seleccionado"

        recs.append(Recomendacion(
            titulo=f"Análisis de causa raíz en sección {row['seccion']}",
            diagnostico=(
                f"La sección {row['seccion']} registra una eficiencia media del "
                f"{eff:.1f}% (umbral: {UMBRAL_EFICIENCIA_SECCION:.0f}%), "
                f"sostenida durante {periodo_str}."
            ),
            accion=(
                f"Auditar {row['seccion']}: asignación de tareas, estado de máquinas "
                f"y tiempos de preparación. Comparar el método operativo con "
                f"{mejor_seccion['seccion']} ({mejor_seccion['eficiencia_media']:.1f}% "
                f"de eficiencia, la mejor del período)."
            ),
            impacto=(
                f"≈{horas_extra:.0f} h de sobretiempo en el período · "
                f"coste estimado ≈{coste_sobretiempo:,.0f} €"
            ),
            severidad="alta",
            tipo="seccion_ineficiente",
        ))
    return recs


# ── Regla 3 — Sección con % rechazo > umbral ─────────────────────────────────

def _regla_rechazo_alto(df_rechazo: pd.DataFrame) -> list[Recomendacion]:
    """Tasa de rechazo de sección supera UMBRAL_RECHAZO_PCT."""
    if df_rechazo.empty:
        return []

    flagged = df_rechazo[df_rechazo["pct_rechazo"] > UMBRAL_RECHAZO_PCT]
    if flagged.empty:
        return []

    mejor = df_rechazo.loc[df_rechazo["pct_rechazo"].idxmin()]

    recs = []
    for _, row in flagged.iterrows():
        diferencia_pp = row["pct_rechazo"] - mejor["pct_rechazo"]
        uds_ok = row.get("unidades_ok", 0)
        uds_recuperables = uds_ok * (diferencia_pp / 100.0)

        recs.append(Recomendacion(
            titulo=f"Revisar calidad de proceso en {row['seccion']}",
            diagnostico=(
                f"{row['seccion']} tiene un rechazo del {row['pct_rechazo']:.1f}% "
                f"(umbral: {UMBRAL_RECHAZO_PCT:.1f}%). La sección de referencia "
                f"({mejor['seccion']}) logra {mejor['pct_rechazo']:.1f}%."
            ),
            accion=(
                f"Revisar proceso y maquinaria en {row['seccion']}. "
                f"Comparar el método operativo con {mejor['seccion']} "
                f"(menor rechazo del período) para identificar qué hace distinto."
            ),
            impacto=(
                f"Si {row['seccion']} igualase a {mejor['seccion']}: "
                f"≈{uds_recuperables:.0f} uds./período recuperadas · "
                f"reducción de {diferencia_pp:.1f} pp en rechazo"
            ),
            severidad="alta",
            tipo="rechazo_seccion",
        ))
    return recs


# ── Regla 4 — Operario con eficiencia >110 % (recomendación positiva) ─────────

def _regla_operario_excelente(df_ef: pd.DataFrame) -> list[Recomendacion]:
    """Operario sostenidamente por encima de UMBRAL_EFICIENCIA_ALTA: candidato a referencia."""
    if df_ef.empty:
        return []

    df = df_ef.copy()
    df["operario"] = df["nombre"] + " " + df["apellidos"]
    excelentes = df[df["eficiencia_pct"] > UMBRAL_EFICIENCIA_ALTA]
    if excelentes.empty:
        return []

    # Calcular cuántos operarios hay en cada sección para estimar impacto
    n_por_seccion = df.groupby("seccion")["id_operario"].count().rename("n_ops")
    excelentes = excelentes.merge(n_por_seccion, on="seccion")

    recs = []
    for _, row in excelentes.iterrows():
        exceso_pct = row["eficiencia_pct"] - 100.0
        mejora_seccion_est = exceso_pct * 0.05  # si el resto adopta el 5% de su método

        recs.append(Recomendacion(
            titulo=f"Aprovechar método de {row['operario']} como referencia",
            diagnostico=(
                f"{row['operario']} ({row['seccion']}) trabaja al "
                f"{row['eficiencia_pct']:.1f}% de eficiencia, "
                f"un {exceso_pct:.1f}% por encima del estándar. "
                f"Rechazo: {row['pct_rechazo']:.1f}%."
            ),
            accion=(
                f"Documentar el método de {row['operario']} en {row['seccion']} "
                f"y organizar una sesión de observación para el resto de operarios "
                f"de la misma sección."
            ),
            impacto=(
                f"Si el resto de la sección mejora un 5% adoptando su método: "
                f"+{mejora_seccion_est:.1f} pp de eficiencia en {row['seccion']} "
                f"sin coste adicional"
            ),
            severidad="baja",
            tipo="operario_excelente",
        ))
    return recs


# ── Regla 5 — Cuello de botella temporal (mes atípico) ────────────────────────

def _regla_cuello_temporal(
    fecha_inicio: Optional[pd.Timestamp],
    fecha_fin: Optional[pd.Timestamp],
) -> list[Recomendacion]:
    """Un mes concreto presenta rechazo >UMBRAL_DESVIO_TEMPORAL σ sobre la media del período."""
    df_rp = data.registros_produccion()
    if df_rp.empty:
        return []

    df_rp = df_rp.copy()
    df_rp["fecha"] = pd.to_datetime(df_rp["fecha"])

    if fecha_inicio is not None:
        df_rp = df_rp[df_rp["fecha"] >= pd.Timestamp(fecha_inicio)]
    if fecha_fin is not None:
        df_rp = df_rp[df_rp["fecha"] <= pd.Timestamp(fecha_fin)]

    if df_rp.empty:
        return []

    df_rp["mes"] = df_rp["fecha"].dt.to_period("M")
    df_rp["total_uds"] = df_rp["unidades_ok"] + df_rp["unidades_rechazo"]
    df_rp["pct_rec"] = (
        df_rp["unidades_rechazo"] / df_rp["total_uds"].replace(0, pd.NA) * 100
    )

    monthly = (
        df_rp.groupby("mes")
        .agg(pct_rechazo=("pct_rec", "mean"), unidades_ok=("unidades_ok", "sum"))
        .reset_index()
    )
    if len(monthly) < 3:
        return []

    media = monthly["pct_rechazo"].mean()
    sigma = monthly["pct_rechazo"].std()
    if sigma == 0 or pd.isna(sigma):
        return []

    outliers = monthly[monthly["pct_rechazo"] > media + UMBRAL_DESVIO_TEMPORAL * sigma]
    if outliers.empty:
        return []

    recs = []
    for _, row in outliers.iterrows():
        desv = (row["pct_rechazo"] - media) / sigma
        recs.append(Recomendacion(
            titulo=f"Revisar incidencia puntual de {row['mes']}",
            diagnostico=(
                f"En {row['mes']}, el rechazo fue del {row['pct_rechazo']:.1f}% "
                f"(media del período: {media:.1f}%, desviación: {desv:.1f}σ). "
                f"Patrón consistente con un evento puntual, no con una tendencia estructural."
            ),
            accion=(
                f"Investigar incidencias, cambios de material, ausencias o puestas en marcha "
                f"ocurridas en {row['mes']}. No tomar decisiones estructurales basadas "
                f"en este mes sin identificar antes la causa concreta."
            ),
            impacto=(
                f"Evitar correcciones de proceso innecesarias basadas en un dato atípico"
            ),
            severidad="media",
            tipo="cuello_temporal",
        ))
    return recs


# ── Regla 6 — Tiempo estándar subestimado en producto ─────────────────────────

def _regla_estandar_subestimado() -> list[Recomendacion]:
    """Producto con tiempo real > estándar en más de UMBRAL_DESVIACION_STD_PCT %."""
    try:
        from lib import ml_models
        df_ts = ml_models.tiempo_estandar_vs_real()
    except Exception:
        return []

    if df_ts is None or df_ts.empty:
        return []

    # desviacion_pct = (real - estandar) / estandar × 100
    # Positivo → real más lento que estándar → estándar subestima la realidad
    flagged = df_ts[df_ts["desviacion_pct"] > UMBRAL_DESVIACION_STD_PCT]
    if flagged.empty:
        return []

    recs = []
    for _, row in flagged.iterrows():
        tiempo_extra_por_unidad = row["tiempo_real_medio_horas"] - row["tiempo_estandar_horas"]
        coste_extra_por_unidad = tiempo_extra_por_unidad * SALARIO_HORA_MEDIO

        recs.append(Recomendacion(
            titulo=f"Actualizar tiempo estándar de «{row['nombre']}»",
            diagnostico=(
                f"El tiempo real de producción de «{row['nombre']}» supera el estándar "
                f"en un {row['desviacion_pct']:.1f}% "
                f"({row['tiempo_estandar_horas']:.2f} h estándar vs "
                f"{row['tiempo_real_medio_horas']:.2f} h real)."
            ),
            accion=(
                f"Recalibrar el tiempo estándar de «{row['nombre']}» con el valor "
                f"real observado ({row['tiempo_real_medio_horas']:.2f} h). "
                f"Esto corrige la planificación de órdenes futuras y el cálculo "
                f"de coste de mano de obra."
            ),
            impacto=(
                f"+{tiempo_extra_por_unidad:.2f} h/unidad no recogidas en planificación · "
                f"≈{coste_extra_por_unidad:.2f} €/unidad de MO sin imputar"
            ),
            severidad="media",
            tipo="estandar_subestimado",
        ))
    return recs
