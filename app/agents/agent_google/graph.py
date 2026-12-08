"""Subgrafo Google — supervisor que orquesta los nodos de servicios Google."""

from typing import Literal

from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.agents.select_llm import get_llm
from app.agents.agent_google.nodes.calendar_node import calendar_node
from app.agents.agent_google.nodes.docs_node import docs_node
from app.agents.agent_google.nodes.drive_node import drive_node
from app.agents.agent_google.nodes.gmail_node import gmail_node
from app.agents.agent_google.nodes.tasks_node import tasks_node

# ── Google Supervisor ──────────────────────────────────────────────────────────

_GOOGLE_MEMBERS = ["gmail_node", "calendar_node", "tasks_node", "drive_node", "docs_node"]

_GoogleMember = Literal["gmail_node", "calendar_node", "tasks_node", "drive_node", "docs_node"]


class _GooglePlan(BaseModel):
    services: list[_GoogleMember] = Field(min_length=1)


class _GoogleState(MessagesState):
    remaining: list[_GoogleMember]


_ROUTING_SYSTEM = SystemMessage(content=(
    "Elige los servicios necesarios para la última petición del usuario, en orden de ejecución. "
    "Incluye cada servicio una sola vez. Usa el historial para entender referencias, "
    "sin volver a ejecutar acciones de turnos anteriores. "
    "calendar_node gestiona citas, agenda y eventos; tasks_node gestiona tareas pendientes; "
    "gmail_node gestiona correos; drive_node gestiona archivos; docs_node edita documentos."
))
_llm = get_llm()


def _dispatch(services: list[_GoogleMember]) -> Command:
    if not services:
        return Command(goto=END)
    first, *remaining = services
    return Command(goto=first, update={"remaining": remaining})


def google_supervisor(state: _GoogleState) -> Command[Literal[*_GOOGLE_MEMBERS]]:
    messages = [_ROUTING_SYSTEM, *state["messages"]]
    plan = _llm.with_structured_output(_GooglePlan).invoke(messages)
    return _dispatch(list(dict.fromkeys(plan.services)))


def next_service(state: _GoogleState) -> Command[Literal[*_GOOGLE_MEMBERS, "__end__"]]:
    return _dispatch(state["remaining"])


# ── Build subgraph ─────────────────────────────────────────────────────────────

_builder = StateGraph(_GoogleState, input_schema=MessagesState, output_schema=MessagesState)

_builder.add_node("google_supervisor", google_supervisor)
_builder.add_node("next_service", next_service)
_builder.add_node("gmail_node", gmail_node)
_builder.add_node("calendar_node", calendar_node)
_builder.add_node("tasks_node", tasks_node)
_builder.add_node("drive_node", drive_node)
_builder.add_node("docs_node", docs_node)

_builder.add_edge(START, "google_supervisor")

for _member in _GOOGLE_MEMBERS:
    _builder.add_edge(_member, "next_service")

google_subgraph = _builder.compile()
