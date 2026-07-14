"""
Análisis de Comentarios de Egresados
Dashboard interactivo con limpieza, clasificación y análisis de sentimiento
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
import os
import json
import time
import re
import unicodedata

from analyzer import CommentAnalyzer

# ─────────────────────────────────────────
#  CONFIG DE PÁGINA
# ─────────────────────────────────────────
st.set_page_config(
    page_title="Análisis de Egresados",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
#  CSS PERSONALIZADO
# ─────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .stApp {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
        min-height: 100vh;
    }

    [data-testid="stSidebar"] {
        background: rgba(255,255,255,0.05);
        backdrop-filter: blur(20px);
        border-right: 1px solid rgba(255,255,255,0.1);
    }

    [data-testid="metric-container"] {
        background: rgba(255,255,255,0.07);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 16px;
        padding: 20px;
        backdrop-filter: blur(10px);
        transition: transform 0.2s ease;
    }
    [data-testid="metric-container"]:hover { transform: translateY(-2px); }

    h1, h2, h3 { color: #ffffff !important; }

    .hero-header {
        background: linear-gradient(135deg, rgba(102,126,234,0.3), rgba(118,75,162,0.3));
        border: 1px solid rgba(255,255,255,0.15);
        border-radius: 24px;
        padding: 40px;
        margin-bottom: 32px;
        text-align: center;
        backdrop-filter: blur(20px);
    }
    .hero-header h1 {
        font-size: 2.8rem;
        font-weight: 800;
        background: linear-gradient(135deg, #a78bfa, #60a5fa, #34d399);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .hero-header p {
        color: rgba(255,255,255,0.65);
        font-size: 1.1rem;
        margin-top: 8px;
    }

    .stButton > button {
        background: linear-gradient(135deg, #667eea, #764ba2) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 14px 32px !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 20px rgba(102,126,234,0.4) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 30px rgba(102,126,234,0.6) !important;
    }

    .stProgress > div > div {
        background: linear-gradient(135deg, #667eea, #764ba2) !important;
    }

    .status-box {
        background: rgba(52, 211, 153, 0.1);
        border: 1px solid rgba(52, 211, 153, 0.3);
        border-radius: 12px;
        padding: 16px 20px;
        margin: 12px 0;
        color: #34d399;
        font-weight: 500;
    }

    .rank-card-best {
        background: linear-gradient(135deg, rgba(52,211,153,0.15), rgba(16,185,129,0.08));
        border: 1px solid rgba(52,211,153,0.35);
        border-radius: 14px;
        padding: 16px 20px;
        text-align: center;
    }
    .rank-card-worst {
        background: linear-gradient(135deg, rgba(248,113,113,0.15), rgba(220,38,38,0.08));
        border: 1px solid rgba(248,113,113,0.35);
        border-radius: 14px;
        padding: 16px 20px;
        text-align: center;
    }
    .rank-label {
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 6px;
    }
    .rank-topic { font-size: 1.05rem; font-weight: 700; margin: 4px 0; }
    .rank-score { font-size: 0.9rem; opacity: 0.8; }

    hr { border-color: rgba(255,255,255,0.1) !important; }
    p, li, label { color: rgba(255,255,255,0.85) !important; }
    .stInfo { background: rgba(96,165,250,0.1) !important; border-left: 3px solid #60a5fa !important; }
    .stSuccess { background: rgba(52,211,153,0.1) !important; border-left: 3px solid #34d399 !important; }
    .footer {
        text-align: center;
        color: rgba(255,255,255,0.3);
        font-size: 0.8rem;
        margin-top: 40px;
        padding-top: 20px;
        border-top: 1px solid rgba(255,255,255,0.08);
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────
CACHE_FILE = "resultados_cache.json"

def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def save_cache(data: list):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)

def df_to_excel(df: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Resultados")
        # temas puede ser lista o string con " | " — manejar ambos casos
        temas_col_name = "temas" if "temas" in df.columns else next(
            (c for c in df.columns if "tema" in c.lower()), None
        )
        if temas_col_name:
            temas_series = df[temas_col_name].apply(
                lambda x: x.split(" | ") if isinstance(x, str) else (x if isinstance(x, list) else [])
            )
            tema_counts = temas_series.explode().value_counts().reset_index()
            tema_counts.columns = ["Tema", "Cantidad"]
            tema_counts.to_excel(writer, index=False, sheet_name="Temas")
        if "sentimiento" in df.columns:
            sent_counts = df["sentimiento"].value_counts().reset_index()
            sent_counts.columns = ["Sentimiento", "Cantidad"]
            sent_counts.to_excel(writer, index=False, sheet_name="Sentimientos")
    return output.getvalue()

def merge_layout(**overrides):
    """Merge base Plotly dark layout with per-chart overrides (deep-merges dicts)."""
    base = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white", family="Inter"),
        margin=dict(l=20, r=20, t=55, b=20),
        legend=dict(
            bgcolor="rgba(255,255,255,0.07)",
            bordercolor="rgba(255,255,255,0.2)",
            borderwidth=1,
            font=dict(color="white"),
        ),
        xaxis=dict(gridcolor="rgba(255,255,255,0.07)", zerolinecolor="rgba(255,255,255,0.12)", color="white"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.07)", zerolinecolor="rgba(255,255,255,0.12)", color="white"),
        coloraxis=dict(
            colorbar=dict(
                tickfont=dict(color="white"),
                title=dict(font=dict(color="white")),
                outlinecolor="rgba(255,255,255,0.2)",
                outlinewidth=1,
            )
        ),
    )
    for k, v in overrides.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            base[k] = {**base[k], **v}
        else:
            base[k] = v
    return base

SENTIMENT_COLORS = {"Positivo": "#34d399", "Neutral": "#fbbf24", "Negativo": "#f87171"}

# ─────────────────────────────────────────
#  CARGA DE DATOS (antes del sidebar para saber años disponibles)
# ─────────────────────────────────────────
DEFAULT_FILE = "COMENTARIOS_EGRESADOS.xlsx"

@st.cache_data(show_spinner=False)
def load_excel(path_or_bytes, source="path"):
    if source == "path":
        return pd.read_excel(path_or_bytes, engine="openpyxl")
    return pd.read_excel(BytesIO(path_or_bytes), engine="openpyxl")

# ─────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎓 Configuración")
    st.markdown("---")

    uploaded_file = st.file_uploader(
        "📂 Cargar archivo Excel",
        type=["xlsx", "xls"],
        help="Sube un archivo con columna COMENTARIO",
    )
    st.markdown("---")
    st.markdown("### ⚙️ Opciones de procesamiento")

    min_words = st.slider("Mínimo de palabras por comentario", 1, 10, 3,
                          help="Comentarios con menos palabras se filtran")
    use_cache = st.checkbox("♻️ Usar resultados guardados (si existen)", value=True)

    st.markdown("---")
    st.markdown("### 🔎 Filtros de visualización")
    max_topics_bar = st.slider("Máx. temas en gráfica de barras", 5, 20, 12)

    # Placeholder para el filtro de años y nuevas columnas (se rellena después de cargar datos)
    year_filter_placeholder = st.empty()
    facultad_filter_placeholder = st.empty()
    escuela_filter_placeholder = st.empty()

    st.markdown("---")
    st.markdown(
        "<div style='color:rgba(255,255,255,0.4);font-size:0.75rem;'>v1.1 · Análisis NLP Local · 2026</div>",
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────
#  CARGA EFECTIVA
# ─────────────────────────────────────────
if uploaded_file:
    raw_df = load_excel(uploaded_file.read(), source="bytes")
    st.sidebar.success(f"✅ Archivo cargado: {uploaded_file.name}")
elif os.path.exists(DEFAULT_FILE):
    raw_df = load_excel(DEFAULT_FILE, source="path")
    st.sidebar.info(f"📄 Usando archivo local: {DEFAULT_FILE}")
else:
    st.warning("⚠️ No se encontró COMENTARIOS_EGRESADOS.xlsx. Sube un archivo desde el sidebar.")
    st.stop()

# Detectar columnas clave
comment_col = next(
    (c for c in raw_df.columns if any(k in c.lower() for k in ["comentario", "comment", "observ"])),
    raw_df.columns[-1],
)
date_col = next(
    (c for c in raw_df.columns if any(k in c.lower() for k in ["fecha", "date"])),
    None,
)

# Años y otras columnas disponibles para el filtro
available_years = []
if date_col:
    try:
        available_years = sorted(
            pd.to_datetime(raw_df[date_col], errors="coerce").dt.year.dropna().unique().astype(int).tolist()
        )
    except Exception:
        available_years = []

available_facultades = sorted(raw_df["FACULTAD"].dropna().unique().tolist()) if "FACULTAD" in raw_df.columns else []
available_escuelas = sorted(raw_df["ESCUELA_PROFESIONAL"].dropna().unique().tolist()) if "ESCUELA_PROFESIONAL" in raw_df.columns else []

with year_filter_placeholder:
    if available_years:
        selected_years = st.multiselect(
            "📅 Filtrar por Año",
            options=available_years,
            default=available_years,
            placeholder="Todos los años",
        )
    else:
        selected_years = []

with facultad_filter_placeholder:
    if available_facultades:
        selected_facultades = st.multiselect(
            "🏢 Filtrar por Facultad",
            options=available_facultades,
            default=[],
            placeholder="Todas las facultades",
        )
    else:
        selected_facultades = []

with escuela_filter_placeholder:
    if available_escuelas:
        selected_escuelas = st.multiselect(
            "🏫 Filtrar por Escuela",
            options=available_escuelas,
            default=[],
            placeholder="Todas las escuelas",
        )
    else:
        selected_escuelas = []

# ─────────────────────────────────────────
#  HERO HEADER
# ─────────────────────────────────────────
hero_col1, hero_col2 = st.columns([1, 6])
with hero_col1:
    if os.path.exists("logo.jpg"):
        st.image("logo.jpg", use_container_width=True)
with hero_col2:
    st.markdown("""
    <div class="hero-header">
        <h1 style="font-size: 2.2rem; line-height: 1.2;">Análisis de comentarios de egresados de la Universidad Andina del Cusco</h1>
        <p>Dashboard inteligente de comentarios · Limpieza · Clasificación · Sentimiento</p>
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────
#  RESUMEN INICIAL
# ─────────────────────────────────────────
total_raw = len(raw_df)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("📋 Total registros", f"{total_raw:,}")
with col2:
    non_empty = raw_df[comment_col].dropna().apply(
        lambda x: str(x).strip() not in ["-", "", "None", "nan"]
    ).sum()
    st.metric("💬 Con comentario", f"{non_empty:,}")
with col3:
    if available_years:
        st.metric("📅 Rango años", f"{min(available_years)} – {max(available_years)}")
    else:
        st.metric("📅 Rango años", "N/A")
with col4:
    st.metric("📁 Columna analizada", comment_col)

st.markdown("---")

# ─────────────────────────────────────────
#  BOTÓN DE ANÁLISIS
# ─────────────────────────────────────────
run_col, _ = st.columns([1, 2])
with run_col:
    run_analysis = st.button("🚀 Iniciar Análisis Completo", use_container_width=True)

# ─────────────────────────────────────────
#  EJECUCIÓN DEL ANÁLISIS
# ─────────────────────────────────────────
results_df = None

if use_cache and not run_analysis:
    cache = load_cache()
    if cache:
        results_df = pd.DataFrame(cache)
        if "temas" in results_df.columns:
            results_df["temas"] = results_df["temas"].apply(
                lambda x: x if isinstance(x, list) else (json.loads(x) if isinstance(x, str) and x.startswith("[") else ["Sin clasificar"])
            )
        st.success(f"♻️ Resultados cargados desde caché ({len(results_df):,} comentarios). Haz clic en **Iniciar Análisis** para re-procesar.")

if run_analysis or results_df is None:
    analyzer = CommentAnalyzer(min_words=min_words)
    progress_container = st.container()
    with progress_container:
        st.markdown("### ⚙️ Procesando comentarios...")
        prog_bar = st.progress(0)
        status_text = st.empty()

    status_text.markdown("🧹 **Paso 1/3:** Limpiando y normalizando texto...")
    prog_bar.progress(10)
    cleaned = analyzer.clean_dataframe(raw_df, comment_col, date_col)
    prog_bar.progress(33)

    status_text.markdown("🏷️ **Paso 2/3:** Clasificando por temas...")
    cleaned["temas"] = analyzer.classify_topics_batch(cleaned["comentario_limpio"].tolist())
    prog_bar.progress(66)

    status_text.markdown("💭 **Paso 3/3:** Analizando sentimiento...")
    cleaned["sentimiento"], cleaned["sentimiento_score"] = zip(
        *analyzer.analyze_sentiment_batch(cleaned["comentario_limpio"].tolist())
    )
    prog_bar.progress(100)
    status_text.markdown('<div class="status-box">✅ ¡Análisis completado exitosamente!</div>', unsafe_allow_html=True)

    results_df = cleaned
    save_cache(results_df.to_dict(orient="records"))
    time.sleep(0.5)
    progress_container.empty()

if results_df is None or len(results_df) == 0:
    st.info("👆 Haz clic en **Iniciar Análisis Completo** para comenzar.")
    st.stop()

# ─────────────────────────────────────────
#  APLICAR FILTRO DE AÑOS Y OTROS
# ─────────────────────────────────────────
plot_df = results_df.copy()
if selected_years and "fecha" in plot_df.columns:
    try:
        plot_df["fecha"] = pd.to_datetime(plot_df["fecha"], errors="coerce")
        plot_df = plot_df[plot_df["fecha"].dt.year.isin(selected_years)]
    except Exception:
        pass

if selected_facultades and "FACULTAD" in plot_df.columns:
    plot_df = plot_df[plot_df["FACULTAD"].isin(selected_facultades)]

if selected_escuelas and "ESCUELA_PROFESIONAL" in plot_df.columns:
    plot_df = plot_df[plot_df["ESCUELA_PROFESIONAL"].isin(selected_escuelas)]

if len(plot_df) == 0:
    st.warning("⚠️ No hay comentarios para los filtros seleccionados. Ajusta los filtros en el sidebar.")
    st.stop()

# ─────────────────────────────────────────
#  MÉTRICAS PRINCIPALES
# ─────────────────────────────────────────
st.markdown("## 📊 Resultados del Análisis")

# Calcular estadísticas de temas
all_topics_series = plot_df["temas"].explode()
topic_counts = all_topics_series.value_counts()

# Calcular score promedio por tema
topic_rows = []
for _, row in plot_df.iterrows():
    for t in row["temas"]:
        topic_rows.append({"Tema": t, "score": row["sentimiento_score"], "sentimiento": row["sentimiento"]})
ts_df = pd.DataFrame(topic_rows) if topic_rows else pd.DataFrame(columns=["Tema", "score", "sentimiento"])

topic_sentiment_avg = (
    ts_df.groupby("Tema")
    .agg(avg_score=("score", "mean"), total=("score", "count"))
    .reset_index()
    .sort_values("avg_score", ascending=False)
) if len(ts_df) > 0 else pd.DataFrame(columns=["Tema", "avg_score", "total"])

m1, m2, m3, m4, m5 = st.columns(5)
with m1:
    st.metric("✅ Comentarios analizados", f"{len(plot_df):,}")
with m2:
    pos_pct = (plot_df["sentimiento"] == "Positivo").mean() * 100
    st.metric("😊 Positivo", f"{pos_pct:.1f}%")
with m3:
    neg_pct = (plot_df["sentimiento"] == "Negativo").mean() * 100
    st.metric("😟 Negativo", f"{neg_pct:.1f}%")
with m4:
    st.metric("🏷️ Temas identificados", f"{len(topic_counts)}")
with m5:
    top_topic = topic_counts.index[0] if len(topic_counts) > 0 else "N/A"
    st.metric("🥇 Tema principal", top_topic)

# ─────────────────────────────────────────
#  RANKING DE SENTIMIENTO POR TEMA
# ─────────────────────────────────────────
if len(topic_sentiment_avg) >= 2:
    st.markdown("---")
    st.markdown("### 🏆 Ranking de Temas por Sentimiento")

    # Cards de mejor y peor
    top_n = min(3, len(topic_sentiment_avg))
    best_topics = topic_sentiment_avg.head(top_n)
    worst_topics = topic_sentiment_avg.tail(top_n).iloc[::-1]

    bcols = st.columns(top_n + 1 + top_n)  # best | separator | worst

    for i, (_, row) in enumerate(best_topics.iterrows()):
        with bcols[i]:
            score_pct = int((row["avg_score"] + 1) / 2 * 100)
            st.markdown(f"""
            <div class="rank-card-best">
                <div class="rank-label" style="color:#34d399;">🟢 Top {i+1} Positivo</div>
                <div class="rank-topic" style="color:#ffffff;">{row['Tema']}</div>
                <div class="rank-score" style="color:#a7f3d0;">Score: {row['avg_score']:+.3f} &nbsp;·&nbsp; {row['total']:,} comentarios</div>
            </div>
            """, unsafe_allow_html=True)

    bcols[top_n].markdown("<div style='height:100%;display:flex;align-items:center;justify-content:center;color:rgba(255,255,255,0.2);font-size:1.5rem;'>│</div>", unsafe_allow_html=True)

    for i, (_, row) in enumerate(worst_topics.iterrows()):
        with bcols[top_n + 1 + i]:
            st.markdown(f"""
            <div class="rank-card-worst">
                <div class="rank-label" style="color:#f87171;">🔴 Peor {i+1}</div>
                <div class="rank-topic" style="color:#ffffff;">{row['Tema']}</div>
                <div class="rank-score" style="color:#fca5a5;">Score: {row['avg_score']:+.3f} &nbsp;·&nbsp; {row['total']:,} comentarios</div>
            </div>
            """, unsafe_allow_html=True)

    # Gráfico de ranking completo
    st.markdown("#### 📊 Score Promedio de Sentimiento por Tema")
    st.caption("Score de **+1.0** = muy positivo · **0.0** = neutral · **-1.0** = muy negativo")

    ts_chart = topic_sentiment_avg.copy()
    ts_chart = ts_chart[ts_chart["Tema"] != "Sin clasificar"].sort_values("avg_score")
    ts_chart["color"] = ts_chart["avg_score"].apply(
        lambda s: "#34d399" if s > 0.15 else ("#f87171" if s < -0.15 else "#fbbf24")
    )
    ts_chart["etiqueta"] = ts_chart["avg_score"].apply(
        lambda s: "Positivo" if s > 0.15 else ("Negativo" if s < -0.15 else "Neutral")
    )

    fig_rank = px.bar(
        ts_chart,
        x="avg_score",
        y="Tema",
        orientation="h",
        color="etiqueta",
        color_discrete_map={"Positivo": "#34d399", "Neutral": "#fbbf24", "Negativo": "#f87171"},
        text=ts_chart["avg_score"].map(lambda v: f"{v:+.3f}"),
        hover_data={"total": True, "avg_score": ":.3f", "etiqueta": True},
        labels={"avg_score": "Score promedio", "Tema": "Tema", "etiqueta": "Sentimiento", "total": "Comentarios"},
        title="Ranking completo: Score de sentimiento por tema",
        category_orders={"etiqueta": ["Positivo", "Neutral", "Negativo"]},
    )
    fig_rank.add_vline(x=0, line_dash="dash", line_color="rgba(255,255,255,0.35)", line_width=1.5)
    fig_rank.update_traces(textposition="outside", textfont=dict(color="white", size=11))
    fig_rank.update_layout(
        **merge_layout(
            title_font=dict(size=15, color="white"),
            height=max(380, len(ts_chart) * 34),
            xaxis=dict(range=[-1.15, 1.15], tickformat="+.1f"),
            showlegend=True,
            legend=dict(
                title=dict(text="Sentimiento", font=dict(color="white")),
                bgcolor="rgba(255,255,255,0.07)",
                bordercolor="rgba(255,255,255,0.2)",
                borderwidth=1,
                font=dict(color="white"),
            ),
        )
    )
    st.plotly_chart(fig_rank, use_container_width=True)

st.markdown("---")

# ─────────────────────────────────────────
#  PESTAÑAS PRINCIPALES
# ─────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📊 Temas", "💭 Sentimiento", "🔍 Explorar Datos"])

# ══════════════════════════════════════════
#  TAB 1 – TEMAS
# ══════════════════════════════════════════
with tab1:
    st.markdown("### 📊 Distribución de Temas")
    top_n_topics = topic_counts.head(max_topics_bar).reset_index()
    top_n_topics.columns = ["Tema", "Menciones"]

    fig_bar = px.bar(
        top_n_topics,
        x="Menciones",
        y="Tema",
        orientation="h",
        color="Menciones",
        color_continuous_scale=["#667eea", "#a78bfa", "#ec4899", "#34d399"],
        title=f"Top {max_topics_bar} Temas más mencionados",
        text="Menciones",
        labels={"Menciones": "Nº de menciones", "Tema": "Categoría"},
    )
    fig_bar.update_traces(textposition="outside", textfont=dict(color="white", size=11))
    fig_bar.update_layout(
        **merge_layout(
            yaxis=dict(autorange="reversed"),
            title_font=dict(size=16, color="white"),
            height=max(420, max_topics_bar * 36),
            coloraxis=dict(
                colorbar=dict(
                    title=dict(text="Menciones", font=dict(color="white")),
                    tickfont=dict(color="white"),
                    outlinecolor="rgba(255,255,255,0.2)",
                    outlinewidth=1,
                    thickness=14,
                    len=0.7,
                )
            ),
        )
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    # ── Gráfico de Telaraña (Radar Chart)
    st.markdown("### 🕸️ Radar de Temas Principales")
    if len(top_n_topics) > 2:
        fig_radar = px.line_polar(
            top_n_topics,
            r="Menciones",
            theta="Tema",
            line_close=True,
            markers=True,
        )
        fig_radar.update_traces(fill="toself", line_color="#a78bfa")
        fig_radar.update_layout(
            **merge_layout(
                polar=dict(
                    radialaxis=dict(visible=True, color="white", gridcolor="rgba(255,255,255,0.2)"),
                    angularaxis=dict(color="white", gridcolor="rgba(255,255,255,0.2)")
                ),
                height=450,
            )
        )
        st.plotly_chart(fig_radar, use_container_width=True)
    else:
        st.info("No hay suficientes temas para mostrar un gráfico de telaraña.")

    # ── Heatmap tema × sentimiento
    st.markdown("### 🗺️ Mapa de Calor: Temas × Sentimiento")
    st.caption("Intensidad de cada color = número de comentarios en esa combinación")

    top_topics_list = topic_counts.head(10).index.tolist()
    heatmap_data = [
        {"Tema": t, "Sentimiento": row["sentimiento"]}
        for _, row in plot_df.iterrows()
        for t in row["temas"]
        if t in top_topics_list
    ]
    if heatmap_data:
        hm_df = pd.DataFrame(heatmap_data)
        # Ordenar columnas: Positivo → Neutral → Negativo
        hm_pivot = hm_df.groupby(["Tema", "Sentimiento"]).size().unstack(fill_value=0)
        for col in ["Positivo", "Neutral", "Negativo"]:
            if col not in hm_pivot.columns:
                hm_pivot[col] = 0
        hm_pivot = hm_pivot[["Positivo", "Neutral", "Negativo"]]

        fig_heat = px.imshow(
            hm_pivot,
            color_continuous_scale="Viridis",
            title="Cantidad de comentarios por Tema y Sentimiento (Top 10 temas)",
            aspect="auto",
            text_auto=True,
            labels=dict(color="Comentarios", x="Sentimiento", y="Tema"),
        )
        fig_heat.update_coloraxes(
            colorbar=dict(
                title=dict(text="Comentarios", font=dict(color="white")),
                tickfont=dict(color="white"),
                outlinecolor="rgba(255,255,255,0.2)",
                outlinewidth=1,
                thickness=14,
            )
        )
        fig_heat.update_traces(textfont=dict(color="white", size=12))
        fig_heat.update_layout(
            **merge_layout(
                title_font=dict(size=15, color="white"),
                xaxis=dict(side="bottom", tickfont=dict(color="white", size=12)),
                yaxis=dict(tickfont=dict(color="white", size=11)),
                height=max(350, len(top_topics_list) * 42),
            )
        )
        st.plotly_chart(fig_heat, use_container_width=True)

# ══════════════════════════════════════════
#  TAB 2 – SENTIMIENTO
# ══════════════════════════════════════════
with tab2:
    col_pie, col_sent_bar = st.columns(2)

    with col_pie:
        st.markdown("### 🥧 Distribución de Sentimiento")
        sent_counts = plot_df["sentimiento"].value_counts().reset_index()
        sent_counts.columns = ["Sentimiento", "Cantidad"]
        fig_pie = px.pie(
            sent_counts,
            names="Sentimiento",
            values="Cantidad",
            color="Sentimiento",
            color_discrete_map=SENTIMENT_COLORS,
            title="Sentimiento General",
            hole=0.45,
        )
        fig_pie.update_traces(
            textfont_size=13,
            pull=[0.05] * len(sent_counts),
            textinfo="label+percent+value",
        )
        fig_pie.update_layout(
            **merge_layout(
                title_font=dict(size=16, color="white"),
                showlegend=True,
                legend=dict(
                    title=dict(text="Sentimiento", font=dict(color="white")),
                    bgcolor="rgba(255,255,255,0.07)",
                    bordercolor="rgba(255,255,255,0.2)",
                    borderwidth=1,
                    font=dict(color="white"),
                ),
            )
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_sent_bar:
        st.markdown("### 📈 Sentimiento por Tema (Top 8)")
        sent_topic_data = [
            {"Tema": t, "Sentimiento": row["sentimiento"]}
            for _, row in plot_df.iterrows()
            for t in row["temas"]
            if t in topic_counts.head(8).index
        ]
        if sent_topic_data:
            st_df = pd.DataFrame(sent_topic_data)
            st_grouped = st_df.groupby(["Tema", "Sentimiento"]).size().reset_index(name="Cantidad")
            fig_sent_bar = px.bar(
                st_grouped,
                x="Tema",
                y="Cantidad",
                color="Sentimiento",
                barmode="group",
                color_discrete_map=SENTIMENT_COLORS,
                title="Sentimiento por Tema",
                category_orders={"Sentimiento": ["Positivo", "Neutral", "Negativo"]},
            )
            fig_sent_bar.update_layout(
                **merge_layout(
                    xaxis_tickangle=-35,
                    title_font=dict(size=16, color="white"),
                    showlegend=True,
                    legend=dict(
                        title=dict(text="Sentimiento", font=dict(color="white")),
                        bgcolor="rgba(255,255,255,0.07)",
                        bordercolor="rgba(255,255,255,0.2)",
                        borderwidth=1,
                        font=dict(color="white"),
                    ),
                )
            )
            st.plotly_chart(fig_sent_bar, use_container_width=True)

    # ── Evolución temporal
    if "fecha" in plot_df.columns:
        st.markdown("### 📅 Evolución del Sentimiento en el Tiempo")
        try:
            tmp = plot_df.copy()
            tmp["fecha"] = pd.to_datetime(tmp["fecha"], errors="coerce")
            tmp = tmp.dropna(subset=["fecha"])
            tmp["año_mes"] = tmp["fecha"].dt.to_period("M").astype(str)
            time_data = tmp.groupby(["año_mes", "sentimiento"]).size().reset_index(name="Cantidad")
            fig_time = px.line(
                time_data,
                x="año_mes",
                y="Cantidad",
                color="sentimiento",
                color_discrete_map=SENTIMENT_COLORS,
                title="Tendencia de Sentimiento Mensual",
                markers=True,
                category_orders={"sentimiento": ["Positivo", "Neutral", "Negativo"]},
            )
            fig_time.update_layout(
                **merge_layout(
                    xaxis_tickangle=-45,
                    title_font=dict(size=16, color="white"),
                    showlegend=True,
                    legend=dict(
                        title=dict(text="Sentimiento", font=dict(color="white")),
                        bgcolor="rgba(255,255,255,0.07)",
                        bordercolor="rgba(255,255,255,0.2)",
                        borderwidth=1,
                        font=dict(color="white"),
                    ),
                )
            )
            st.plotly_chart(fig_time, use_container_width=True)
        except Exception:
            pass

# ══════════════════════════════════════════
#  TAB 3 – EXPLORAR DATOS
# ══════════════════════════════════════════
with tab3:
    st.markdown("### 🔍 Explorador de Comentarios")

    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        filter_sentiment = st.multiselect(
            "Filtrar por Sentimiento",
            options=["Positivo", "Neutral", "Negativo"],
            default=[],
            placeholder="Todos los sentimientos",
        )
    with fc2:
        all_topics_list = sorted(topic_counts.index.tolist())
        filter_topics = st.multiselect(
            "Filtrar por Tema",
            options=all_topics_list,
            default=[],
            placeholder="Todos los temas",
        )
    with fc3:
        search_text = st.text_input("🔎 Buscar en comentarios", placeholder="Escribe una palabra clave...")

    # Aplicar filtros adicionales sobre plot_df (ya filtrado por año)
    display_df = plot_df.copy()
    if filter_sentiment:
        display_df = display_df[display_df["sentimiento"].isin(filter_sentiment)]
    if filter_topics:
        display_df = display_df[display_df["temas"].apply(lambda t: any(x in t for x in filter_topics))]
    if search_text:
        display_df = display_df[display_df["comentario_limpio"].str.contains(search_text, case=False, na=False)]

    st.markdown(f"**{len(display_df):,}** comentarios encontrados")

    show_cols = ["comentario_limpio", "temas", "sentimiento", "sentimiento_score"]
    if "fecha" in display_df.columns:
        show_cols = ["fecha"] + show_cols

    display_table = display_df[show_cols].copy()
    display_table["temas"] = display_table["temas"].apply(
        lambda x: " | ".join(x) if isinstance(x, list) else x
    )
    display_table.columns = [c.replace("_", " ").title() for c in display_table.columns]

    st.dataframe(
        display_table,
        use_container_width=True,
        height=460,
        column_config={
            "Comentario Limpio": st.column_config.TextColumn("Comentario", width="large"),
            "Temas": st.column_config.TextColumn("Temas", width="medium"),
            "Sentimiento": st.column_config.TextColumn("Sentimiento", width="small"),
            "Sentimiento Score": st.column_config.NumberColumn("Score", format="%+.3f"),
        },
    )

    # ── Exportar
    st.markdown("### 💾 Exportar Resultados")
    ex1, ex2 = st.columns(2)
    with ex1:
        export_for_excel = results_df.copy()
        export_for_excel["temas"] = export_for_excel["temas"].apply(
            lambda x: " | ".join(x) if isinstance(x, list) else x
        )
        excel_bytes = df_to_excel(export_for_excel)  # sin renombrar columna
        st.download_button(
            label="📥 Descargar Excel completo (todos los años)",
            data=excel_bytes,
            file_name="egresados_analizado.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with ex2:
        export_filtered = display_df.copy()
        if "temas" in export_filtered.columns:
            export_filtered["temas"] = export_filtered["temas"].apply(
                lambda x: " | ".join(x) if isinstance(x, list) else x
            )
        csv_bytes = export_filtered.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button(
            label="📄 Descargar CSV con filtros aplicados",
            data=csv_bytes,
            file_name="egresados_filtrado.csv",
            mime="text/csv",
            use_container_width=True,
        )

# ─────────────────────────────────────────
#  FOOTER
# ─────────────────────────────────────────
st.markdown("""
<div class="footer">
    🎓 Análisis de Comentarios de Egresados · Procesamiento NLP Local · 2026
</div>
""", unsafe_allow_html=True)
