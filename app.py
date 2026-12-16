"""
Student Helper Agent — Modern Streamlit Web GUI
-----------------------------------------------
Run with:
    uv run streamlit run app.py
"""

import html
import os
import uuid

import streamlit as st

# Sync Streamlit Cloud secrets (if configured) into environment variables before importing agent
try:
    for _secret_key in ("GROQ_API_KEY", "MODEL_NAME", "SUMMARY_MODEL"):
        if _secret_key in st.secrets and not os.getenv(_secret_key):
            os.environ[_secret_key] = str(st.secrets[_secret_key])
except Exception:
    pass

from agent import MODEL_NAME, make_study_plan, stream_reply

# ---------------------------------------------------------------------------
# 1. PAGE SETUP & SESSION STATE
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Student Helper Agent",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

if not os.getenv("GROQ_API_KEY"):
    st.error(
        "**Missing `GROQ_API_KEY`.** "
        "On Streamlit Cloud, open **Manage app → Settings → Secrets** and add:\n\n"
        '```toml\nGROQ_API_KEY = "gsk_your_key_here"\n```'
    )
    st.stop()

defaults = {
    "theme": "dark",
    "messages": [],
    "thread_id": "student-1",
    "pending_prompt": None,
    "plans_created": 0,
    "latest_plan": None,
    "latest_plan_title": "",
    "plan_input_text": "",
    "completed_topics": {},
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ---------------------------------------------------------------------------
# 2. DYNAMIC THEME PALETTE & CUSTOM CSS (Dark / Light Switchable)
# ---------------------------------------------------------------------------
THEMES = {
    "dark": {
        "bg_app": "#0B0F17",
        "bg_sidebar": "#111622",
        "bg_card": "#161C2C",
        "bg_card_hover": "#1D253A",
        "bg_input": "#161C2C",
        "bg_user_msg": "#1B2338",
        "bg_bot_msg": "#121826",
        "bg_table_head": "#1D253A",
        "bg_table_alt": "#161C2C",
        "bg_code": "#0F172A",
        "text_code": "#E2E8F0",
        "border": "#263147",
        "border_strong": "#3B4A6B",
        "text_primary": "#F3F4F6",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "accent": "#6366F1",
        "accent_hover": "#818CF8",
        "accent_soft": "rgba(99, 102, 241, 0.14)",
        "mint": "#10B981",
        "mint_soft": "rgba(16, 185, 129, 0.14)",
        "hero_grad": "linear-gradient(135deg, rgba(99,102,241,0.18) 0%, rgba(16,185,129,0.10) 100%)",
        "shadow": "0 8px 24px rgba(0, 0, 0, 0.28)",
    },
    "light": {
        "bg_app": "#F8FAFC",
        "bg_sidebar": "#FFFFFF",
        "bg_card": "#FFFFFF",
        "bg_card_hover": "#F1F5F9",
        "bg_input": "#FFFFFF",
        "bg_user_msg": "#EEF2FF",
        "bg_bot_msg": "#FFFFFF",
        "bg_table_head": "#F1F5F9",
        "bg_table_alt": "#F8FAFC",
        "bg_code": "#F1F5F9",
        "text_code": "#1E293B",
        "border": "#E2E8F0",
        "border_strong": "#CBD5E1",
        "text_primary": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "accent": "#4F46E5",
        "accent_hover": "#4338CA",
        "accent_soft": "rgba(79, 70, 229, 0.10)",
        "mint": "#059669",
        "mint_soft": "rgba(5, 150, 105, 0.10)",
        "hero_grad": "linear-gradient(135deg, rgba(79,70,229,0.10) 0%, rgba(5,150,105,0.08) 100%)",
        "shadow": "0 6px 20px rgba(15, 23, 42, 0.06)",
    },
}

T = THEMES[st.session_state.theme]

st.markdown(
    f"""
    <style>
    :root {{
        --bg-app: {T["bg_app"]};
        --bg-sidebar: {T["bg_sidebar"]};
        --bg-card: {T["bg_card"]};
        --bg-card-hover: {T["bg_card_hover"]};
        --bg-input: {T["bg_input"]};
        --bg-user-msg: {T["bg_user_msg"]};
        --bg-bot-msg: {T["bg_bot_msg"]};
        --bg-table-head: {T["bg_table_head"]};
        --bg-table-alt: {T["bg_table_alt"]};
        --bg-code: {T["bg_code"]};
        --text-code: {T["text_code"]};
        --border: {T["border"]};
        --border-strong: {T["border_strong"]};
        --text-primary: {T["text_primary"]};
        --text-secondary: {T["text_secondary"]};
        --text-muted: {T["text_muted"]};
        --accent: {T["accent"]};
        --accent-hover: {T["accent_hover"]};
        --accent-soft: {T["accent_soft"]};
        --mint: {T["mint"]};
        --mint-soft: {T["mint_soft"]};
        --hero-grad: {T["hero_grad"]};
        --shadow: {T["shadow"]};
    }}

    /* App Canvas & Typography */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
        background-color: var(--bg-app) !important;
        color: var(--text-primary) !important;
    }}

    .block-container {{
        max-width: 1020px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }}

    h1, h2, h3, h4, p, li, label, span {{
        color: var(--text-primary);
    }}

    .stCaption, [data-testid="stCaptionContainer"] p {{
        color: var(--text-muted) !important;
    }}

    /* Hide default Streamlit chrome */
    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}

    /* Sidebar Styling */
    [data-testid="stSidebar"] {{
        background-color: var(--bg-sidebar) !important;
        border-right: 1px solid var(--border) !important;
    }}

    [data-testid="stSidebar"] * {{
        color: var(--text-primary);
    }}

    /* Brand Card in Sidebar */
    .brand-card {{
        background: var(--hero-grad);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 1rem 1.1rem;
        margin-bottom: 0.9rem;
    }}
    .brand-title {{
        font-size: 1.15rem;
        font-weight: 700;
        margin: 0 0 0.25rem 0;
        color: var(--text-primary);
    }}
    .brand-sub {{
        font-size: 0.82rem;
        color: var(--text-muted);
        margin: 0;
    }}
    .model-pill {{
        display: inline-block;
        margin-top: 0.6rem;
        padding: 0.22rem 0.6rem;
        border-radius: 999px;
        background: var(--accent-soft);
        border: 1px solid var(--border);
        color: var(--accent-hover);
        font-size: 0.74rem;
        font-weight: 600;
        word-break: break-all;
    }}

    /* Sidebar Mini Stats */
    .stat-grid {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 0.6rem;
        margin: 0.5rem 0 0.8rem 0;
    }}
    .stat-box {{
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 0.7rem 0.8rem;
        text-align: center;
    }}
    .stat-value {{
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--accent);
        line-height: 1.2;
    }}
    .stat-label {{
        font-size: 0.73rem;
        color: var(--text-muted);
        margin-top: 0.15rem;
    }}

    /* Hero Banner */
    .hero-box {{
        background: var(--hero-grad);
        border: 1px solid var(--border);
        border-radius: 18px;
        padding: 1.6rem 1.8rem;
        margin-bottom: 1.25rem;
        box-shadow: var(--shadow);
    }}
    .hero-badge {{
        display: inline-block;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        font-size: 0.78rem;
        font-weight: 600;
        margin-bottom: 0.6rem;
    }}
    .hero-title {{
        font-size: 1.75rem;
        font-weight: 800;
        margin: 0 0 0.35rem 0;
        letter-spacing: -0.02em;
        color: var(--text-primary);
    }}
    .hero-desc {{
        font-size: 0.96rem;
        color: var(--text-secondary);
        margin: 0;
    }}

    /* KPI Cards (Study Plan) */
    .kpi-card {{
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        box-shadow: var(--shadow);
    }}
    .kpi-label {{
        font-size: 0.8rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.04em;
        font-weight: 600;
    }}
    .kpi-value {{
        font-size: 1.6rem;
        font-weight: 800;
        color: var(--text-primary);
        margin-top: 0.25rem;
    }}
    .kpi-accent {{
        color: var(--accent);
    }}
    .kpi-mint {{
        color: var(--mint);
    }}

    /* Tip Callout Card */
    .tip-card {{
        background: var(--mint-soft);
        border: 1px solid var(--mint);
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin-top: 1rem;
        color: var(--text-primary);
    }}

    /* Buttons */
    .stButton > button, .stDownloadButton > button {{
        background-color: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 0.6rem 0.95rem !important;
        font-weight: 600 !important;
        transition: all 0.18s ease !important;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover {{
        background-color: var(--bg-card-hover) !important;
        border-color: var(--accent) !important;
        transform: translateY(-1px);
    }}
    .stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button {{
        background-color: var(--accent) !important;
        color: #FFFFFF !important;
        border-color: var(--accent) !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
    }}
    .stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] > button:hover {{
        background-color: var(--accent-hover) !important;
        border-color: var(--accent-hover) !important;
    }}

    /* Text Inputs (Sidebar & Study Plan Form) */
    .stTextInput input {{
        background-color: var(--bg-input) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
    }}
    .stTextInput input:focus {{
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px var(--accent-soft) !important;
    }}

    /* Bottom Chat Input Bar — Clean Single Container & Balanced Ratio */
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"] {{
        background-color: var(--bg-app) !important;
    }}
    [data-testid="stBottomBlockContainer"] {{
        max-width: 1020px !important;
        margin: 0 auto !important;
        padding: 0.75rem 1rem 1.25rem 1rem !important;
    }}
    [data-testid="stChatInput"] {{
        background-color: var(--bg-input) !important;
        border: 1.5px solid var(--border-strong) !important;
        border-radius: 16px !important;
        box-shadow: var(--shadow) !important;
        padding: 0.2rem 0.35rem !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
    }}
    [data-testid="stChatInput"]:focus-within {{
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px var(--accent-soft), var(--shadow) !important;
    }}
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] [data-baseweb="textarea"],
    [data-testid="stChatInput"] [data-baseweb="base-input"] {{
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }}
    [data-testid="stChatInput"] textarea {{
        background-color: transparent !important;
        color: var(--text-primary) !important;
        border: none !important;
        box-shadow: none !important;
        font-size: 0.96rem !important;
        line-height: 1.5 !important;
        padding: 0.55rem 0.75rem !important;
        min-height: 44px !important;
    }}
    [data-testid="stChatInput"] textarea::placeholder {{
        color: var(--text-muted) !important;
        opacity: 0.9 !important;
    }}
    [data-testid="stChatInputSubmitButton"] {{
        background-color: var(--accent) !important;
        color: #FFFFFF !important;
        border-radius: 11px !important;
        margin: 0.25rem !important;
        transition: background-color 0.15s ease !important;
    }}
    [data-testid="stChatInputSubmitButton"]:hover {{
        background-color: var(--accent-hover) !important;
    }}
    [data-testid="stChatInputSubmitButton"] svg {{
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
    }}

    /* Tabs */
    [data-testid="stTabs"] button {{
        color: var(--text-muted) !important;
        font-weight: 600 !important;
        font-size: 0.96rem !important;
    }}
    [data-testid="stTabs"] button[aria-selected="true"] {{
        color: var(--accent) !important;
        border-bottom-color: var(--accent) !important;
    }}

    /* Chat Message Bubbles */
    [data-testid="stChatMessage"] {{
        background-color: var(--bg-bot-msg) !important;
        border: 1px solid var(--border) !important;
        border-radius: 14px !important;
        padding: 1rem 1.15rem !important;
        margin-bottom: 0.75rem !important;
        box-shadow: var(--shadow);
    }}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
        background-color: var(--bg-user-msg) !important;
        border-color: var(--border-strong) !important;
    }}

    /* Expanders & Dividers */
    [data-testid="stExpander"] {{
        background-color: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
    }}
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary svg {{
        color: var(--text-primary) !important;
        fill: var(--text-primary) !important;
    }}
    hr {{
        border-color: var(--border) !important;
    }}

    /* Markdown Tables, Code Blocks, Blockquotes & Columns (Light & Dark Readable) */
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] strong,
    [data-testid="stMarkdownContainer"] em,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4 {{
        color: var(--text-primary) !important;
    }}
    [data-testid="stMarkdownContainer"] a {{
        color: var(--accent) !important;
    }}
    [data-testid="stMarkdownContainer"] table {{
        width: 100% !important;
        border-collapse: collapse !important;
        margin: 0.75rem 0 !important;
        background-color: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        overflow: hidden !important;
    }}
    [data-testid="stMarkdownContainer"] thead,
    [data-testid="stMarkdownContainer"] thead tr {{
        background-color: var(--bg-table-head) !important;
    }}
    [data-testid="stMarkdownContainer"] th {{
        background-color: var(--bg-table-head) !important;
        color: var(--text-primary) !important;
        font-weight: 700 !important;
        text-align: left !important;
        padding: 0.65rem 0.85rem !important;
        border: 1px solid var(--border) !important;
    }}
    [data-testid="stMarkdownContainer"] td {{
        background-color: var(--bg-card) !important;
        color: var(--text-primary) !important;
        padding: 0.6rem 0.85rem !important;
        border: 1px solid var(--border) !important;
    }}
    [data-testid="stMarkdownContainer"] tbody tr:nth-child(even) td {{
        background-color: var(--bg-table-alt) !important;
    }}
    [data-testid="stMarkdownContainer"] code {{
        background-color: var(--bg-code) !important;
        color: var(--text-code) !important;
        border: 1px solid var(--border) !important;
        border-radius: 6px !important;
        padding: 0.12rem 0.4rem !important;
        font-size: 0.88em !important;
    }}
    [data-testid="stMarkdownContainer"] pre,
    [data-testid="stCode"] pre {{
        background-color: var(--bg-code) !important;
        color: var(--text-code) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        padding: 0.85rem 1rem !important;
        overflow-x: auto !important;
    }}
    [data-testid="stMarkdownContainer"] pre code,
    [data-testid="stCode"] pre code {{
        background-color: transparent !important;
        color: var(--text-code) !important;
        border: none !important;
        padding: 0 !important;
    }}
    [data-testid="stMarkdownContainer"] blockquote {{
        background-color: var(--accent-soft) !important;
        border-left: 4px solid var(--accent) !important;
        border-radius: 0 10px 10px 0 !important;
        padding: 0.65rem 1rem !important;
        margin: 0.75rem 0 !important;
        color: var(--text-primary) !important;
    }}

    /* Checkboxes, Progress & Alerts in Light/Dark */
    [data-testid="stCheckbox"] label,
    [data-testid="stCheckbox"] p,
    [data-testid="stProgress"] p {{
        color: var(--text-primary) !important;
    }}
    [data-testid="stAlert"] {{
        background-color: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 12px !important;
    }}
    [data-testid="stAlert"] p {{
        color: var(--text-primary) !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# 3. HELPER FUNCTIONS
# ---------------------------------------------------------------------------
def toggle_theme() -> None:
    st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"


def format_plan_markdown(title: str, plan) -> str:
    lines = [
        f"# Study Plan: {title}",
        "",
        f"- **Total Topics:** {len(plan.topics)}",
        f"- **Hours per Topic:** {plan.hours_per_topic} h",
        f"- **Total Study Hours:** {plan.total_hours} h",
        "",
        "## Topics in Order",
    ]
    for idx, topic in enumerate(plan.topics, start=1):
        done = "x" if st.session_state.completed_topics.get(idx - 1, False) else " "
        lines.append(f"- [{done}] {idx}. {topic}")
    lines.extend(["", f"> **Coach's Tip:** {plan.tip}", ""])
    return "\n".join(lines)


def send_chat_prompt(prompt_text: str) -> None:
    """Append user prompt, stream assistant reply, and persist both to session state."""
    st.session_state.messages.append({"role": "user", "content": prompt_text})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(prompt_text)

    with st.chat_message("assistant", avatar="🎓"):
        reply = st.write_stream(
            stream_reply(prompt_text, thread_id=st.session_state.thread_id)
        )

    st.session_state.messages.append({"role": "assistant", "content": reply})


# ---------------------------------------------------------------------------
# 4. SIDEBAR (Control Center + Dark/Light Toggle + Stats)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f"""
        <div class="brand-card">
            <p class="brand-title">🎓 Student Helper</p>
            <p class="brand-sub">Interactive Agentic AI Teacher</p>
            <span class="model-pill">{html.escape(MODEL_NAME)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Dark / Light Mode Toggle Button
    toggle_label = "☀️ Switch to Light Mode" if st.session_state.theme == "dark" else "🌙 Switch to Dark Mode"
    if st.button(toggle_label, use_container_width=True):
        toggle_theme()
        st.rerun()

    st.divider()

    # Session Management
    st.session_state.thread_id = st.text_input(
        "Student ID (Memory Thread)",
        value=st.session_state.thread_id,
    )

    if st.button("🔄 New Chat (Clear Memory)", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = f"student-{uuid.uuid4().hex[:6]}"
        st.rerun()

    # Live Session Stats
    user_questions = sum(1 for m in st.session_state.messages if m["role"] == "user")
    st.markdown(
        f"""
        <div class="stat-grid">
            <div class="stat-box">
                <div class="stat-value">{user_questions}</div>
                <div class="stat-label">Questions</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">{st.session_state.plans_created}</div>
                <div class="stat-label">Study Plans</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("🧰 Built-in Tools & Capabilities", expanded=True):
        st.markdown(
            "- **Class Schedule** — Python & LangChain timings\n"
            "- **AI Glossary** — Simple one-line definitions\n"
            "- **Study Hours** — Instant study time estimates\n"
            "- **Practice Quizzes** — Quick beginner questions"
        )


# ---------------------------------------------------------------------------
# 5. MAIN WORKSPACE & TABS
# ---------------------------------------------------------------------------
chat_tab, plan_tab = st.tabs(["💬 Teacher Chat", "📅 Study Plan Builder"])


# ---------------------------------------------------------------------------
# TAB 1: CONVERSATIONAL TEACHER CHAT
# ---------------------------------------------------------------------------
with chat_tab:
    if not st.session_state.messages:
        st.markdown(
            """
            <div class="hero-box">
                <span class="hero-badge">✨ Live Streaming AI Teacher</span>
                <h1 class="hero-title">What are we learning today?</h1>
                <p class="hero-desc">
                    Ask about class schedules, AI terms, study hours, or practice quizzes —
                    or pick a quick starter below.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 2x2 Bento Grid of Clickable Starter Prompts
        starters = [
            ("📅 Class Schedule", "When is the Python class?"),
            ("📖 AI Glossary", "What is an agent?"),
            ("🧠 Quick Quiz", "Give me a quiz question on langchain"),
            ("⏱️ Study Hours", "Estimate hours for 5 topics at 1.5 hours each"),
        ]
        row1 = st.columns(2, gap="medium")
        row2 = st.columns(2, gap="medium")
        for col, (label, starter_prompt) in zip(row1 + row2, starters):
            with col:
                if st.button(
                    f"{label}\n\n{starter_prompt}",
                    key=f"starter_{label}",
                    use_container_width=True,
                ):
                    st.session_state.pending_prompt = starter_prompt
                    st.rerun()
    else:
        for msg in st.session_state.messages:
            avatar = "🧑‍🎓" if msg["role"] == "user" else "🎓"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])

    # Handle prompt triggered by clicking a Bento starter card
    if st.session_state.pending_prompt:
        queued = st.session_state.pending_prompt
        st.session_state.pending_prompt = None
        send_chat_prompt(queued)
        st.rerun()

    # Bottom chat input
    prompt = st.chat_input("Ask about class timings, AI terms, study hours, or a quiz...")
    if prompt:
        send_chat_prompt(prompt)


# ---------------------------------------------------------------------------
# TAB 2: TYPED STUDY PLAN BUILDER (KPI Strip + Interactive Roadmap)
# ---------------------------------------------------------------------------
with plan_tab:
    st.markdown(
        """
        <div class="hero-box">
            <span class="hero-badge">📐 Structured Study Roadmap</span>
            <h2 class="hero-title">Build Your Study Plan</h2>
            <p class="hero-desc">
                Generate an ordered, time-estimated study roadmap with a trackable checklist and downloadable notes.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Preset Quick-Fill Chips
    presets = [
        "Plan Python basics, 1 hour per topic",
        "Plan LangChain basics, 1.5 hours per topic",
        "Plan Agentic AI fundamentals, 1 hour per topic",
    ]
    st.caption("Quick presets:")
    preset_cols = st.columns(len(presets))
    for col, preset_text in zip(preset_cols, presets):
        with col:
            if st.button(preset_text, key=f"preset_{preset_text}", use_container_width=True):
                st.session_state.plan_input_text = preset_text
                st.rerun()

    with st.form("study_plan_form"):
        plan_request = st.text_input(
            "What do you want to study?",
            value=st.session_state.plan_input_text,
            placeholder="e.g., Plan LangChain basics, 1 hour per topic",
        )
        submitted = st.form_submit_button(
            "✨ Generate Study Plan",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        cleaned_req = plan_request.strip()
        if not cleaned_req:
            st.warning("Please enter a study goal first.")
        else:
            st.session_state.plan_input_text = cleaned_req
            with st.spinner("Designing your structured study plan..."):
                plan = make_study_plan(cleaned_req)
            st.session_state.latest_plan = plan
            st.session_state.latest_plan_title = cleaned_req
            st.session_state.completed_topics = {
                idx: False for idx in range(len(plan.topics))
            }
            st.session_state.plans_created += 1

    # Display Persistent Study Plan Dashboard
    if st.session_state.latest_plan is not None:
        plan = st.session_state.latest_plan
        total_topics = len(plan.topics)

        st.markdown("### 📊 Plan Overview")
        k1, k2, k3 = st.columns(3, gap="medium")
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Total Topics</div>
                    <div class="kpi-value kpi-accent">{total_topics}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Hours / Topic</div>
                    <div class="kpi-value">{plan.hours_per_topic} h</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Total Study Hours</div>
                    <div class="kpi-value kpi-mint">{plan.total_hours} h</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("### ✅ Interactive Topic Roadmap")
        done_count = 0
        for idx, topic in enumerate(plan.topics):
            checked = st.checkbox(
                f"**{idx + 1}.** {topic}  *({plan.hours_per_topic} h)*",
                value=st.session_state.completed_topics.get(idx, False),
                key=f"topic_check_{idx}_{st.session_state.plans_created}",
            )
            st.session_state.completed_topics[idx] = checked
            if checked:
                done_count += 1

        progress_ratio = (done_count / total_topics) if total_topics else 0.0
        st.progress(
            progress_ratio,
            text=f"Progress: {done_count} / {total_topics} topics completed ({int(progress_ratio * 100)}%)",
        )

        st.markdown(
            f"""
            <div class="tip-card">
                <strong>💡 Coach's Tip:</strong> {html.escape(plan.tip)}
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")
        md_content = format_plan_markdown(st.session_state.latest_plan_title, plan)
        st.download_button(
            "⬇️ Download Study Plan (.md)",
            data=md_content,
            file_name="study_plan.md",
            mime="text/markdown",
            use_container_width=True,
        )
