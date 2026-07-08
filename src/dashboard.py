# -*- coding: utf-8 -*-
"""Dashboard de Analítica de Facturas — streamlit run src/dashboard.py"""

import sqlite3, re
from pathlib import Path
from datetime import date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import ollama

# ── Página ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Analítica de Facturas",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

  /* Fondo general */
  .stApp { background: #0f1117; }

  /* Header degradado */
  .dash-header {
    background: linear-gradient(135deg, #1a1f35 0%, #0f1117 100%);
    border-bottom: 1px solid #2a2f4a;
    padding: 24px 32px 16px;
    margin: -1rem -1rem 2rem -1rem;
  }
  .dash-header h1 { font-size: 28px; font-weight: 700; color: #fff; margin: 0; }
  .dash-header p  { color: #6b7280; font-size: 14px; margin: 4px 0 0; }

  /* Tarjetas KPI */
  .kpi-card {
    background: linear-gradient(145deg, #1e2130, #161923);
    border: 1px solid #2a2f4a;
    border-radius: 16px;
    padding: 20px 24px;
    text-align: center;
    transition: transform .2s, box-shadow .2s;
  }
  .kpi-card:hover { transform: translateY(-3px); box-shadow: 0 8px 24px rgba(0,0,0,.4); }
  .kpi-value  { font-size: 28px; font-weight: 700; color: #fff; }
  .kpi-label  { font-size: 12px; color: #6b7280; text-transform: uppercase; letter-spacing: .8px; margin-top: 4px; }
  .kpi-delta  { font-size: 12px; margin-top: 6px; }

  /* Badge IA */
  .badge-ia {
    display: inline-block;
    background: linear-gradient(90deg, #7c3aed, #4f46e5);
    color: #fff; font-size: 11px; font-weight: 600;
    padding: 2px 10px; border-radius: 20px; margin-left: 8px;
    vertical-align: middle;
  }
  .badge-nlp { background: linear-gradient(90deg, #0891b2, #0e7490); }
  .badge-ml  { background: linear-gradient(90deg, #059669, #047857); }

  /* Pipeline steps */
  .pipeline {
    display: flex; align-items: center; gap: 0;
    background: #161923; border: 1px solid #2a2f4a;
    border-radius: 14px; padding: 16px 24px; overflow-x: auto;
  }
  .pipe-step {
    background: #1e2130; border: 1px solid #374151;
    border-radius: 10px; padding: 10px 16px; text-align: center;
    min-width: 110px; font-size: 12px; color: #e5e7eb;
  }
  .pipe-step .icon { font-size: 18px; }
  .pipe-step .name { font-weight: 600; margin: 4px 0 2px; }
  .pipe-step .sub  { color: #6b7280; font-size: 10px; }
  .pipe-active { border-color: #4f46e5 !important; background: #1e1b4b !important; }
  .pipe-arrow  { color: #374151; font-size: 18px; padding: 0 8px; }

  /* Section title */
  .sec-title {
    font-size: 15px; font-weight: 600; color: #e5e7eb;
    padding-bottom: 8px; border-bottom: 2px solid #2a2f4a;
    margin-bottom: 12px;
  }

  /* Tabla RFM */
  .rfm-tag {
    display:inline-block; padding:3px 10px; border-radius:20px;
    font-size:11px; font-weight:600;
  }
  .rfm-hv  { background:#1a3a2a; color:#34d399; }
  .rfm-loy { background:#1a2a3a; color:#60a5fa; }
  .rfm-risk{ background:#3a2a1a; color:#fb923c; }
  .rfm-new { background:#2a1a3a; color:#c084fc; }

  /* Análisis IA output */
  .ia-output {
    background: #161923; border: 1px solid #312e81;
    border-left: 4px solid #7c3aed;
    border-radius: 12px; padding: 20px 24px;
    color: #e5e7eb; line-height: 1.7; font-size: 14px;
  }
  .ia-output h3 { color: #a78bfa; margin-top: 16px; margin-bottom: 6px; }

  /* Streamlit overrides */
  [data-testid="stMetricValue"] { color: #fff !important; }
  div[data-testid="column"] { padding: 0 6px !important; }
  .stTabs [data-baseweb="tab"] { color: #9ca3af; }
  .stTabs [aria-selected="true"] { color: #a78bfa !important; }
  .stSidebar { background: #0d1117 !important; }
</style>
""", unsafe_allow_html=True)

# ── Datos ─────────────────────────────────────────────────────────
BD = Path("datos/facturas.db")

@st.cache_data(ttl=60)
def cargar_datos():
    if not BD.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(BD)
    df = pd.read_sql("SELECT * FROM facturas", conn)
    conn.close()
    df["fecha"]   = pd.to_datetime(df["fecha"], errors="coerce")
    df["mes"]     = df["fecha"].dt.to_period("M").astype(str)
    df["año"]     = df["fecha"].dt.year.astype("Int64")
    df["trimestre"] = df["fecha"].dt.to_period("Q").astype(str)
    if "cliente" not in df.columns:
        df["cliente"] = df["archivo"].str.extract(r"invoice_(.+)_\d+\.pdf")[0].fillna("Desconocido")
    return df

df_all = cargar_datos()

if df_all.empty:
    st.error("⚠️ Ejecuta primero el pipeline: `.\\pipeline.ps1`")
    st.stop()

# ── Sidebar ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 Analítica de Facturas")
    st.markdown(f"<small style='color:#6b7280'>Modelo IA: qwen2.5:7b local</small>", unsafe_allow_html=True)
    st.divider()

    st.markdown("### Filtros")
    cats  = sorted(df_all["categoria"].dropna().unique())
    s_cat = st.multiselect("Categoría", cats, default=cats, key="cat")

    años  = sorted(df_all["año"].dropna().unique())
    s_año = st.multiselect("Año", años, default=años, key="año")

    provs  = sorted(df_all["proveedor"].dropna().unique())
    s_prov = st.multiselect("Proveedor", provs, default=provs, key="prov")

    st.divider()
    st.caption(f"📄 {len(df_all):,} facturas en base de datos")
    if BD.exists():
        st.caption(f"💾 {BD.stat().st_size/1024:.0f} KB")

# Filtrar
df = df_all.copy()
if s_cat:  df = df[df["categoria"].isin(s_cat)]
if s_año:  df = df[df["año"].isin(s_año)]
if s_prov: df = df[df["proveedor"].isin(s_prov)]

# ── Colores ───────────────────────────────────────────────────────
PALETA   = px.colors.qualitative.Vivid
BG_PLOT  = "rgba(0,0,0,0)"
FONT_CLR = "#e5e7eb"
GRID_CLR = "#1e2130"

def estilo_base(fig, h=350):
    fig.update_layout(
        height=h, plot_bgcolor=BG_PLOT, paper_bgcolor=BG_PLOT,
        font=dict(color=FONT_CLR, size=12),
        margin=dict(l=8, r=8, t=30, b=8),
        xaxis=dict(gridcolor=GRID_CLR, zeroline=False),
        yaxis=dict(gridcolor=GRID_CLR, zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)", font_size=11),
    )
    return fig

# ── Header ────────────────────────────────────────────────────────
st.markdown(f"""
<div class="dash-header">
  <h1>📊 Analítica de Facturas
    <span class="badge-ia">🤖 IA Local</span>
  </h1>
  <p>Pipeline ETL completo · {len(df):,} facturas filtradas de {len(df_all):,} totales · Datos actualizados al {date.today().strftime("%d/%m/%Y")}</p>
</div>
""", unsafe_allow_html=True)

# ── Pipeline ETL ──────────────────────────────────────────────────
st.markdown('<p class="sec-title">🔄 Pipeline ETL Completo</p>', unsafe_allow_html=True)
st.markdown(f"""
<div class="pipeline">
  <div class="pipe-step">
    <div class="icon">📄</div>
    <div class="name">PDFs</div>
    <div class="sub">{len(df_all):,} facturas</div>
  </div>
  <div class="pipe-arrow">→</div>
  <div class="pipe-step pipe-active">
    <div class="icon">🔍</div>
    <div class="name">pdfplumber</div>
    <div class="sub">extrae texto</div>
  </div>
  <div class="pipe-arrow">→</div>
  <div class="pipe-step pipe-active">
    <div class="icon">🤖</div>
    <div class="name">LLM Local</div>
    <div class="sub">qwen2.5:7b</div>
  </div>
  <div class="pipe-arrow">→</div>
  <div class="pipe-step pipe-active">
    <div class="icon">✅</div>
    <div class="name">JSON 8 campos</div>
    <div class="sub">validado</div>
  </div>
  <div class="pipe-arrow">→</div>
  <div class="pipe-step">
    <div class="icon">📊</div>
    <div class="name">RFM</div>
    <div class="sub">segmentación</div>
  </div>
  <div class="pipe-arrow">→</div>
  <div class="pipe-step">
    <div class="icon">🗄️</div>
    <div class="name">SQLite</div>
    <div class="sub">almacenamiento</div>
  </div>
</div>
""", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# ── KPIs ──────────────────────────────────────────────────────────
total_val  = df["valor"].sum()
total_imp  = df["impuestos"].sum()
n_facts    = len(df)
promedio   = df["valor"].mean() if n_facts else 0
n_clientes = df["cliente"].nunique() if "cliente" in df.columns else 0

k1, k2, k3, k4, k5 = st.columns(5)
def kpi(col, icon, label, value):
    col.markdown(f"""
    <div class="kpi-card">
      <div style="font-size:26px">{icon}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-label">{label}</div>
    </div>""", unsafe_allow_html=True)

kpi(k1, "💰", "Total Gastos",    f"${total_val:,.0f}")
kpi(k2, "🧾", "Total Impuestos", f"${total_imp:,.0f}")
kpi(k3, "📄", "Facturas",        f"{n_facts:,}")
kpi(k4, "👥", "Clientes",        f"{n_clientes:,}")
kpi(k5, "📈", "Gasto Promedio",  f"${promedio:,.0f}")

st.markdown("<br>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📊  Resumen General",
    "📈  Tendencias",
    "👥  Clientes RFM",
    "🤖  Análisis IA",
])

# ════════════════════════════════════════════════════════════════
# TAB 1 — RESUMEN
# ════════════════════════════════════════════════════════════════
with tab1:
    c1, c2 = st.columns([3, 2])

    with c1:
        st.markdown('<p class="sec-title">💼 Gastos por Proveedor (Top 15)</p>', unsafe_allow_html=True)
        top = (df.groupby("proveedor")["valor"].sum()
                 .nlargest(15).reset_index().sort_values("valor"))
        fig = px.bar(top, x="valor", y="proveedor", orientation="h",
                     color="valor", color_continuous_scale="Blues",
                     text=top["valor"].map(lambda x: f"${x:,.0f}"),
                     labels={"valor":"Total ($)","proveedor":""})
        fig.update_traces(textposition="outside", textfont_size=10)
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(estilo_base(fig, 400), use_container_width=True)

    with c2:
        st.markdown('<p class="sec-title">🏷️ Distribución por Categoría</p>', unsafe_allow_html=True)
        cat = df.groupby("categoria")["valor"].sum().reset_index()
        fig = px.pie(cat, values="valor", names="categoria",
                     color_discrete_sequence=PALETA, hole=0.5)
        fig.update_traces(textposition="outside", textinfo="percent+label",
                          pull=[0.03]*len(cat))
        fig.update_layout(height=400, plot_bgcolor=BG_PLOT, paper_bgcolor=BG_PLOT,
                          font=dict(color=FONT_CLR), showlegend=False,
                          margin=dict(l=0,r=0,t=30,b=0))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c3, c4 = st.columns(2)

    with c3:
        st.markdown('<p class="sec-title">🔀 Gasto por Categoría y Proveedor</p>', unsafe_allow_html=True)
        cp = df.groupby(["categoria","proveedor"])["valor"].sum().reset_index()
        fig = px.bar(cp, x="categoria", y="valor", color="proveedor",
                     barmode="stack",
                     color_discrete_sequence=PALETA,
                     labels={"valor":"Total ($)","categoria":"","proveedor":"Proveedor"})
        fig.update_layout(legend=dict(orientation="h", y=1.1), xaxis_tickangle=-20)
        st.plotly_chart(estilo_base(fig, 300), use_container_width=True)

    with c4:
        st.markdown('<p class="sec-title">📦 Dispersión de Montos por Categoría</p>', unsafe_allow_html=True)
        dfv = df[df["valor"] > 0]
        fig = px.box(dfv, x="categoria", y="valor", color="categoria",
                     color_discrete_sequence=PALETA,
                     labels={"categoria":"","valor":"Monto ($)"})
        fig.update_traces(boxmean=True)
        fig.update_layout(showlegend=False, xaxis_tickangle=-20)
        st.plotly_chart(estilo_base(fig, 300), use_container_width=True)

# ════════════════════════════════════════════════════════════════
# TAB 2 — TENDENCIAS
# ════════════════════════════════════════════════════════════════
with tab2:
    df_t = df.dropna(subset=["fecha"])

    if df_t.empty:
        st.info("No hay datos de fechas disponibles aún.")
    else:
        st.markdown('<p class="sec-title">📅 Evolución Mensual de Gastos</p>', unsafe_allow_html=True)
        serie = df_t.groupby("mes")["valor"].sum().reset_index().sort_values("mes")
        fig = px.area(serie, x="mes", y="valor",
                      color_discrete_sequence=["#7c3aed"],
                      labels={"mes":"Mes","valor":"Total ($)"})
        fig.update_traces(fill="tozeroy", fillcolor="rgba(124,58,237,0.15)", line_width=2)
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(estilo_base(fig, 280), use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<p class="sec-title">📆 Gasto por Trimestre</p>', unsafe_allow_html=True)
            tri = df_t.groupby("trimestre")["valor"].sum().reset_index().sort_values("trimestre")
            fig = px.bar(tri, x="trimestre", y="valor",
                         color="valor", color_continuous_scale="Purples",
                         labels={"trimestre":"Trimestre","valor":"Total ($)"})
            fig.update_coloraxes(showscale=False)
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(estilo_base(fig, 300), use_container_width=True)

        with c2:
            st.markdown('<p class="sec-title">🗓️ Gasto por Año</p>', unsafe_allow_html=True)
            anual = df_t.groupby("año")["valor"].sum().reset_index()
            fig = px.bar(anual, x="año", y="valor",
                         color="valor", color_continuous_scale="Teal",
                         text=anual["valor"].map(lambda x: f"${x:,.0f}"),
                         labels={"año":"Año","valor":"Total ($)"})
            fig.update_traces(textposition="outside", textfont_size=11)
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(estilo_base(fig, 300), use_container_width=True)

        st.markdown('<p class="sec-title">🔥 Mapa de Calor: Gasto Mensual por Categoría</p>', unsafe_allow_html=True)
        heat = df_t.groupby(["mes","categoria"])["valor"].sum().reset_index()
        heat_piv = heat.pivot(index="categoria", columns="mes", values="valor").fillna(0)
        fig = px.imshow(heat_piv, color_continuous_scale="Blues", aspect="auto",
                        labels=dict(x="Mes", y="Categoría", color="Total ($)"))
        fig.update_layout(height=260, plot_bgcolor=BG_PLOT, paper_bgcolor=BG_PLOT,
                          font=dict(color=FONT_CLR), margin=dict(l=0,r=0,t=20,b=0),
                          xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

# ════════════════════════════════════════════════════════════════
# TAB 3 — CLIENTES RFM
# ════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("""
    <p class="sec-title">
      👥 Segmentación RFM de Clientes
      <span class="badge-ml">ML</span>
    </p>
    <p style="color:#6b7280;font-size:13px;margin-bottom:16px">
      Clasifica cada cliente en un segmento según 3 métricas de comportamiento:
      <b>Recency</b> (hace cuánto compró) · <b>Frequency</b> (cuántas veces) · <b>Monetary</b> (cuánto gastó)
    </p>
    """, unsafe_allow_html=True)

    df_rfm_base = df.dropna(subset=["fecha","cliente"]) if "cliente" in df.columns else pd.DataFrame()

    if df_rfm_base.empty or df_rfm_base["cliente"].nunique() < 2:
        st.info("Se necesitan más datos para el análisis RFM. Ejecuta el pipeline completo.")
    else:
        hoy = df_rfm_base["fecha"].max()
        rfm = (df_rfm_base.groupby("cliente")
               .agg(
                   recency   =("fecha",  lambda x: (hoy - x.max()).days),
                   frequency =("archivo","count"),
                   monetary  =("valor",  "sum"),
               )
               .reset_index())

        # Puntaje 1-4 por ranking (funciona con cualquier cantidad de registros)
        def score_rank(serie, ascendente=True):
            ranked = serie.rank(method="first", ascending=ascendente)
            n = len(serie)
            return (((ranked - 1) / n) * 3.99).astype(int) + 1

        rfm["r_score"] = score_rank(rfm["recency"],   ascendente=False)  # menos días = mejor
        rfm["f_score"] = score_rank(rfm["frequency"], ascendente=True)
        rfm["m_score"] = score_rank(rfm["monetary"],  ascendente=True)
        rfm["rfm_total"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

        def segmentar(row):
            t = row["rfm_total"]
            if t >= 10:               return "⭐ High Value"
            elif t >= 7:              return "💙 Leal"
            elif row["r_score"] <= 2: return "⚠️ En Riesgo"
            else:                     return "🆕 Nuevo"

        rfm["segmento"] = rfm.apply(segmentar, axis=1)

        # KPIs RFM
        segs = rfm["segmento"].value_counts()
        r1,r2,r3,r4 = st.columns(4)
        kpi(r1,"⭐","High Value",  segs.get("⭐ High Value", 0))
        kpi(r2,"💙","Leales",      segs.get("💙 Leal", 0))
        kpi(r3,"⚠️","En Riesgo",   segs.get("⚠️ En Riesgo", 0))
        kpi(r4,"🆕","Nuevos",      segs.get("🆕 Nuevo", 0))

        st.markdown("<br>", unsafe_allow_html=True)
        cr1, cr2 = st.columns([2,1])

        with cr1:
            st.markdown('<p class="sec-title">Frecuencia vs Gasto Total (tamaño = recencia)</p>', unsafe_allow_html=True)
            fig = px.scatter(rfm, x="frequency", y="monetary",
                             size="r_score", color="segmento",
                             hover_name="cliente",
                             color_discrete_sequence=["#f59e0b","#3b82f6","#ef4444","#a78bfa"],
                             labels={"frequency":"N° Compras","monetary":"Gasto Total ($)","segmento":"Segmento"})
            st.plotly_chart(estilo_base(fig, 360), use_container_width=True)

        with cr2:
            st.markdown('<p class="sec-title">Distribución de Segmentos</p>', unsafe_allow_html=True)
            fig = px.pie(rfm, names="segmento",
                         color_discrete_sequence=["#f59e0b","#3b82f6","#ef4444","#a78bfa"],
                         hole=0.5)
            fig.update_traces(textposition="outside", textinfo="percent+label")
            fig.update_layout(height=360, plot_bgcolor=BG_PLOT, paper_bgcolor=BG_PLOT,
                               font=dict(color=FONT_CLR), showlegend=False,
                               margin=dict(l=0,r=0,t=10,b=0))
            st.plotly_chart(fig, use_container_width=True)

        st.markdown('<p class="sec-title">📋 Detalle de Clientes por Segmento</p>', unsafe_allow_html=True)
        rfm_show = rfm.sort_values("rfm_total", ascending=False)[
            ["cliente","segmento","frequency","monetary","recency","rfm_total"]
        ].rename(columns={
            "cliente":"Cliente","segmento":"Segmento",
            "frequency":"N° Facturas","monetary":"Total Gastado ($)",
            "recency":"Días desde última compra","rfm_total":"Score RFM"
        })
        rfm_show["Total Gastado ($)"] = rfm_show["Total Gastado ($)"].map(lambda x: f"${x:,.2f}")
        st.dataframe(rfm_show, use_container_width=True, height=350)

# ════════════════════════════════════════════════════════════════
# TAB 4 — ANÁLISIS IA
# ════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("""
    <p class="sec-title">
      🤖 Análisis Ejecutivo generado por IA
      <span class="badge-ia">qwen2.5:7b</span>
    </p>
    <p style="color:#6b7280;font-size:13px">
      El modelo LLM analiza los datos de tus facturas y genera un informe ejecutivo completo
      con hallazgos, alertas y recomendaciones de ahorro.
    </p>
    """, unsafe_allow_html=True)

    # Resumen de datos para enviar al LLM
    def construir_contexto(df):
        total      = df["valor"].sum()
        n          = len(df)
        prov_top   = df.groupby("proveedor")["valor"].sum().nlargest(5)
        cat_top    = df.groupby("categoria")["valor"].sum().nlargest(5)
        df_t       = df.dropna(subset=["fecha"])
        rango      = (f"{df_t['fecha'].min().strftime('%Y-%m-%d')} a {df_t['fecha'].max().strftime('%Y-%m-%d')}"
                      if not df_t.empty else "sin fechas")

        ctx = f"""DATOS DEL SISTEMA DE FACTURAS:
- Total de facturas analizadas: {n}
- Gasto total: ${total:,.2f} USD
- Periodo: {rango}
- Gasto promedio por factura: ${df['valor'].mean():,.2f}
- Factura de mayor valor: ${df['valor'].max():,.2f}

TOP 5 PROVEEDORES POR GASTO:
{prov_top.to_string()}

GASTO POR CATEGORÍA:
{cat_top.to_string()}

IMPUESTOS TOTALES: ${df['impuestos'].sum():,.2f}
"""
        if "cliente" in df.columns:
            ctx += f"\nNÚMERO DE CLIENTES ÚNICOS: {df['cliente'].nunique()}"
        return ctx

    col_btn, col_info = st.columns([1, 3])
    with col_btn:
        generar = st.button("🔍 Generar Análisis con IA", type="primary", use_container_width=True)
    with col_info:
        st.markdown("<small style='color:#6b7280'>El análisis tarda ~20-30 segundos. Requiere que Ollama esté corriendo.</small>",
                    unsafe_allow_html=True)

    if generar:
        contexto = construir_contexto(df)

        prompt = f"""Eres un analista financiero experto. Con base en los siguientes datos reales de facturas de una empresa, genera un informe ejecutivo completo EN ESPAÑOL con estas secciones:

### 🏆 Principales Hallazgos
(3-4 puntos clave sobre el comportamiento del gasto)

### ⚠️ Alertas y Riesgos
(concentración de proveedores, gastos inusuales, etc.)

### 💡 Oportunidades de Ahorro
(recomendaciones concretas y accionables)

### 📅 Comportamiento Temporal
(patrones identificados en el tiempo)

### ✅ Recomendaciones Estratégicas
(3 acciones prioritarias para optimizar gastos)

Sé concreto, usa los números reales de los datos. No uses frases genéricas.

{contexto}"""

        with st.spinner("🤖 El modelo IA está analizando tus datos..."):
            try:
                resp = ollama.chat(
                    model="qwen2.5:7b",
                    messages=[{"role": "user", "content": prompt}],
                    options={"temperature": 0.3},
                )
                analisis = resp["message"]["content"]
                st.markdown(f'<div class="ia-output">{analisis.replace(chr(10), "<br>")}</div>',
                            unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Error al conectar con Ollama: {e}")
                st.info("Asegúrate de que Ollama esté corriendo en tu equipo.")
    else:
        # Mostrar contexto que se enviará
        with st.expander("👁️ Ver datos que se enviarán al modelo", expanded=False):
            st.code(construir_contexto(df), language="text")

        st.markdown("""
        <div style="background:#161923;border:1px solid #2a2f4a;border-radius:12px;padding:20px;margin-top:16px">
          <p style="color:#6b7280;font-size:13px;margin:0">
            📌 <b style="color:#a78bfa">¿Cómo funciona?</b><br><br>
            El botón envía un resumen estadístico de tus facturas al modelo <b>qwen2.5:7b</b> corriendo
            localmente en tu equipo (sin internet). El modelo genera un informe ejecutivo personalizado
            con hallazgos, alertas y recomendaciones basadas en tus datos reales.<br><br>
            🔒 <b style="color:#34d399">100% privado</b> — los datos nunca salen de tu computador.
          </p>
        </div>
        """, unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("""
<div style="text-align:center;color:#374151;font-size:12px;padding:16px;border-top:1px solid #1e2130">
  ⚡ Extracción LLM (~8-12s/factura en GPU) &nbsp;·&nbsp;
  🔒 100% local, sin API externa &nbsp;·&nbsp;
  🤖 Modelo: qwen2.5:7b via Ollama
</div>
""", unsafe_allow_html=True)
