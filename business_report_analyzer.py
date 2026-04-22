"""
Business Report Analyzer — Streamlit + Grok API
===================================================
Run with:
    pip install streamlit openai pandas PyPDF2 python-dotenv
    streamlit run business_report_analyzer.py
"""

import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI
import pandas as pd
import json
import io

load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Business Report Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;1,400&family=DM+Sans:wght@400;500&display=swap');

    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    h1, h2, h3 { font-family: 'EB Garamond', serif !important; font-weight: 400 !important; }

    .main { background-color: #f5f4f0; }
    .block-container { max-width: 860px; padding-top: 2rem; }

    .metric-card {
        background: #eeebe4;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        text-align: left;
    }
    .metric-label { font-size: 0.75rem; color: #777; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px; }
    .metric-value { font-size: 1.6rem; font-weight: 500; color: #1a1a18; }
    .metric-change-up   { font-size: 0.78rem; color: #27500a; margin-top: 4px; }
    .metric-change-down { font-size: 0.78rem; color: #791f1f; margin-top: 4px; }
    .metric-change-neu  { font-size: 0.78rem; color: #555;    margin-top: 4px; }

    .insight-card {
        background: #ffffff;
        border: 0.5px solid rgba(0,0,0,0.12);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
    }
    .insight-title { font-weight: 500; font-size: 0.95rem; margin-bottom: 6px; }
    .insight-body  { font-size: 0.88rem; color: #555; line-height: 1.6; }

    .tag-info  { background:#E6F1FB; color:#0C447C; padding:2px 10px; border-radius:6px; font-size:0.72rem; font-weight:500; }
    .tag-warn  { background:#FAEEDA; color:#633806; padding:2px 10px; border-radius:6px; font-size:0.72rem; font-weight:500; }
    .tag-good  { background:#EAF3DE; color:#27500A; padding:2px 10px; border-radius:6px; font-size:0.72rem; font-weight:500; }
    .tag-alert { background:#FCEBEB; color:#791F1F; padding:2px 10px; border-radius:6px; font-size:0.72rem; font-weight:500; }

    .rec-card {
        display: flex; gap: 12px; align-items: flex-start;
        background: #fff;
        border: 0.5px solid rgba(0,0,0,0.12);
        border-radius: 10px;
        padding: 0.9rem 1rem;
        margin-bottom: 8px;
    }
    .rec-num {
        flex-shrink: 0; width: 26px; height: 26px; border-radius: 50%;
        background: #185FA5; color: #fff; font-size: 0.78rem; font-weight: 500;
        display: flex; align-items: center; justify-content: center;
    }
    .rec-text { font-size: 0.88rem; color: #444; line-height: 1.55; }

    .summary-box {
        background: #fff;
        border-left: 3px solid #378ADD;
        border-radius: 0 12px 12px 0;
        padding: 1.1rem 1.3rem;
        margin-bottom: 1.5rem;
        font-size: 0.93rem;
        line-height: 1.7;
        color: #1a1a18;
    }

    .stChatMessage { border-radius: 10px !important; }
    div[data-testid="stChatInput"] { border-radius: 10px !important; }

    .footer { text-align:center; font-size:0.78rem; color:#aaa; font-style:italic; margin-top:2rem; }
</style>
""", unsafe_allow_html=True)


# ── Prompts ───────────────────────────────────────────────────────────────────
ANALYSIS_SYSTEM = """You are an expert business analyst. When given business document content, analyze it and respond ONLY with a valid JSON object (no markdown, no explanation, no ```json fences — just raw JSON) with this exact structure:

{
  "summary": "2-3 sentence executive summary",
  "metrics": [
    {"label":"Metric Name","value":"formatted value","change":"+12%","trend":"up|down|neutral"}
  ],
  "insights": [
    {"title":"Insight title","body":"2-3 sentence explanation","type":"info|warn|good|alert"}
  ],
  "recommendations": ["Full recommendation 1","Full recommendation 2","Full recommendation 3"],
  "dataType": "sales|hr|financial|operations|marketing|other"
}

Extract real numbers. Pick the 4-6 most important KPIs. Give 3-5 insights. Be specific."""

QA_SYSTEM = """You are a business analyst assistant. Answer follow-up questions about the business document concisely, citing actual numbers from the data when possible. Plain text only, no markdown."""


# ── Helpers ───────────────────────────────────────────────────────────────────
def extract_csv(file) -> str:
    df = pd.read_csv(file)
    rows, cols = df.shape
    preview = df.head(50).to_csv(index=False)
    return f"CSV Data ({rows} rows, {cols} columns):\n\n{preview}"


def extract_pdf(file) -> str:
    if not PDF_SUPPORT:
        return "PDF support not available. Install PyPDF2: pip install PyPDF2"
    reader = PyPDF2.PdfReader(file)
    pages = min(len(reader.pages), 10)
    text = ""
    for i in range(pages):
        text += reader.pages[i].extract_text() or ""
    return text[:8000]


def extract_txt(file) -> str:
    return file.read().decode("utf-8", errors="ignore")[:8000]


def analyze_document(client, doc_text: str) -> dict:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": ANALYSIS_SYSTEM},
            {"role": "user", "content": f"Analyze this business document:\n\n{doc_text}"}
        ],
        temperature=0.3
    )

    raw = response.choices[0].message.content
    clean = raw.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(clean)
    except:
        st.error("Model returned invalid JSON. Try again.")
        return {}


def ask_followup(client, doc_text: str, history: list, question: str) -> str:
    msgs = [{"role": m["role"], "content": m["content"]} for m in history]
    msgs.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": QA_SYSTEM + f"\n\nDocument content:\n{doc_text[:4000]}"},
            *msgs
        ],
        temperature=0.3
    )

    return response.choices[0].message.content


def render_tag(tag_type: str) -> str:
    return f'<span class="tag-{tag_type}">{tag_type.upper()}</span>'


def trend_arrow(trend: str) -> str:
    return {"up": "▲", "down": "▼", "neutral": "→"}.get(trend, "")


# ── Session state ─────────────────────────────────────────────────────────────
for key, default in [
    ("doc_text", ""),
    ("analysis", None),
    ("qa_history", []),
    ("file_name", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("<h1 style='text-align:center;margin-bottom:0.2rem'>Business Report Analyzer</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#888;font-style:italic;margin-bottom:2rem'>Upload a sales, HR, or financial report — get instant AI-powered insights</p>", unsafe_allow_html=True)

# ── Sidebar: API key ──────────────────────────────────s
# ────────────────────────
with st.sidebar:
    st.markdown("### Configuration")

    st.caption("Your key is never stored. It only lives in this session.")
    st.divider()
    st.markdown("**Supported formats**")
    st.markdown("- CSV (sales, HR, operations data)\n- PDF (reports, statements)\n- TXT (raw data exports)")
    st.divider()
    

# ── Main: Upload ──────────────────────────────────────────────────────────────
uploaded = st.file_uploader(
    "Drop your report here",
    type=["csv", "pdf", "txt"],
    label_visibility="collapsed",
)

if uploaded and uploaded.name != st.session_state.file_name:
    st.session_state.file_name = uploaded.name
    st.session_state.analysis = None
    st.session_state.qa_history = []
    with st.spinner("Reading file..."):
        ext = uploaded.name.rsplit(".", 1)[-1].lower()
        if ext == "csv":
            st.session_state.doc_text = extract_csv(uploaded)
        elif ext == "pdf":
            st.session_state.doc_text = extract_pdf(uploaded)
        else:
            st.session_state.doc_text = extract_txt(uploaded)
    st.success(f"✓ Loaded **{uploaded.name}** ({len(st.session_state.doc_text):,} chars)")

# ── Analyze button ────────────────────────────────────────────────────────────
if st.session_state.doc_text and not st.session_state.analysis:
    if st.button("⚡ Analyze Document", type="primary", use_container_width=True):
        if not api_key:
            st.error("Please enter your Anthropic API key in the sidebar.")
        else:
            client = OpenAI(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1"
                )
            with st.spinner("Analyzing with Grok... identifying KPIs, patterns, and recommendations"):
                try:
                    st.session_state.analysis = analyze_document(client, st.session_state.doc_text)
                except json.JSONDecodeError as e:
                    st.error(f"Could not parse Grok's response as JSON: {e}")
                except Exception as e:
                    st.error(f"Error: {e}")
                    st.error("Invalid API key. Please check your key in the sidebar.")
                except Exception as e:
                    st.error(f"Analysis failed: {e}")

# ── Results ───────────────────────────────────────────────────────────────────
if st.session_state.analysis:
    a = st.session_state.analysis

    # Summary
    dtype = a.get("dataType", "report").upper()
    st.markdown(f"""
    <div class="summary-box">
        <span style="font-size:0.72rem;font-weight:500;letter-spacing:0.07em;color:#888;text-transform:uppercase">
            Executive Summary &nbsp;·&nbsp; <span class="tag-info">{dtype}</span>
        </span><br><br>
        {a.get("summary", "")}
    </div>
    """, unsafe_allow_html=True)

    # Metrics grid
    metrics = a.get("metrics", [])
    if metrics:
        st.markdown("##### Key Metrics")
        cols = st.columns(min(len(metrics), 4))
        for i, m in enumerate(metrics[:4]):
            trend = m.get("trend", "neutral")
            arrow = trend_arrow(trend)
            change_class = f"metric-change-{trend if trend in ('up','down') else 'neu'}"
            with cols[i % 4]:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">{m.get('label','')}</div>
                    <div class="metric-value">{m.get('value','—')}</div>
                    <div class="{change_class}">{arrow} {m.get('change','')}</div>
                </div>
                """, unsafe_allow_html=True)

        # Second row if more than 4 metrics
        if len(metrics) > 4:
            cols2 = st.columns(min(len(metrics) - 4, 4))
            for i, m in enumerate(metrics[4:8]):
                trend = m.get("trend", "neutral")
                arrow = trend_arrow(trend)
                change_class = f"metric-change-{trend if trend in ('up','down') else 'neu'}"
                with cols2[i % 4]:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">{m.get('label','')}</div>
                        <div class="metric-value">{m.get('value','—')}</div>
                        <div class="{change_class}">{arrow} {m.get('change','')}</div>
                    </div>
                    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Two-column: Insights + Recommendations
    col_l, col_r = st.columns([3, 2], gap="large")

    with col_l:
        st.markdown("##### Key Insights")
        for ins in a.get("insights", []):
            tag = render_tag(ins.get("type", "info"))
            st.markdown(f"""
            <div class="insight-card">
                <div class="insight-title">{tag}&nbsp; {ins.get('title','')}</div>
                <div class="insight-body">{ins.get('body','')}</div>
            </div>
            """, unsafe_allow_html=True)

    with col_r:
        st.markdown("##### Top Recommendations")
        for i, rec in enumerate(a.get("recommendations", [])[:3], 1):
            st.markdown(f"""
            <div class="rec-card">
                <div class="rec-num">{i}</div>
                <div class="rec-text">{rec}</div>
            </div>
            """, unsafe_allow_html=True)

    st.divider()

    # ── Q&A section ───────────────────────────────────────────────────────────
    st.markdown("##### Ask follow-up questions about your report")

    for msg in st.session_state.qa_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    if prompt := st.chat_input("e.g. Which region underperformed? What caused the Q3 dip?"):
        if not api_key:
            st.error("API key required for follow-up questions.")
        else:
            st.session_state.qa_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.write(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1"
)
                        answer = ask_followup(
                            client,
                            st.session_state.doc_text,
                            st.session_state.qa_history[:-1],
                            prompt,
                        )
                        st.write(answer)
                        st.session_state.qa_history.append({"role": "assistant", "content": answer})
                    except Exception as e:
                        st.error(f"Could not answer: {e}")

    st.divider()
    if st.button("🔄 Upload a new report", use_container_width=True):
        for k in ["doc_text", "analysis", "qa_history", "file_name"]:
            st.session_state[k] = "" if k in ("doc_text", "file_name") else (None if k == "analysis" else [])
        st.rerun()

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='footer'>Your API key and document stay local — nothing is sent to any server except Anthropic's API.</div>",
    unsafe_allow_html=True,
)
