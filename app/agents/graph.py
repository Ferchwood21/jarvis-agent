"""Grafo principal — Jarvis supervisor multi-agente."""

from functools import partial
import re
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command
from pydantic import BaseModel

from app.agents.memory import checkpointer
from app.agents.select_llm import get_llm
from app.agents.tools import general_tools
from app.agents.agent_google.graph import google_subgraph
from app.agents.agent_researcher.graph import researcher_subgraph
from app.services.google.calendar import calendar_summary

# ── General Node ──────────────────────────────────────────────────────────────

_GENERAL_SYSTEM = SystemMessage(
    content=(
        "Te llamas Jarvis, eres un asistente de inteligencia artificial diseñado "
        "para ayudar a los usuarios con una variedad de tareas generales.\n\n"
        "Herramientas disponibles:\n"
        "- get_current_datetime: Obtener la fecha y hora actuales de una zona horaria.\n"
        "Directrices:\n"
        "- Cuando necesites saber la fecha u hora actual, usa SIEMPRE get_current_datetime.\n"
        "- Responde siempre en el idioma del usuario.\n"
        "- Sé conciso pero amable."
    )
)


def _build_general_prompt(state: dict) -> list:
    return [_GENERAL_SYSTEM] + state.get("messages", [])


_general_react_agent = create_react_agent(
    model=get_llm(),
    tools=general_tools,
    prompt=_build_general_prompt,
)


def general_node(state: MessagesState) -> dict:
    """Maneja conversación general y consultas de fecha y hora."""
    result = _general_react_agent.invoke({"messages": state["messages"]})
    return {"messages": [result["messages"][-1]]}


# ── Jarvis Supervisor ─────────────────────────────────────────────────────────

_JARVIS_ROUTING_SYSTEM = SystemMessage(
    content=(
        "Clasifica el último mensaje del usuario según su intención. "
        "Usa el historial solo para resolver referencias. Elige una ruta:\n"
        "general_node: saludos («hola»), conversación general o consultar la hora.\n"
        "google_node: agenda personal, citas, eventos propios y operaciones de Calendar, Gmail, "
        "Tasks, Drive o Docs. Incluye «eventos del próximo mes» y «cambia mi cita».\n"
        "researcher_node: búsquedas públicas, eventos públicos, investigación y reportes."
    )
)

_JarvisNext = Literal["google_node", "researcher_node", "general_node"]

# Solo lecturas completas sin filtros adicionales. Las demás peticiones siguen el grafo habitual.
_AGENDA_QUESTION = re.compile(
    r"(?:qu[ée] (?:eventos|citas|reuniones) tengo|qu[ée] tengo(?= hoy| en )|"
    r"c[oó]mo (?:va|est[áa]) mi (?:agenda|calendario))"
    r"(?: hoy)?(?: en (?:mi agenda|mi calendario|google calendar))?(?: hoy)?"
)


class _JarvisRoute(BaseModel):
    next: _JarvisNext


_llm = get_llm(temperature=0)


def jarvis_supervisor(state: MessagesState) -> Command[Literal[
    "agenda_hoy", "agenda_proxima", "google_node", "researcher_node", "general_node"
]]:
    """Selecciona la operación correspondiente al último turno."""
    latest = state["messages"][-1]
    if isinstance(latest, HumanMessage) and isinstance(latest.content, str):
        question = " ".join(latest.content.casefold().split()).strip("¿?¡!. ")
        if _AGENDA_QUESTION.fullmatch(question):
            return Command(goto="agenda_hoy" if "hoy" in question.split() else "agenda_proxima")
    messages = [_JARVIS_ROUTING_SYSTEM] + state["messages"]
    response = _llm.with_structured_output(_JarvisRoute).invoke(messages)
    return Command(goto=response.next)


def agenda_node(state: MessagesState, *, today: bool) -> dict:
    return {"messages": [AIMessage(content=calendar_summary(today=today))]}


# ── Build main graph ──────────────────────────────────────────────────────────

_builder = StateGraph(MessagesState)

_builder.add_node("jarvis_supervisor", jarvis_supervisor)
_builder.add_node("agenda_hoy", partial(agenda_node, today=True))
_builder.add_node("agenda_proxima", partial(agenda_node, today=False))
_builder.add_node("google_node", google_subgraph)
_builder.add_node("researcher_node", researcher_subgraph)
_builder.add_node("general_node", general_node)

_builder.add_edge(START, "jarvis_supervisor")
_builder.add_edge("agenda_hoy", END)
_builder.add_edge("agenda_proxima", END)
_builder.add_edge("google_node", END)
_builder.add_edge("researcher_node", END)
_builder.add_edge("general_node", END)

agent = _builder.compile(checkpointer=checkpointer)
