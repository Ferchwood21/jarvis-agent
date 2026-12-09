"""Un solo agente para conversación y herramientas."""

from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from app.agents.prompts import SYSTEM_PROMPT
from app.agents.select_llm import get_llm
from app.agents.tools import TOOLS


def build_agent(model):
    return create_agent(
        model=model,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=InMemorySaver(),
    )


agent = build_agent(get_llm())
