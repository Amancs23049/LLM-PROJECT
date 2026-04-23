import json
import os
import random
import tempfile
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from utils.file_utils import (
    extract_text_from_docx,
    extract_text_from_pdf,
    extract_text_from_txt,
    extract_text_from_url,
)
from utils.llm_utils import generate_flashcards
from utils.storage_utils import (
    delete_deck,
    load_all_decks,
    save_deck,
    update_deck_stats,
)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="FlashAI — Smart Flashcard Generator",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL CSS
# ─────────────────────────────────────────────────────────────────────────────

def inject_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700;800&display=swap');

        /* ── Reset & Base ── */
        *, *::before, *::after { box-sizing: border-box; }
        html, body, .stApp { font-family: 'Inter', sans-serif !important; }

        /* ── Advanced Colorful Background ── */
        @keyframes gradientBG {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }

        .stApp {
            background-color: #0b0914 !important;
            background-image: 
                radial-gradient(circle at 15% 50%, rgba(236, 72, 153, 0.15) 0%, transparent 40%),
                radial-gradient(circle at 85% 30%, rgba(139, 92, 246, 0.15) 0%, transparent 40%),
                radial-gradient(circle at 50% 80%, rgba(56, 189, 248, 0.15) 0%, transparent 40%),
                radial-gradient(circle at 50% 20%, rgba(99, 102, 241, 0.15) 0%, transparent 40%) !important;
            background-size: 150% 150% !important;
            animation: gradientBG 20s ease infinite !important;
            color: #f8fafc !important;
        }

        /* Hide Streamlit chrome */
        #MainMenu, footer, header { visibility: hidden !important; }
        .block-container { padding-top: 2rem !important; padding-bottom: 2rem !important; }

        /* ── Sidebar ── */
        [data-testid="stSidebar"] {
            background: rgba(11, 9, 20, 0.7) !important;
            backdrop-filter: blur(20px) !important;
            -webkit-backdrop-filter: blur(20px) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.05) !important;
        }
        [data-testid="stSidebar"] * { color: #f1f5f9 !important; }

        /* ── Tabs ── */
        .stTabs [data-baseweb="tab-list"] {
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(12px);
            border-radius: 16px;
            padding: 8px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            gap: 8px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 12px !important;
            color: #94a3b8 !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
            padding: 10px 24px !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: #ffffff !important;
            background: rgba(255, 255, 255, 0.08) !important;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #ec4899 0%, #8b5cf6 50%, #3b82f6 100%) !important;
            color: #ffffff !important;
            box-shadow: 0 4px 15px rgba(236, 72, 153, 0.4) !important;
            transform: scale(1.02);
            border: none !important;
        }

        /* ── Buttons ── */
        .stButton > button {
            background: linear-gradient(120deg, #ec4899, #8b5cf6, #38bdf8) !important;
            background-size: 200% auto !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 14px !important;
            font-weight: 700 !important;
            font-size: 0.95rem !important;
            padding: 12px 28px !important;
            transition: all 0.4s ease !important;
            box-shadow: 0 4px 15px rgba(236, 72, 153, 0.3), 0 8px 30px rgba(139, 92, 246, 0.2) !important;
            text-transform: uppercase;
            letter-spacing: 0.05em !important;
        }
        .stButton > button:hover {
            background-position: right center !important;
            transform: translateY(-3px) !important;
            box-shadow: 0 6px 20px rgba(236, 72, 153, 0.5), 0 12px 40px rgba(139, 92, 246, 0.4) !important;
        }
        .stButton > button:active { transform: translateY(0) scale(0.98) !important; }

        /* Secondary-style download buttons */
        .stDownloadButton > button {
            background: rgba(255, 255, 255, 0.05) !important;
            backdrop-filter: blur(8px) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
            color: #f8fafc !important;
            box-shadow: 0 4px 10px rgba(0,0,0,0.2) !important;
            text-transform: none !important;
            letter-spacing: 0 !important;
            border-radius: 12px !important;
        }
        .stDownloadButton > button:hover {
            background: rgba(255, 255, 255, 0.1) !important;
            border-color: rgba(236, 72, 153, 0.5) !important;
            box-shadow: 0 0 15px rgba(236, 72, 153, 0.2) !important;
        }

        /* ── Inputs ── */
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea {
            background: rgba(15, 23, 42, 0.5) !important;
            backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            color: #f8fafc !important;
            border-radius: 12px !important;
            font-family: 'Inter', sans-serif !important;
            transition: all 0.3s ease !important;
        }
        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: #ec4899 !important;
            box-shadow: 0 0 0 4px rgba(236, 72, 153, 0.15), 0 0 15px rgba(139, 92, 246, 0.2) !important;
            background: rgba(15, 23, 42, 0.7) !important;
        }
        .stSelectbox > div > div,
        .stMultiSelect > div > div {
            background: rgba(15, 23, 42, 0.5) !important;
            backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 12px !important;
            color: #f8fafc !important;
        }

        /* ── Progress bar ── */
        .stProgress > div > div > div {
            background: linear-gradient(90deg, #ec4899, #8b5cf6, #06b6d4) !important;
            background-size: 200% 200% !important;
            animation: gradientBG 3s ease infinite !important;
            border-radius: 99px !important;
        }

        /* ── Metrics ── */
        [data-testid="stMetricValue"] {
            background: linear-gradient(120deg, #f472b6, #c084fc, #38bdf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: 800 !important;
            font-family: 'Space Grotesk', sans-serif !important;
        }
        [data-testid="stMetricLabel"] { color: #94a3b8 !important; font-size: 0.85rem !important; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px; }

        /* ── Radio ── */
        .stRadio [data-testid="stMarkdownContainer"] p { color: #f8fafc !important; font-weight: 500; }

        /* ── Slider ── */
        .stSlider [data-baseweb="slider"] [data-testid="stThumbValue"] { color: #f8fafc !important; }
        .stSlider [data-baseweb="slider"] [data-testid="stTickBar"] { background: linear-gradient(90deg, #ec4899, #8b5cf6) !important; }

        /* ── Spinner ── */
        .stSpinner > div { border-top-color: #ec4899 !important; border-left-color: #3b82f6 !important; }

        /* ── Alerts ── */
        .stAlert { 
            border-radius: 16px !important; 
            backdrop-filter: blur(10px) !important;
            border: 1px solid rgba(255,255,255,0.08) !important;
            background: rgba(255, 255, 255, 0.03) !important;
        }

        /* ── Divider ── */
        hr { border-color: rgba(255, 255, 255, 0.08) !important; margin: 2rem 0 !important; }

        /* ── Typography helpers ── */
        .hero-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 3.5rem;
            font-weight: 800;
            background: linear-gradient(to right, #f472b6, #c084fc, #38bdf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1.1;
            margin-bottom: 12px;
            text-shadow: 0 10px 30px rgba(236, 72, 153, 0.2);
            animation: gradientBG 8s ease infinite;
            background-size: 200% auto;
        }
        .hero-sub {
            color: #cbd5e1;
            font-size: 1.15rem;
            font-weight: 400;
            margin-bottom: 36px;
            max-width: 650px;
        }

        /* ── Glassmorphism card ── */
        .glass-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 28px;
            margin: 16px 0;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
            position: relative;
            overflow: hidden;
        }
        .glass-card::before {
            content: "";
            position: absolute;
            top: 0; left: -100%; width: 50%; height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.03), transparent);
            transform: skewX(-20deg);
            transition: 0.5s;
        }
        .glass-card:hover::before { left: 150%; }
        .glass-card:hover {
            border-color: rgba(236, 72, 153, 0.4);
            box-shadow: 0 10px 40px rgba(236, 72, 153, 0.15), 0 0 20px rgba(139, 92, 246, 0.1);
            transform: translateY(-4px);
            background: rgba(255, 255, 255, 0.05);
        }

        /* ── Deck card ── */
        .deck-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 18px;
            padding: 22px 26px;
            transition: all 0.3s ease;
            backdrop-filter: blur(12px);
        }
        .deck-card:hover {
            border-color: rgba(56, 189, 248, 0.5);
            background: rgba(56, 189, 248, 0.05);
            box-shadow: 0 8px 30px rgba(56, 189, 248, 0.15);
            transform: scale(1.02);
        }

        /* ── Badges ── */
        .badge {
            display: inline-block;
            border-radius: 8px;
            padding: 4px 12px;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .badge-easy   { background: rgba(52,211,153,.15); color: #34d399; border: 1px solid rgba(52,211,153,.3); box-shadow: 0 0 10px rgba(52,211,153,.2); }
        .badge-medium { background: rgba(251,191,36,.15); color: #fbbf24; border: 1px solid rgba(251,191,36,.3); box-shadow: 0 0 10px rgba(251,191,36,.2); }
        .badge-hard   { background: rgba(248,113,113,.15);  color: #f87171; border: 1px solid rgba(248,113,113,.3); box-shadow: 0 0 10px rgba(248,113,113,.2); }
        .badge-qa     { background: rgba(96,165,250,.15); color: #60a5fa; border: 1px solid rgba(96,165,250,.3); }
        .badge-tf     { background: rgba(192,132,252,.15); color: #c084fc; border: 1px solid rgba(192,132,252,.3); }
        .badge-fb     { background: rgba(45,212,191,.15); color: #2dd4bf; border: 1px solid rgba(45,212,191,.3); }

        /* ── Quiz answer radio cleanup ── */
        div[data-testid="stRadio"] > label { color: #f8fafc !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────

def init_state():
    defaults = {
        "flashcards": [],
        "current_deck_name": "",
        "input_text": "",
        "generated": False,
        # study mode
        "study_index": 0,
        "study_ratings": {},
        "study_show_answer": False,
        # quiz mode
        "quiz_questions": [],
        "quiz_answers": {},
        "quiz_submitted": False,
        "quiz_score": 0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ─────────────────────────────────────────────────────────────────────────────
# FLIP-CARD HTML
# ─────────────────────────────────────────────────────────────────────────────

def flip_card_html(question: str, answer: str, card_id: int, difficulty: str, qtype: str) -> str:
    diff_colors = {"Easy": "#10b981", "Medium": "#f59e0b", "Hard": "#ef4444"}
    type_labels  = {"qa": "Q&A", "truefalse": "True / False", "fillblank": "Fill-in-blank"}
    dc = diff_colors.get(difficulty, "#6366f1")
    tl = type_labels.get(qtype, "Q&A")
    cid = f"fc{card_id}"

    # Escape quotes for safe HTML injection
    q = question.replace('"', "&quot;").replace("'", "&#39;")
    a = answer.replace('"', "&quot;").replace("'", "&#39;")

    return f"""
    <style>
      body {{ margin: 0; padding: 0; overflow: hidden; font-family: 'Inter', sans-serif; box-sizing: border-box; }}
      * {{ box-sizing: border-box; }}
      .wrap-{cid} {{ perspective: 1400px; width: 100%; height: 300px; cursor: pointer; user-select: none; }}
      .inner-{cid} {{ position: relative; width: 100%; height: 100%; transition: transform .7s cubic-bezier(.4,0,.2,1); transform-style: preserve-3d; }}
      .wrap-{cid}.flipped .inner-{cid} {{ transform: rotateY(180deg); }}
      .face {{ position: absolute; width: 100%; height: 100%; backface-visibility: hidden; border-radius: 20px; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2); }}
      .front-{cid} {{ background: linear-gradient(135deg, rgba(236,72,153,.15), rgba(139,92,246,.1)); border: 1px solid rgba(236,72,153,.3); backdrop-filter: blur(12px); box-shadow: inset 0 0 20px rgba(236,72,153,.05); }}
      .back-{cid} {{ background: linear-gradient(135deg, rgba(56,189,248,.15), rgba(59,130,246,.1)); border: 1px solid rgba(56,189,248,.3); transform: rotateY(180deg); backdrop-filter: blur(12px); box-shadow: inset 0 0 20px rgba(56,189,248,.05); }}
      
      .scroll-content {{ padding: 26px 24px; display: flex; flex-direction: column; justify-content: flex-start; width: 100%; height: 100%; overflow-y: auto; overflow-x: hidden; }}
      .card-meta {{ font-size: 11px; font-weight: 700; color: #f472b6; margin-bottom: 12px; letter-spacing: 0.05em; text-transform: uppercase; flex-shrink: 0; }}
      .card-q {{ color: #f8fafc; font-size: 1.1rem; font-weight: 600; line-height: 1.6; padding-bottom: 15px; }}
      .card-a {{ color: #e0f2fe; font-size: 1.05rem; line-height: 1.6; font-weight: 500; padding-bottom: 15px; white-space: pre-wrap; }}
      .card-hint {{ color: #94a3b8; font-size: 11px; margin-top: auto; font-weight: 500; text-align: center; }}
      .diff-pill {{ display: inline-block; background: {dc}22; color: {dc}; border: 1px solid {dc}66; border-radius: 10px; padding: 2px 10px; font-size: 10px; font-weight: 800; }}
      
      ::-webkit-scrollbar {{ width: 6px; }}
      ::-webkit-scrollbar-thumb {{ background: rgba(255,255,255,0.2); border-radius: 10px; }}
    </style>
    <div class="wrap-{cid}" id="{cid}" onclick="this.classList.toggle('flipped')">
      <div class="inner-{cid}">
        <div class="face front-{cid}">
          <div class="scroll-content">
            <div class="card-meta">
              Card #{card_id} &nbsp;
              <span class="diff-pill">{difficulty}</span> &nbsp;
              <span style="color:#cbd5e1;">{tl}</span>
            </div>
            <div class="card-q">{q}</div>
            <div class="card-hint">👆 Click to reveal answer</div>
          </div>
        </div>
        <div class="face back-{cid}">
          <div class="scroll-content">
            <div class="card-meta" style="color:#38bdf8;">ANSWER</div>
            <div class="card-a">{a}</div>
          </div>
        </div>
      </div>
    </div>
    """


# ─────────────────────────────────────────────────────────────────────────────
# EXPORT HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def export_json(cards: list, name: str) -> str:
    data = [{"Question": c["question"], "Answer": c["answer"],
             "Type": c["type"], "Difficulty": c["difficulty"]} for c in cards]
    return json.dumps(data, indent=2, ensure_ascii=False)


def export_csv(cards: list) -> str:
    data = [{"Question": c["question"], "Answer": c["answer"],
             "Type": c["type"], "Difficulty": c["difficulty"]} for c in cards]
    return pd.DataFrame(data).to_csv(index=False)


def export_markdown(cards: list, name: str) -> str:
    md = f"# {name} — Flashcards\n\n"
    for c in cards:
        md += (
            f"## Card {c['id']}  "
            f"<small>({c['difficulty']} · {c['type']})</small>\n\n"
            f"**Q:** {c['question']}\n\n"
            f"**A:** {c['answer']}\n\n---\n\n"
        )
    return md


def export_anki(cards: list, name: str):
    """Returns raw bytes of an .apkg file, or None if genanki not installed."""
    try:
        import genanki

        model = genanki.Model(
            1_607_392_319,
            "FlashAI Model",
            fields=[{"name": "Question"}, {"name": "Answer"}],
            templates=[{
                "name": "Card 1",
                "qfmt": "{{Question}}",
                "afmt": "{{FrontSide}}<hr id=answer>{{Answer}}",
            }],
        )
        deck = genanki.Deck(2_059_400_110, name)
        for c in cards:
            deck.add_note(genanki.Note(model=model, fields=[c["question"], c["answer"]]))

        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as f:
            genanki.Package(deck).write_to_file(f.name)
            tmp_path = f.name

        with open(tmp_path, "rb") as f:
            data = f.read()
        os.unlink(tmp_path)
        return data
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — GENERATE
# ─────────────────────────────────────────────────────────────────────────────

def tab_generate():
    st.markdown('<div class="hero-title">🧠 FlashAI Generator</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">Transform any content into smart, interactive flashcards — powered by AI</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([2, 1], gap="large")

    # ── Input panel ──
    with left:
        method = st.radio(
            "Input Method",
            ["📄 Upload File", "📝 Paste Text", "🌐 Enter URL"],
            horizontal=True,
            label_visibility="collapsed",
        )

        final_text = ""

        if method == "📄 Upload File":
            uploaded = st.file_uploader(
                "Drop your file here",
                type=["pdf", "txt", "docx"],
                help="Supports PDF, TXT, and DOCX formats",
            )
            if uploaded:
                with st.spinner("Extracting text…"):
                    ext = uploaded.name.rsplit(".", 1)[-1].lower()
                    if ext == "pdf":
                        final_text = extract_text_from_pdf(uploaded)
                    elif ext == "txt":
                        final_text = extract_text_from_txt(uploaded)
                    elif ext == "docx":
                        final_text = extract_text_from_docx(uploaded)

                if final_text and not final_text.startswith("Error"):
                    st.success(f"✅ Extracted **{len(final_text.split()):,}** words from `{uploaded.name}`")
                    with st.expander("📋 Preview extracted text"):
                        st.text(final_text[:2000] + ("…" if len(final_text) > 2000 else ""))
                elif final_text.startswith("Error"):
                    st.error(final_text)

        elif method == "📝 Paste Text":
            final_text = st.text_area(
                "Paste your educational content",
                height=260,
                placeholder="Paste notes, articles, lecture slides, textbook chapters…",
                label_visibility="collapsed",
            )

        else:  # URL
            url = st.text_input(
                "Enter URL",
                placeholder="https://en.wikipedia.org/wiki/Quantum_computing",
                label_visibility="collapsed",
            )
            if url:
                with st.spinner("Fetching content from URL…"):
                    final_text = extract_text_from_url(url)
                if final_text.startswith("Error"):
                    st.error(final_text)
                    final_text = ""
                else:
                    st.success(f"✅ Fetched **{len(final_text.split()):,}** words")

        if final_text and not final_text.startswith("Error"):
            st.session_state.input_text = final_text

    # ── Settings panel ──
    with right:
        st.markdown("#### ⚙️ Settings")

        num_cards = st.slider("Number of flashcards", 3, 20, 10)

        q_type_opts = ["Q&A", "True / False", "Fill-in-blank"]
        selected_labels = st.multiselect(
            "Question types",
            q_type_opts,
            default=["Q&A"],
            help="Mix types for richer practice",
        )
        type_map = {"Q&A": "qa", "True / False": "truefalse", "Fill-in-blank": "fillblank"}
        selected_types = [type_map[t] for t in selected_labels] or ["qa"]

        model_choice = st.selectbox(
            "AI Model",
            ["flan-t5-base (fast)", "flan-t5-large (better quality)"],
            help="Large gives higher-quality cards but takes longer to load",
        )
        model_name = "google/flan-t5-large" if "large" in model_choice else "google/flan-t5-base"

        st.markdown("---")
        deck_name = st.text_input("💾 Deck name", value=f"Deck — {datetime.now().strftime('%b %d, %Y')}")
        topic     = st.text_input("🏷️ Subject / topic", placeholder="e.g. Biology, History…")

    # ── Generate button ──
    st.markdown("---")
    gen_col, _ = st.columns([1, 5])
    with gen_col:
        gen_clicked = st.button("⚡ Generate Flashcards", use_container_width=True)

    if gen_clicked:
        txt = st.session_state.get("input_text", "")
        if not txt or len(txt.strip()) < 50:
            st.error("⚠️ Please provide content with at least 50 characters.")
            return

        bar = st.progress(0, text="🤖 AI is thinking…")
        with st.spinner(""):
            cards = generate_flashcards(
                txt,
                num_cards=num_cards,
                question_types=selected_types,
                model_name=model_name,
            )

        bar.progress(80, text="💾 Saving deck…")
        if cards:
            st.session_state.flashcards        = cards
            st.session_state.current_deck_name = deck_name
            st.session_state.generated         = True
            st.session_state.study_index       = 0
            st.session_state.study_ratings     = {}
            st.session_state.quiz_questions    = []
            save_deck(deck_name, cards, topic=topic or "General")

        bar.progress(100, text="✅ Done!")

    # ── Display cards ──
    if st.session_state.generated and st.session_state.flashcards:
        cards = st.session_state.flashcards
        name  = st.session_state.current_deck_name

        st.markdown(f"### ✨ {len(cards)} Flashcards — *{name}*")

        easy = sum(1 for c in cards if c["difficulty"] == "Easy")
        med  = sum(1 for c in cards if c["difficulty"] == "Medium")
        hard = sum(1 for c in cards if c["difficulty"] == "Hard")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("📚 Total", len(cards))
        m2.metric("🟢 Easy",   easy)
        m3.metric("🟡 Medium", med)
        m4.metric("🔴 Hard",   hard)

        st.markdown("---")
        st.markdown("#### 🃏 Your Flashcards — click any card to flip it")

        cols = st.columns(2, gap="medium")
        for i, card in enumerate(cards):
            with cols[i % 2]:
                components.html(
                    flip_card_html(
                        card["question"], card["answer"],
                        card["id"], card["difficulty"], card["type"],
                    ),
                    height=320,
                )

        # ── Export row ──
        st.markdown("---")
        st.markdown("#### 📤 Export")
        ec1, ec2, ec3, ec4 = st.columns(4, gap="small")

        with ec1:
            st.download_button(
                "📄 JSON", export_json(cards, name),
                file_name=f"{name}.json", mime="application/json",
                use_container_width=True,
            )
        with ec2:
            st.download_button(
                "📊 CSV", export_csv(cards),
                file_name=f"{name}.csv", mime="text/csv",
                use_container_width=True,
            )
        with ec3:
            st.download_button(
                "✍️ Markdown", export_markdown(cards, name),
                file_name=f"{name}.md", mime="text/markdown",
                use_container_width=True,
            )
        with ec4:
            apkg = export_anki(cards, name)
            if apkg:
                st.download_button(
                    "🃏 Anki (.apkg)", apkg,
                    file_name=f"{name}.apkg",
                    mime="application/octet-stream",
                    use_container_width=True,
                )
            else:
                st.button("🃏 Anki (pip install genanki)", disabled=True, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — MY DECKS
# ─────────────────────────────────────────────────────────────────────────────

def tab_my_decks():
    st.markdown('<div class="hero-title">📚 My Decks</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">All your saved flashcard collections in one place</div>', unsafe_allow_html=True)

    decks = load_all_decks()

    if not decks:
        st.info("🗂️ No decks saved yet. Generate some flashcards first!")
        return

    search = st.text_input("🔍 Search decks", placeholder="Filter by name or subject…", label_visibility="collapsed")
    if search:
        decks = [d for d in decks if search.lower() in d["name"].lower()
                 or search.lower() in d.get("topic", "").lower()]

    decks = sorted(decks, key=lambda x: x.get("created_at", ""), reverse=True)

    for deck in decks:
        stats   = deck.get("stats", {})
        total   = stats.get("total", 0)
        reviewed= stats.get("reviewed", 0)
        pct     = int(reviewed / total * 100) if total else 0
        created = deck.get("created_at", "")[:10]

        st.markdown(
            f"""
            <div class="deck-card">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <span style="font-size:1.15rem;font-weight:600;color:#e2e8f0;">📖 {deck['name']}</span>
                  <span style="margin-left:12px;font-size:11px;color:#4b5563;">🏷️ {deck.get('topic','General')}</span>
                </div>
                <span style="font-size:11px;color:#4b5563;">📅 {created}</span>
              </div>
              <div style="margin-top:8px;color:#6b7280;font-size:13px;">
                🃏 {total} cards &nbsp;·&nbsp; ✅ {reviewed} reviewed &nbsp;·&nbsp;
                <span style="color:#6366f1;">📈 {pct}% complete</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, c3, _ = st.columns([1, 1, 1, 4], gap="small")
        with c1:
            if st.button("👁️ Load", key=f"load_{deck['name']}"):
                st.session_state.flashcards        = deck["cards"]
                st.session_state.current_deck_name = deck["name"]
                st.session_state.generated         = True
                st.success(f"Loaded **{deck['name']}**! Switch to the Generate tab to view cards.")
        with c2:
            if st.button("🎓 Study", key=f"study_{deck['name']}"):
                st.session_state.flashcards        = deck["cards"]
                st.session_state.current_deck_name = deck["name"]
                st.session_state.study_index       = 0
                st.session_state.study_ratings     = {}
                st.session_state.study_show_answer = False
                st.success("Deck loaded! Switch to the Study Mode tab.")
        with c3:
            if st.button("🗑️ Delete", key=f"del_{deck['name']}"):
                delete_deck(deck["name"])
                st.rerun()

        st.markdown("<div style='margin-bottom:6px;'></div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 — STUDY MODE
# ─────────────────────────────────────────────────────────────────────────────

def tab_study():
    st.markdown('<div class="hero-title">🎓 Study Mode</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">Review cards one by one — rate each to track your spaced repetition progress</div>',
        unsafe_allow_html=True,
    )

    cards = st.session_state.flashcards
    if not cards:
        st.info("📂 Load a deck from **My Decks** or generate flashcards first!")
        return

    idx      = st.session_state.study_index
    ratings  = st.session_state.study_ratings
    total    = len(cards)
    reviewed = len(ratings)

    # Progress bar
    pct = reviewed / total
    st.progress(pct, text=f"Progress: {reviewed} / {total} cards reviewed")

    # ── Session complete ──
    if reviewed == total:
        easy = sum(1 for r in ratings.values() if r == "Easy")
        med  = sum(1 for r in ratings.values() if r == "Medium")
        hard = sum(1 for r in ratings.values() if r == "Hard")

        st.success("🎉 Session complete! Great work.")
        s1, s2, s3 = st.columns(3)
        s1.metric("😊 Easy",   easy)
        s2.metric("😐 Medium", med)
        s3.metric("😰 Hard",   hard)

        update_deck_stats(
            st.session_state.current_deck_name,
            list(ratings.values()),
        )

        if st.button("🔄 Restart Session"):
            st.session_state.study_index       = 0
            st.session_state.study_ratings     = {}
            st.session_state.study_show_answer = False
            st.rerun()
        return

    card = cards[idx]

    # ── Navigation ──
    n1, n2, n3 = st.columns([1, 3, 1])
    with n1:
        if st.button("⬅️ Prev") and idx > 0:
            st.session_state.study_index       -= 1
            st.session_state.study_show_answer  = False
            st.rerun()
    with n2:
        st.markdown(
            f"<p style='text-align:center;color:#4b5563;margin:0;'>Card {idx + 1} of {total}</p>",
            unsafe_allow_html=True,
        )
    with n3:
        if st.button("Next ➡️") and idx < total - 1:
            st.session_state.study_index       += 1
            st.session_state.study_show_answer  = False
            st.rerun()

    # ── Question box ──
    diff_colors = {"Easy": "#10b981", "Medium": "#f59e0b", "Hard": "#ef4444"}
    dc = diff_colors.get(card["difficulty"], "#6366f1")

    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg, rgba(236,72,153,.07), rgba(139,92,246,.07));
                    backdrop-filter:blur(10px);border:1px solid rgba(236,72,153,.3);
                    border-radius:20px;padding:40px;margin:16px 0;text-align:center;
                    box-shadow:0 8px 32px rgba(0,0,0,0.15);">
          <div style="color:#f472b6;font-size:12px;font-weight:800;letter-spacing:.1em;margin-bottom:16px;">
            CARD {idx+1} &nbsp;·&nbsp;
            <span style="color:{dc};">{card['difficulty']}</span> &nbsp;·&nbsp;
            {card['type'].upper()}
          </div>
          <div style="color:#f8fafc;font-size:1.3rem;font-weight:600;line-height:1.6;">
            {card['question']}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Show / hide answer
    reveal_col, _ = st.columns([1, 3])
    with reveal_col:
        if st.button("👁️ Show / Hide Answer", use_container_width=True):
            st.session_state.study_show_answer = not st.session_state.study_show_answer

    if st.session_state.study_show_answer:
        st.markdown(
            f"""
            <div style="background:linear-gradient(135deg, rgba(56,189,248,.07), rgba(59,130,246,.07));
                        backdrop-filter:blur(10px);border:1px solid rgba(56,189,248,.3);
                        border-radius:20px;padding:32px;margin:12px 0;text-align:center;
                        box-shadow:0 8px 32px rgba(0,0,0,0.15);">
              <div style="color:#38bdf8;font-size:12px;font-weight:800;letter-spacing:.1em;margin-bottom:12px;">
                ANSWER
              </div>
              <div style="color:#e0f2fe;font-size:1.15rem;font-weight:500;line-height:1.6;">{card['answer']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**How well did you know this?**")
        r1, r2, r3 = st.columns(3)

        def rate_and_advance(rating: str):
            st.session_state.study_ratings[idx] = rating
            st.session_state.study_show_answer   = False
            if idx < total - 1:
                st.session_state.study_index += 1
            st.rerun()

        with r1:
            if st.button("😊 Easy",   use_container_width=True, key=f"easy_{idx}"):
                rate_and_advance("Easy")
        with r2:
            if st.button("😐 Medium", use_container_width=True, key=f"med_{idx}"):
                rate_and_advance("Medium")
        with r3:
            if st.button("😰 Hard",   use_container_width=True, key=f"hard_{idx}"):
                rate_and_advance("Hard")


# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 — QUIZ MODE
# ─────────────────────────────────────────────────────────────────────────────

def tab_quiz():
    st.markdown('<div class="hero-title">🎯 Quiz Mode</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">Test your knowledge with auto-generated multiple-choice questions</div>',
        unsafe_allow_html=True,
    )

    cards = st.session_state.flashcards
    if len(cards) < 3:
        st.info("📂 Load or generate a deck with at least **3 cards** to start a quiz!")
        return

    # ── Build quiz ──
    if not st.session_state.quiz_questions:
        if st.button("🎮 Start Quiz", use_container_width=False):
            questions = []
            all_answers = [c["answer"] for c in cards]
            for card in cards:
                correct    = card["answer"]
                distractors = [a for a in all_answers if a != correct]
                options    = random.sample(distractors, min(3, len(distractors))) + [correct]
                random.shuffle(options)
                questions.append({
                    "question": card["question"],
                    "correct":  correct,
                    "options":  options,
                })
            st.session_state.quiz_questions = questions
            st.session_state.quiz_answers   = {}
            st.session_state.quiz_submitted = False
            st.session_state.quiz_score     = 0
            st.rerun()
        return

    questions = st.session_state.quiz_questions

    # ── Answer phase ──
    if not st.session_state.quiz_submitted:
        for i, q in enumerate(questions):
            st.markdown(
                f"""
                <div class="glass-card">
                  <div style="color:#6366f1;font-size:11px;font-weight:700;margin-bottom:8px;">
                    QUESTION {i+1} / {len(questions)}
                  </div>
                  <div style="color:#e2e8f0;font-size:1.05rem;font-weight:500;">{q['question']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            ans = st.radio(
                f"q{i}",
                q["options"],
                key=f"q_{i}",
                index=None,
                label_visibility="collapsed",
            )
            st.session_state.quiz_answers[i] = ans
            st.markdown("")

        all_answered = all(st.session_state.quiz_answers.get(i) for i in range(len(questions)))
        if all_answered:
            if st.button("✅ Submit Quiz"):
                score = sum(
                    1
                    for i, q in enumerate(questions)
                    if st.session_state.quiz_answers.get(i) == q["correct"]
                )
                st.session_state.quiz_score     = score
                st.session_state.quiz_submitted = True
                st.rerun()

    # ── Results phase ──
    else:
        score = st.session_state.quiz_score
        total = len(questions)
        pct   = score / total * 100

        grade_color = "#10b981" if pct >= 70 else "#f59e0b" if pct >= 50 else "#ef4444"
        grade_text  = ("🏆 Excellent!" if pct >= 80
                       else "👍 Good job!" if pct >= 60
                       else "📖 Keep practising!")

        st.markdown(
            f"""
            <div style="text-align:center;padding:44px;
                        background:rgba(99,102,241,.07);border-radius:20px;
                        border:1px solid rgba(99,102,241,.28);margin-bottom:24px;">
              <div style="font-size:3.2rem;font-weight:800;color:{grade_color};">
                {score} / {total}
              </div>
              <div style="font-size:1.4rem;color:#e2e8f0;margin:6px 0;">{pct:.0f}%</div>
              <div style="color:#6b7280;font-size:1rem;">{grade_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 📝 Answer Review")
        for i, q in enumerate(questions):
            user = st.session_state.quiz_answers.get(i, "—")
            ok   = user == q["correct"]
            color, icon = ("#10b981", "✅") if ok else ("#ef4444", "❌")
            wrong_row = (
                "" if ok
                else f'<div style="color:#10b981;font-size:.9rem;">✓ Correct: {q["correct"]}</div>'
            )
            st.markdown(
                f"""
                <div style="padding:16px;background:rgba(255,255,255,.025);
                            border-left:4px solid {color};border-radius:8px;margin:8px 0;">
                  <div style="color:#6b7280;font-size:11px;">Q{i+1}</div>
                  <div style="color:#e2e8f0;font-weight:500;margin:4px 0;">{q['question']}</div>
                  <div style="color:{color};font-size:.9rem;">{icon} Your answer: {user}</div>
                  {wrong_row}
                </div>
                """,
                unsafe_allow_html=True,
            )

        rc1, rc2 = st.columns(2)
        with rc1:
            if st.button("🔄 Retry Quiz"):
                st.session_state.quiz_questions = []
                st.session_state.quiz_answers   = {}
                st.session_state.quiz_submitted = False
                st.rerun()
        with rc2:
            if st.button("🆕 New Quiz"):
                st.session_state.quiz_questions = []
                st.session_state.quiz_answers   = {}
                st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# TAB 5 — ANALYTICS
# ─────────────────────────────────────────────────────────────────────────────

def tab_analytics():
    st.markdown('<div class="hero-title">📊 Analytics</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Insights into your flashcard library and study habits</div>', unsafe_allow_html=True)

    decks = load_all_decks()
    if not decks:
        st.info("📂 No data yet. Generate and study flashcards to populate your analytics.")
        return

    all_cards    = [c for d in decks for c in d.get("cards", [])]
    total_cards  = len(all_cards)
    total_decks  = len(decks)
    total_review = sum(d["stats"].get("reviewed", 0) for d in decks)
    completion   = f"{total_review / total_cards * 100:.0f}%" if total_cards else "0%"

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("🃏 Total Cards",   total_cards)
    m2.metric("📚 Total Decks",   total_decks)
    m3.metric("✅ Cards Reviewed", total_review)
    m4.metric("📈 Completion",     completion)

    st.markdown("---")

    # ── Difficulty pie ──
    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        diff_counts = {"Easy": 0, "Medium": 0, "Hard": 0}
        for c in all_cards:
            diff_counts[c.get("difficulty", "Easy")] = diff_counts.get(c.get("difficulty", "Easy"), 0) + 1

        fig_pie = px.pie(
            values=list(diff_counts.values()),
            names=list(diff_counts.keys()),
            title="Difficulty Distribution",
            color=list(diff_counts.keys()),
            color_discrete_map={"Easy": "#10b981", "Medium": "#f59e0b", "Hard": "#ef4444"},
            hole=0.45,
        )
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#c4c9e2",
            title_font_color="#e2e8f0",
            legend=dict(font=dict(color="#c4c9e2")),
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # ── Cards per deck bar ──
    with col_b:
        d_names  = [d["name"][:22] for d in decks]
        d_totals = [d["stats"]["total"] for d in decks]

        fig_bar = px.bar(
            x=d_names, y=d_totals,
            title="Cards per Deck",
            color=d_totals,
            color_continuous_scale=["#4f46e5", "#7c3aed", "#a855f7"],
            labels={"x": "Deck", "y": "Cards"},
        )
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#c4c9e2",
            title_font_color="#e2e8f0",
            xaxis=dict(gridcolor="rgba(99,102,241,.12)"),
            yaxis=dict(gridcolor="rgba(99,102,241,.12)"),
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Question type bar ──
    type_labels = {"qa": "Q&A", "truefalse": "True/False", "fillblank": "Fill-in-blank"}
    type_counts = {}
    for c in all_cards:
        t = c.get("type", "qa")
        type_counts[t] = type_counts.get(t, 0) + 1

    if type_counts:
        fig_type = px.bar(
            x=[type_labels.get(k, k) for k in type_counts],
            y=list(type_counts.values()),
            title="Question Types",
            color_discrete_sequence=["#6366f1", "#8b5cf6", "#a78bfa"],
        )
        fig_type.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#c4c9e2",
            title_font_color="#e2e8f0",
            xaxis=dict(gridcolor="rgba(99,102,241,.12)"),
            yaxis=dict(gridcolor="rgba(99,102,241,.12)"),
        )
        st.plotly_chart(fig_type, use_container_width=True)

    # ── Deck review table ──
    st.markdown("#### 📋 Deck Overview")
    table_data = []
    for d in decks:
        s = d["stats"]
        table_data.append({
            "Deck":     d["name"],
            "Topic":    d.get("topic", "—"),
            "Cards":    s["total"],
            "Reviewed": s["reviewed"],
            "Easy":     s["easy"],
            "Medium":   s["medium"],
            "Hard":     s["hard"],
            "Created":  d.get("created_at", "")[:10],
        })
    st.dataframe(
        pd.DataFrame(table_data),
        use_container_width=True,
        hide_index=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown(
            """
            <div style="text-align:center;padding:24px 0 16px;">
              <div style="font-size:3.5rem; filter: drop-shadow(0 0 10px rgba(236,72,153,0.5));">🧠</div>
              <div style="font-family:'Space Grotesk',sans-serif;font-size:1.8rem;font-weight:800;
                          background:linear-gradient(to right,#f472b6,#c084fc,#38bdf8);
                          -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                          margin-top: 8px;">
                FlashAI
              </div>
              <div style="color:#94a3b8;font-size:13px;font-weight:500;letter-spacing:0.05em;margin-top:4px;text-transform:uppercase;">Smart Study Assistant</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # Current deck info
        cards = st.session_state.get("flashcards", [])
        if cards:
            name = st.session_state.get("current_deck_name", "Unnamed")
            reviewed = len(st.session_state.get("study_ratings", {}))
            quiz_score = st.session_state.get("quiz_score", 0)
            quiz_total = len(st.session_state.get("quiz_questions", []))

            st.markdown(
                f"""
                <div style="background:linear-gradient(135deg, rgba(236,72,153,.1), rgba(139,92,246,.1));
                            border-radius:16px;padding:18px;backdrop-filter:blur(10px);
                            border:1px solid rgba(236,72,153,.25);margin-bottom:16px;
                            box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                  <div style="font-size:11px;font-weight:800;color:#f472b6;
                              letter-spacing:.08em;margin-bottom:8px;">ACTIVE DECK</div>
                  <div style="color:#f8fafc;font-weight:700;font-size:1.05rem;">{name}</div>
                  <div style="color:#cbd5e1;font-size:13px;margin-top:4px;">{len(cards)} cards</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(f"- 📖 Reviewed: **{reviewed}/{len(cards)}**")
            if quiz_total:
                st.markdown(f"- 🎯 Last quiz: **{quiz_score}/{quiz_total}**")

        st.markdown("---")

        # Quick links
        st.markdown("**Quick tips**")
        st.markdown(
            "- Upload a PDF lecture note to generate cards fast\n"
            "- Mix Q&A + True/False for variety\n"
            "- Use Study Mode with spaced repetition daily\n"
            "- Export to Anki for mobile review"
        )

        st.markdown("---")
        st.markdown(
            "<div style='color:#334155;font-size:11px;text-align:center;'>"
            "Powered by FLAN-T5 · Built with Streamlit"
            "</div>",
            unsafe_allow_html=True,
        )


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    inject_css()
    init_state()
    render_sidebar()

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "⚡ Generate",
        "📚 My Decks",
        "🎓 Study Mode",
        "🎯 Quiz Mode",
        "📊 Analytics",
    ])

    with tab1: tab_generate()
    with tab2: tab_my_decks()
    with tab3: tab_study()
    with tab4: tab_quiz()
    with tab5: tab_analytics()


if __name__ == "__main__":
    main()
