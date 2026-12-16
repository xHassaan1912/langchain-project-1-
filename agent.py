"""
Student Helper Agent (Beginner Single-File LangChain Project)
-------------------------------------------------------------
Features:
1. Four @tool functions: course_schedule, define_term, study_hours, quiz_question
2. Conversation memory with InMemorySaver + SummarizationMiddleware
3. Live streaming answers with chat_agent.stream()
4. Typed StudyPlan structured output using ToolStrategy(StudyPlan)
5. Easy model/provider switching via MODEL_NAME in .env
"""

# ---------------------------------------------------------------------------
# 1. IMPORTS & ENVIRONMENT SETUP
# ---------------------------------------------------------------------------
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain.tools import tool
from langchain_core.messages import AIMessageChunk
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field

# Loads GROQ_API_KEY (and optional MODEL_NAME / SUMMARY_MODEL) from .env
load_dotenv()

# Switch provider/model anytime by changing MODEL_NAME here or in .env
# Examples: "groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b", "openai:gpt-4o-mini"
MODEL_NAME = os.getenv("MODEL_NAME", "groq:openai/gpt-oss-120b")
SUMMARY_MODEL = os.getenv("SUMMARY_MODEL", "groq:openai/gpt-oss-20b")


# ---------------------------------------------------------------------------
# 2. SYSTEM PROMPT & SAMPLE DATA
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a friendly Agentic AI teacher.
Use the tools for timings, definitions, study hours, and quiz questions.
Keep answers short and simple for beginners."""

SCHEDULE = {
    "python": "Mon & Wed, 7-9 PM",
    "langchain": "Sat, 3-6 PM",
}

GLOSSARY = {
    "agent": "An LLM that uses tools in a loop",
    "tool": "A function the model can call",
}

QUIZZES = {
    "python": "Quiz (Python): What is the difference between a list and a tuple?",
    "langchain": "Quiz (LangChain): What decorator turns a normal Python function into an agent tool?",
    "agent": "Quiz (Agent): How is an AI agent different from a normal chatbot?",
    "tool": "Quiz (Tool): Why is the docstring important when writing a @tool function?",
}


# ---------------------------------------------------------------------------
# 3. TOOLS (@tool turns normal Python functions into tools the AI can call)
# ---------------------------------------------------------------------------
@tool
def course_schedule(course: str) -> str:
    """Get the class timing for a course, e.g. 'python' or 'langchain'."""
    return SCHEDULE.get(course.lower(), "Course not found")


@tool
def define_term(term: str) -> str:
    """Explain an AI term in one simple line, e.g. 'agent' or 'tool'."""
    return GLOSSARY.get(term.lower(), "Not in glossary")


@tool
def study_hours(topics: int, hours_per_topic: float) -> str:
    """Estimate total study hours for a plan."""
    return f"{topics * hours_per_topic} hours in total"


@tool
def quiz_question(topic: str) -> str:
    """Return a short beginner quiz question for a topic like 'python', 'langchain', 'agent', or 'tool'."""
    return QUIZZES.get(
        topic.lower(),
        f"Quiz ({topic}): Explain '{topic}' in your own words in one simple sentence.",
    )


TOOLS = [course_schedule, define_term, study_hours, quiz_question]


# ---------------------------------------------------------------------------
# 4. STRUCTURED OUTPUT SCHEMA (Level Up: Typed StudyPlan)
# ---------------------------------------------------------------------------
class StudyPlan(BaseModel):
    topics: list[str] = Field(description="Topics in order")
    hours_per_topic: float
    total_hours: float
    tip: str = Field(description="One motivating tip")


# ---------------------------------------------------------------------------
# 5. AGENTS & HELPER FUNCTIONS
# ---------------------------------------------------------------------------
# Agent A: Conversational agent WITH memory + automatic summarization
chat_agent = create_agent(
    model=MODEL_NAME,
    tools=TOOLS,
    system_prompt=SYSTEM_PROMPT,
    checkpointer=InMemorySaver(),
    middleware=[
        # Automatically summarizes older messages when chat grows beyond 10 messages
        SummarizationMiddleware(
            model=SUMMARY_MODEL,
            trigger=("messages", 10),
            keep=("messages", 4),
        )
    ],
)


def ask(text: str, thread_id: str = "student-1") -> str:
    """Stream the teacher's answer live token-by-token while remembering the chat."""
    config = {"configurable": {"thread_id": thread_id}}
    print("Teacher: ", end="", flush=True)

    full_reply = []
    for chunk, metadata in chat_agent.stream(
        {"messages": [{"role": "user", "content": text}]},
        config,
        stream_mode="messages",
    ):
        # Only print live text chunks coming from the main model node
        if metadata.get("langgraph_node") == "model" and isinstance(chunk, AIMessageChunk):
            piece = str(chunk.text)
            if piece:
                print(piece, end="", flush=True)
                full_reply.append(piece)

    print("\n")
    return "".join(full_reply)


# Agent B: Structured output agent (returns a typed StudyPlan object)
# ToolStrategy is used so structured output works cleanly alongside tools on Groq
planner_agent = create_agent(
    model=MODEL_NAME,
    tools=[study_hours],
    system_prompt="You create short study plans.",
    response_format=ToolStrategy(StudyPlan),
)


def make_study_plan(text: str) -> StudyPlan:
    """Generate a typed StudyPlan object using tools + structured output."""
    result = planner_agent.invoke(
        {"messages": [{"role": "user", "content": text}]}
    )
    return result["structured_response"]


# ---------------------------------------------------------------------------
# 6. INTERACTIVE RUNTIME CHAT
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Student Helper Agent ready!")
    print("Commands: ask anything | 'plan: <request>' for a StudyPlan | 'exit' to quit\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break

        if user_input.lower().startswith("plan:"):
            plan = make_study_plan(user_input[5:].strip())
            print(f"\nStudyPlan ({type(plan).__name__}):")
            print(f"  Topics          : {', '.join(plan.topics)}")
            print(f"  Hours per topic : {plan.hours_per_topic}")
            print(f"  Total hours     : {plan.total_hours}")
            print(f"  Tip             : {plan.tip}\n")
        else:
            ask(user_input)
