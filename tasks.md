# Task Checklist (`tasks.md`)

## Completed Tasks
- [x] Fix `.env` loading with `load_dotenv()` and ignore `.env` in `.gitignore`
- [x] Switch provider to Groq (`langchain-groq`) with configurable `MODEL_NAME` and `SUMMARY_MODEL`
- [x] Implement 4 `@tool` functions: `course_schedule`, `define_term`, `study_hours`, `quiz_question`
- [x] Add `InMemorySaver` memory and `SummarizationMiddleware`
- [x] Stream live responses via `stream_reply()` and `chat_agent.stream()`
- [x] Implement Level-Up `StudyPlan` structured output with `ToolStrategy(StudyPlan)`
- [x] Build interactive CLI (`agent.py`) and Streamlit Web GUI (`app.py`)
- [x] Add `streamlit>=1.68.0` to `pyproject.toml`
- [x] Update `spec.md`, `agent.md`, `plan.md`, and `tasks.md` with cleanup + guardrail plan
- [x] Remove excess comments/banners from `agent.py` and `app.py` to keep code concise
- [x] Add simple `check_guardrail(text)` function to flag system/instruction/tool/internal probes
- [x] Add system prompt protection rules to `SYSTEM_PROMPT` and `PLANNER_PROMPT`
- [x] Show `🚩 [FLAGGED]` warnings in CLI (`agent.py`) and Streamlit (`app.py`) and hide internal tool names from sidebar
- [x] Verify syntax (`py_compile`) and local guardrail test cases (no LLM calls)
  