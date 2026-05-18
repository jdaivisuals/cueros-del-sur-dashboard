# Dashboard IA — Cueros del Sur S.L.

Dos dashboards Streamlit sobre el análisis IA validado post-auditoría (v2).

---

## Ejecución local

```bash
cd dashboard
source venv/bin/activate        # en Windows: venv\Scripts\activate
python -m streamlit run Home.py
```

Abre el navegador en `http://localhost:8501`.

Si no tienes el entorno creado todavía:

```bash
cd dashboard
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m streamlit run Home.py
```

---

## Despliegue en Streamlit Cloud — paso a paso

> Esta guía asume que nunca has usado Git. Sigue los pasos en orden.

### Paso 1 — Instala Git (si no lo tienes)

Descarga Git desde [git-scm.com](https://git-scm.com/downloads) e instálalo con las opciones por defecto.

### Paso 2 — Crea una cuenta en GitHub

Ve a [github.com](https://github.com) y crea una cuenta gratuita si no tienes una.

### Paso 3 — Crea un repositorio en GitHub

1. Una vez dentro de GitHub, pulsa el botón verde **"New"** (o el símbolo **+** arriba a la derecha → "New repository")
2. Ponle un nombre, por ejemplo: `cueros-del-sur-dashboard`
3. Déjalo en **Public** (necesario para el plan gratuito de Streamlit Cloud)
4. **No** marques ninguna casilla de inicialización (README, .gitignore, etc.)
5. Pulsa **"Create repository"**
6. GitHub te mostrará una página con instrucciones — copia la URL que aparece, será algo como `https://github.com/TU_USUARIO/cueros-del-sur-dashboard.git`

### Paso 4 — Sube el proyecto desde tu ordenador

Abre una terminal, navega hasta la carpeta `dashboard/` y ejecuta estos comandos **uno a uno**:

```bash
cd "/home/javi/Descargas/Cueros del Sur SL/dashboard"

git init
git add .
git commit -m "Dashboard IA Cueros del Sur v2"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/cueros-del-sur-dashboard.git
git push -u origin main
```

> Sustituye la URL por la que copiaste en el paso 3.
> La primera vez te pedirá usuario y contraseña de GitHub (o un token de acceso personal).

### Paso 5 — Despliega en Streamlit Cloud

1. Ve a [share.streamlit.io](https://share.streamlit.io) e inicia sesión con tu cuenta de GitHub
2. Pulsa **"New app"**
3. Selecciona tu repositorio (`cueros-del-sur-dashboard`) y la rama `main`
4. En **"Main file path"** escribe exactamente: `Home.py`
5. Pulsa **"Deploy"**

Streamlit instalará las dependencias automáticamente y en 2-3 minutos tendrás tu app publicada con una URL del tipo `https://TU_USUARIO-cueros-del-sur-dashboard-home-XXXX.streamlit.app`.

### Paso 6 — Compartir la URL

Copia la URL que aparece en la barra del navegador y compártela directamente. Cualquier persona con el enlace puede acceder sin instalar nada.

---

## ⚠️ Aviso de seguridad — LEER ANTES DE USAR CON CLIENTES

**Esta aplicación está diseñada exclusivamente para DEMOSTRACIÓN con datos ficticios.**

| Situación | Recomendación |
|-----------|--------------|
| Demo formativa con datos inventados | ✅ Esta app es adecuada |
| Prueba con datos reales anonimizados | ⚠️ Usa un repo **privado** en GitHub |
| Uso operativo con datos reales de la empresa | ❌ No desplegar en Streamlit Community Cloud |

**Por qué no usar esta app con datos reales:**

- Streamlit Community Cloud es un servicio público. Aunque el acceso requiere URL, los datos no están cifrados ni protegidos por autenticación.
- La base de datos SQLite (`cueros_del_sur.db`) queda expuesta en el repositorio de GitHub si este es público.
- No cumple con los requisitos mínimos de seguridad para datos empresariales (GDPR, confidencialidad de clientes, márgenes, costes).

**Si necesitas desplegar con datos reales**, las alternativas son:

- Repositorio GitHub privado + Streamlit Cloud (oculta el código pero no los datos en memoria)
- Servidor privado propio (VPS, servidor interno) con Streamlit en modo privado
- Plataformas con autenticación integrada (Streamlit Cloud Teams, Azure, AWS)

---

## Estructura del proyecto

```
dashboard/
├── Home.py                    # Landing page
├── requirements.txt           # Dependencias Python
├── cueros_del_sur.db          # Base de datos SQLite (datos ficticios)
├── output/
│   └── v2/                    # CSVs validados post-auditoría
│       ├── 01_costes_reales.csv
│       ├── 02_eficiencia_operarios.csv
│       ├── 03_analisis_mermas.csv
│       ├── 04_prediccion_precios.csv
│       ├── 05_rentabilidad_cliente.csv
│       ├── 06_inventario_optimizado.csv
│       └── 07_simulacion_pieles.csv
├── pages/
│   ├── 1_📊_Operativo.py      # Dashboard operativo (6 tabs)
│   ├── 2_🎓_Formativo.py      # Dashboard formativo (scroll narrativo)
│   └── 99_🔧_Diagnóstico.py  # Verificación de integridad (oculto)
├── lib/
│   ├── data.py                # Acceso a BD y CSVs v2 (cacheado)
│   ├── kpis.py                # TODAS las fórmulas de KPI
│   ├── ml_models.py           # Modelos de predicción
│   ├── simulator.py           # Simuladores de escenarios
│   ├── alerts.py              # Motor de alertas
│   └── style.py               # Tema visual común
├── assets/
│   └── style.css
└── .streamlit/
    └── config.toml            # Tema marrón cuero
```

---

## Añadir nuevas métricas o KPIs

**Regla de oro: toda fórmula vive en `lib/kpis.py`. Las páginas solo presentan.**

### Ejemplo: añadir un KPI de "ticket medio por cliente"

1. **En `lib/kpis.py`:**
   ```python
   def ticket_medio_por_cliente() -> pd.DataFrame:
       df = data.ventas_con_coste()
       return (
           df.groupby(["id_cliente", "nombre_cliente"])
           .agg(ticket_medio=("importe_total", "mean"), n_ventas=("id_venta", "count"))
           .reset_index()
           .sort_values("ticket_medio", ascending=False)
       )
   ```

2. **En la página que lo necesite:**
   ```python
   from lib import kpis
   df_ticket = kpis.ticket_medio_por_cliente()
   st.dataframe(df_ticket)
   ```

---

## Decisiones de arquitectura

### Por qué `lib/` como capa única de lógica
Las páginas de Streamlit son difíciles de testear y tienden a acumular lógica.
Separar todo en `lib/` significa que dos dashboards distintos (Operativo y Formativo)
comparten exactamente la misma lógica de cálculo, sin riesgo de divergencia.

### Por qué CSVs v2 como fuente, no solo la BD
Los CSVs v2 son el resultado del análisis validado post-auditoría.
Recalcular todo desde la BD en cada sesión sería más lento y podría introducir
desviaciones si la metodología cambia. Los CSVs v2 son la "verdad congelada"
de los KPIs auditados. Para datos que cambian (ventas del mes actual), sí se
consulta la BD directamente.

### Por qué `@st.cache_data` en todas las cargas
La BD SQLite está en disco. Sin caché, cada interacción del usuario relanzaría
todas las queries. Con `ttl=3600`, los datos se recargan máximo una vez por hora.

---

## Datos fuente

| Archivo | Descripción |
|---------|-------------|
| `cueros_del_sur.db` | SQLite — 13 tablas, datos ficticios |
| `output/v2/01_costes_reales.csv` | Costes y márgenes por producto (corregidos) |
| `output/v2/02_eficiencia_operarios.csv` | Eficiencia y rechazo por operario |
| `output/v2/03_analisis_mermas.csv` | Costes de merma por producto |
| `output/v2/04_prediccion_precios.csv` | Predicciones ML + significación estadística |
| `output/v2/05_rentabilidad_cliente.csv` | Margen real por cliente (corregido) |
| `output/v2/06_inventario_optimizado.csv` | Estado inventario con alertas |
| `output/v2/07_simulacion_pieles.csv` | Escenarios sustitución de piel PRD001 |

Período analizado: Enero 2024 – Mayo 2026. Análisis validado post-auditoría independiente.

---

*Cueros del Sur S.L. · Análisis IA v2 · Mayo 2026 · DEMO — Datos ficticios*
