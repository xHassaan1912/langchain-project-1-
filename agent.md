# Agent Guide & Guardrails (`agent.md`)

## Agents in This Project

### 1. `chat_agent` (Teacher Chat)
- **Model**: `MODEL_NAME` (`groq:openai/gpt-oss-120b`)
- **Tools**: `course_schedule`, `define_term`, `study_hours`, `quiz_question`
- **Memory**: `InMemorySaver` keyed by `thread_id`
- **Middleware**: `SummarizationMiddleware` (`SUMMARY_MODEL`, `trigger=("messages", 10)`, `keep=("messages", 4)`)
- **Streaming**: `stream_reply(text, thread_id)` yields live `AIMessageChunk` text tokens.

### 2. `planner_agent` (Study Plan Builder)
- **Model**: `MODEL_NAME` (`groq:openai/gpt-oss-120b`)
- **Tools**: `study_hours`
- **Structured Output**: `ToolStrategy(StudyPlan)` (required on Groq alongside tools)

## Guardrail & Protection Rules
1. **Input Guardrail (`check_guardrail(text)`)**:
   - Checks user input before invoking `chat_agent` or `planner_agent`.
   - Flags probes about:
     - System prompt / instructions / jailbreak attempts
     - Internal tools / tool schemas / internal function names
     - API keys / `.env` / model internals / middleware / source code
   - Leaves normal student learning questions (like *"What is a tool?"*) unblocked.
2. **System Prompt Protection**:
   - Both `SYSTEM_PROMPT` and `planner_agent`'s prompt explicitly forbid disclosing internal instructions, tools, or configuration, replying with `🚩 [FLAGGED]` if probed indirectly.

## Coding Conventions
- Keep code short, clean, and beginner-friendly (avoid excess comments).
- Load `.env` once at startup via `load_dotenv()`.
- Never commit `.env` or real API keys.
