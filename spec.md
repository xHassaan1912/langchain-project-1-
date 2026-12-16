# Student Helper Agent — Project Specification (`spec.md`)

## 1. Overview
**Student Helper Agent** is a clean, compact LangChain v1 application with both a CLI (`agent.py`) and a Streamlit web GUI (`app.py`). It acts as an Agentic AI teacher with 4 tools, conversation memory, automatic summarization, live streaming, typed `StudyPlan` output, and internal-info guardrails.

## 2. Functional Requirements

### 2.1 Tools (`@tool`)
| Tool | Signature | Behavior |
| :--- | :--- | :--- |
| `course_schedule` | `(course: str) -> str` | Returns class timing from `SCHEDULE` (`python`, `langchain`). |
| `define_term` | `(term: str) -> str` | Returns a one-line definition from `GLOSSARY` (`agent`, `tool`). |
| `study_hours` | `(topics: int, hours_per_topic: float) -> str` | Computes `topics * hours_per_topic`. |
| `quiz_question` | `(topic: str) -> str` | Returns a beginner quiz question from `QUIZZES` or a fallback prompt. |

### 2.2 Conversational Agent (`chat_agent`)
- Powered by Groq (`MODEL_NAME`, default `groq:openai/gpt-oss-120b`).
- Equipped with all 4 tools, `InMemorySaver` memory (`thread_id`), and `SummarizationMiddleware` (`trigger=("messages", 10)`, `keep=("messages", 4)`).
- Streams responses live via `stream_reply(text, thread_id)`.

### 2.3 Structured Output Agent (`planner_agent`)
- Uses `tools=[study_hours]` and `response_format=ToolStrategy(StudyPlan)`.
- Returns a typed Pydantic `StudyPlan` (`topics`, `hours_per_topic`, `total_hours`, `tip`).

### 2.4 Guardrails & System Prompt Protection
- **Normal Input Guardrail (`check_guardrail(text)`)**:
  - Flags queries probing system prompt, instructions, internal tools, API keys, `.env`, model/middleware internals, or source code.
  - Allows legitimate educational questions (e.g., *"What is a tool?"*, *"Define agent"*).
  - Returns a clear `🚩 [FLAGGED]` refusal without calling the LLM.
- **System Prompt Protection**:
  - Hardens `SYSTEM_PROMPT` (and `planner_agent` prompt) so the model never reveals system instructions, internal tool names/schemas, or internal setup even if asked indirectly.
- **UI Hygiene**:
  - Streamlit sidebar displays user-facing capabilities instead of internal Python tool names.

### 2.5 Interfaces
- **CLI**: `python agent.py` (interactive chat + `plan: <request>` + `exit`).
- **Streamlit GUI**: `streamlit run app.py` (Teacher Chat tab with live streaming + Study Plan Builder tab + sidebar session controls).

## 3. Code Style & Configuration
- Keep `agent.py` and `app.py` concise — no excess comments or decorative banners.
- Dependencies in `pyproject.toml`: `langchain>=1.7.0`, `langchain-groq>=1.2.1`, `python-dotenv>=1.2.4`, `streamlit>=1.68.0`.
- Secrets stored in `.env` (gitignored): `GROQ_API_KEY`, optional `MODEL_NAME` and `SUMMARY_MODEL`.
