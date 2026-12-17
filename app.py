"""Student Helper Agent — Streamlit web interface.

Run with:
    uv run streamlit run app.py
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import streamlit as st

# Sync Streamlit Cloud secrets into environment variables before importing agent
try:
    for _secret_key in ("GROQ_API_KEY", "MODEL_NAME", "SUMMARY_MODEL"):
        if _secret_key in st.secrets and not os.getenv(_secret_key):
            os.environ[_secret_key] = str(st.secrets[_secret_key])
except Exception:
    pass

from agent import MODEL_NAME, make_study_plan, stream_reply

# ---------------------------------------------------------------------------
# 1. PAGE CONFIG & API KEY CHECK
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Student helper agent",
    page_icon=":material/school:",
    layout="centered",
    initial_sidebar_state="expanded",
)

if not os.getenv("GROQ_API_KEY"):
    st.error(
        "Add `GROQ_API_KEY` to `.env` locally, or in Streamlit Cloud under "
        "**Manage app -> Settings -> Secrets**:\n\n"
        '```toml\nGROQ_API_KEY = "gsk_your_key_here"\n```',
        title="Missing GROQ_API_KEY",
        icon=":material/key:",
    )
    st.stop()


# ---------------------------------------------------------------------------
# 2. CONSTANTS & SESSION STATE INITIALIZATION
# ---------------------------------------------------------------------------
CURSOR = ":primary[▍]"
Message = dict[str, Any]

STARTER_SUGGESTIONS: dict[str, str] = {
    ":blue[:material/schedule:] Python class timings": "When is the Python class?",
    ":violet[:material/menu_book:] What is an agent?": "What is an agent?",
    ":green[:material/quiz:] LangChain quiz": "Give me a quiz question on langchain",
    ":orange[:material/timer:] Estimate study hours": "Estimate hours for 5 topics at 1.5 hours each",
}

PLAN_PRESETS: dict[str, str] = {
    ":blue[:material/code:] Python basics (1h)": "Plan Python basics, 1 hour per topic",
    ":violet[:material/hub:] LangChain basics (1.5h)": "Plan LangChain basics, 1.5 hours per topic",
    ":green[:material/smart_toy:] Agentic AI (1h)": "Plan Agentic AI fundamentals, 1 hour per topic",
}


def new_id() -> str:
    return uuid.uuid4().hex[:8]


st.session_state.setdefault("messages", [])
st.session_state.setdefault("thread_id", "student-1")
st.session_state.setdefault("chat_nonce", new_id())
st.session_state.setdefault("workspace", "Teacher chat")
st.session_state.setdefault("plans_created", 0)
st.session_state.setdefault("latest_plan", None)
st.session_state.setdefault("latest_plan_title", "")
st.session_state.setdefault("study_plan_goal_input", "")
st.session_state.setdefault("completed_topics", {})


# ---------------------------------------------------------------------------
# 3. HELPER FUNCTIONS & CALLBACKS
# ---------------------------------------------------------------------------
def reset_chat() -> None:
    st.session_state.messages = []
    st.session_state.thread_id = f"student-{new_id()[:6]}"
    st.session_state.chat_nonce = new_id()


def request_retry() -> None:
    st.session_state.retry_last = True


def apply_plan_preset() -> None:
    picked = st.session_state.get("plan_preset_pills")
    if picked in PLAN_PRESETS:
        st.session_state["study_plan_goal_input"] = PLAN_PRESETS[picked]


def thank_for_feedback(message_id: str) -> None:
    if st.session_state.get(f"feedback_{message_id}") is not None:
        st.toast("Thanks for your feedback!", icon=":material/thumb_up:")


def format_chat_markdown(history: list[Message]) -> str:
    return "\n\n".join(
        f"**You:** {m['content']}"
        if m["role"] == "user"
        else f"**Teacher:** {m['content']}"
        for m in history
    )


def format_plan_markdown(title: str, plan: Any) -> str:
    lines = [
        f"# Study plan: {title}",
        "",
        f"- **Total topics:** {len(plan.topics)}",
        f"- **Hours per topic:** {plan.hours_per_topic} h",
        f"- **Total study hours:** {plan.total_hours} h",
        "",
        "## Topics in order",
    ]
    for idx, topic in enumerate(plan.topics, start=1):
        done = "x" if st.session_state.completed_topics.get(idx - 1, False) else " "
        lines.append(f"- [{done}] {idx}. {topic}")
    lines.extend(["", f"> **Coach's tip:** {plan.tip}", ""])
    return "\n".join(lines)


def format_api_error(exc: Exception) -> str:
    err_text = str(exc)
    if "404" in err_text or "model_not_found" in err_text.lower():
        active_model = os.getenv("MODEL_NAME", MODEL_NAME)
        return (
            f"The model `{active_model}` returned a **404 Not Found** error. "
            "Check `MODEL_NAME` and `SUMMARY_MODEL` in `.env` or Streamlit Cloud "
            "**Settings -> Secrets** (default: `groq:openai/gpt-oss-120b`).\n\n"
            f"Details: `{err_text}`"
        )
    if "401" in err_text or "api_key" in err_text.lower():
        return (
            "Authentication failed. Verify your `GROQ_API_KEY` in `.env` or "
            "Streamlit Cloud **Settings -> Secrets**.\n\n"
            f"Details: `{err_text}`"
        )
    return err_text


# ---------------------------------------------------------------------------
# 4. SIDEBAR (Session controls, stats, capabilities & appearance hint)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.subheader("Student helper", icon=":material/school:", anchor=False)
    active_model = os.getenv("MODEL_NAME", MODEL_NAME)
    st.badge(active_model, icon=":material/smart_toy:", color="violet")

    st.button(
        "New chat",
        icon=":material/edit_square:",
        width="stretch",
        key="new_chat_btn",
        on_click=reset_chat,
    )

    st.text_input(
        "Student ID (memory thread)",
        key="thread_id",
        help="Changing the student ID switches conversation memory to another thread.",
    )

    user_questions = sum(1 for m in st.session_state.messages if m["role"] == "user")
    stat_left, stat_right = st.columns(2)
    stat_left.metric("Questions", user_questions, border=True, height="stretch")
    stat_right.metric(
        "Plans", st.session_state.plans_created, border=True, height="stretch"
    )

    with st.expander("Capabilities", icon=":material/build:", expanded=False):
        st.markdown(
            "- **Class schedule** — Python and LangChain timings\n"
            "- **AI glossary** — Beginner-friendly definitions\n"
            "- **Study hours** — Total study time estimates\n"
            "- **Practice quizzes** — Quick review questions"
        )

    st.caption(
        "Switch between Light and Dark mode anytime from the top-right "
        "**⋮ -> Settings -> Choose app theme** menu."
    )


# ---------------------------------------------------------------------------
# 5. TOP WORKSPACE SWITCHER (Keeps st.chat_input top-level & cleanly pinned)
# ---------------------------------------------------------------------------
workspace = st.segmented_control(
    "Workspace",
    options=["Teacher chat", "Study plan builder"],
    default="Teacher chat",
    label_visibility="collapsed",
    key="workspace_selector",
    width="stretch",
)
if workspace is None:
    workspace = "Teacher chat"


# ---------------------------------------------------------------------------
# VIEW 1: CONVERSATIONAL TEACHER CHAT
# ---------------------------------------------------------------------------
if workspace == "Teacher chat":
    history: list[Message] = st.session_state.messages
    latest = history[-1] if history else None

    # Top-level chat input pins cleanly to the bottom of the screen
    submission = st.chat_input(
        "Ask about class timings, AI terms, study hours, or a quiz...",
        submit_mode="stop",
        key="teacher_chat_input",
    )

    retrying = (
        bool(st.session_state.pop("retry_last", False))
        and latest is not None
        and latest["role"] == "user"
    )
    prompt: str | None = submission or (
        latest["content"] if retrying and latest else None
    )

    # Read starter suggestion BEFORE rendering so picking one hides the start screen immediately
    suggestion_key = f"starter_pills_{st.session_state.chat_nonce}"
    if prompt is None and not history:
        picked = st.session_state.get(suggestion_key)
        if picked in STARTER_SUGGESTIONS:
            prompt = STARTER_SUGGESTIONS[picked]

    # Start screen (shown only while history is empty and no prompt is running)
    if not history and prompt is None:
        st.space("medium")
        with st.container(horizontal_alignment="center", gap="small"):
            st.title(
                "What are we learning today?",
                anchor=False,
                text_alignment="center",
            )
            st.markdown(
                ":gray[Ask about class schedules, AI terms, study hours, or "
                "practice quizzes — or pick a starter below.]",
                text_alignment="center",
            )
            st.space("small")
            st.pills(
                "Try asking",
                options=list(STARTER_SUGGESTIONS),
                label_visibility="collapsed",
                key=suggestion_key,
            )

    # Existing chat history
    elif history:
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
        ):
            st.caption(f"Thread: `{st.session_state.thread_id}`")
            st.download_button(
                "",
                data=format_chat_markdown(history),
                file_name="teacher_chat.md",
                mime="text/markdown",
                icon=":material/download:",
                type="tertiary",
                on_click="ignore",
                help="Download conversation as Markdown",
            )

        for msg in history:
            avatar = ":material/person:" if msg["role"] == "user" else ":material/school:"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    st.feedback(
                        "thumbs",
                        key=f"feedback_{msg['id']}",
                        persist_state="session",
                        on_change=thank_for_feedback,
                        args=(msg["id"],),
                    )

        # Recover cleanly if the previous run was stopped or failed before replying
        if history[-1]["role"] == "user" and prompt is None:
            with st.chat_message("assistant", avatar=":material/school:"):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.caption("This response did not complete.")
                    st.button(
                        "Try again",
                        icon=":material/refresh:",
                        type="tertiary",
                        key="retry_last_btn",
                        on_click=request_retry,
                    )

    # Run agent & stream answer for typed input, clicked starter pill, or retry
    if prompt is not None:
        if not retrying:
            history.append({"id": new_id(), "role": "user", "content": prompt})
            with st.chat_message("user", avatar=":material/person:"):
                st.markdown(prompt)

        with st.chat_message("assistant", avatar=":material/school:"):
            try:
                reply = str(
                    st.write_stream(
                        stream_reply(prompt, thread_id=st.session_state.thread_id),
                        cursor=CURSOR,
                    )
                )
            except Exception as exc:
                st.error(
                    format_api_error(exc),
                    title="Could not get a reply from the teacher",
                    icon=":material/error:",
                )
            else:
                history.append(
                    {
                        "id": new_id(),
                        "role": "assistant",
                        "content": reply,
                    }
                )
                st.rerun()


# ---------------------------------------------------------------------------
# VIEW 2: STRUCTURED STUDY PLAN BUILDER
# ---------------------------------------------------------------------------
else:
    st.title("Build your study plan", icon=":material/calendar_month:", anchor=False)
    st.caption(
        "Generate an ordered, time-estimated study roadmap with a progress checklist "
        "and downloadable Markdown notes."
    )

    st.pills(
        "Quick presets",
        options=list(PLAN_PRESETS),
        key="plan_preset_pills",
        on_change=apply_plan_preset,
    )

    with st.form("study_plan_form"):
        plan_request = st.text_input(
            "What do you want to study?",
            placeholder="e.g., Plan LangChain basics, 1 hour per topic",
            key="study_plan_goal_input",
        )
        submitted = st.form_submit_button(
            "Generate study plan",
            icon=":material/auto_awesome:",
            type="primary",
            width="stretch",
        )

    if submitted:
        cleaned_req = plan_request.strip()
        if not cleaned_req:
            st.warning(
                "Please enter a study goal before generating a plan.",
                title="Empty study goal",
                icon=":material/warning:",
            )
        else:
            try:
                with st.spinner("Designing your structured study plan..."):
                    plan = make_study_plan(cleaned_req)
            except ValueError as err:
                st.warning(
                    str(err),
                    title="Request blocked by guardrail",
                    icon=":material/shield:",
                )
            except Exception as exc:
                st.error(
                    format_api_error(exc),
                    title="Could not generate study plan",
                    icon=":material/error:",
                )
            else:
                st.session_state.latest_plan = plan
                st.session_state.latest_plan_title = cleaned_req
                st.session_state.completed_topics = {
                    idx: False for idx in range(len(plan.topics))
                }
                st.session_state.plans_created += 1

    # Display persistent study plan dashboard
    if st.session_state.latest_plan is not None:
        plan = st.session_state.latest_plan
        total_topics = len(plan.topics)

        st.subheader("Plan overview", icon=":material/analytics:", anchor=False)
        k1, k2, k3 = st.columns(3)
        k1.metric("Total topics", total_topics, border=True, height="stretch")
        k2.metric(
            "Hours per topic", f"{plan.hours_per_topic} h", border=True, height="stretch"
        )
        k3.metric(
            "Total study hours", f"{plan.total_hours} h", border=True, height="stretch"
        )

        st.subheader("Interactive topic roadmap", icon=":material/checklist:", anchor=False)
        done_count = 0
        with st.container(border=True, gap="small"):
            for idx, topic in enumerate(plan.topics):
                checked = st.checkbox(
                    f"**{idx + 1}.** {topic} *({plan.hours_per_topic} h)*",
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

        st.info(plan.tip, title="Coach's tip", icon=":material/lightbulb:")

        md_content = format_plan_markdown(st.session_state.latest_plan_title, plan)
        st.download_button(
            "Download study plan (.md)",
            data=md_content,
            file_name="study_plan.md",
            mime="text/markdown",
            icon=":material/download:",
            width="stretch",
            on_click="ignore",
        )
