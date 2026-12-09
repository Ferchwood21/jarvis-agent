import os
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

with patch.dict(os.environ, {"LLM_PROVIDER": "ollama"}):
    from app.agents.graph import build_agent
    from app.agents.prompts import SYSTEM_PROMPT
    from app.agents.select_llm import get_llm
    from app.agents.tools import get_current_datetime
    from app.core.config import settings
    from app.main import app
    from app.services.chat_service import parse_agent_response


class ScriptedModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


class AgentTests(TestCase):
    def test_model_receives_system_and_conversation_roles(self):
        model = ScriptedModel(responses=[
            AIMessage(content="", tool_calls=[{
                "id": "clock", "name": "get_current_datetime", "args": {"timezone": "UTC"},
            }]),
            AIMessage(content="Consulté el reloj."),
        ])
        agent = build_agent(model)
        with patch.object(
            ScriptedModel, "_generate", autospec=True, side_effect=ScriptedModel._generate,
        ) as calls:
            agent.invoke(
                {"messages": [HumanMessage(content="¿Qué hora es en UTC?")]},
                config={"configurable": {"thread_id": "roles"}},
            )

        first, second = [call.args[1] for call in calls.call_args_list]
        self.assertEqual([type(m) for m in first], [SystemMessage, HumanMessage])
        self.assertEqual([type(m) for m in second], [SystemMessage, HumanMessage, AIMessage, ToolMessage])
        self.assertEqual(first[0].content, SYSTEM_PROMPT.content)
        self.assertEqual(second[0].content, SYSTEM_PROMPT.content)
        self.assertEqual(second[-1].tool_call_id, second[-2].tool_calls[0]["id"])

    def test_conversation_and_clock_share_one_session(self):
        model = ScriptedModel(responses=[
            AIMessage(content="¡Hola!"),
            AIMessage(content="", tool_calls=[{
                "id": "clock", "name": "get_current_datetime", "args": {"timezone": "Asia/Tokyo"},
            }]),
            AIMessage(content="Consulté la fecha en Tokio."),
            AIMessage(content="¡Hola de nuevo!"),
        ])
        agent = build_agent(model)
        with patch("app.services.chat_service.agent", agent), TestClient(app) as client:
            for session, question, answer in [
                ("uno", "Hola", "¡Hola!"),
                ("uno", "¿Qué fecha es hoy en Tokio?", "Consulté la fecha en Tokio."),
                ("dos", "Hola", "¡Hola de nuevo!"),
            ]:
                response = client.post("/chat/", params={"session_id": session},
                                       json={"message": question})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"session_id": session, "response": answer})
        messages = agent.get_state({"configurable": {"thread_id": "uno"}}).values["messages"]
        self.assertEqual([m.type for m in messages], ["human", "ai", "human", "ai", "tool", "ai"])
        clock = messages[-2]
        self.assertIsInstance(clock, ToolMessage)
        self.assertIn("Asia/Tokyo", clock.content)
        other = agent.get_state({"configurable": {"thread_id": "dos"}}).values["messages"]
        self.assertEqual([m.type for m in other], ["human", "ai"])

    def test_clock_uses_requested_timezone_and_reports_invalid_zone(self):
        instant = datetime(2026, 12, 8, 23, 30, tzinfo=ZoneInfo("UTC"))
        with patch("app.services.general.datetime") as clock:
            clock.now.side_effect = instant.astimezone
            self.assertIn("martes, 2026-12-08 17:30", get_current_datetime.invoke({}))
            self.assertIn("miércoles, 2026-12-09 08:30", get_current_datetime.invoke({"timezone": "Asia/Tokyo"}))
        self.assertIn("desconocida", get_current_datetime.invoke({"timezone": "No/Such_Zone"}))

    def test_tool_syntax_and_echo_cannot_pass_as_final_answers(self):
        for message in (
            AIMessage(content="tool call: list_events"),
            AIMessage(content='{"name":"list_events","parameters":{}}'),
            AIMessage(content='{"type":"function","name":"get_date_today",}'),
            HumanMessage(content="¿Qué eventos tengo hoy?"),
        ):
            with self.subTest(message=message):
                self.assertIn("No pude", parse_agent_response(message))

    def test_tool_calling_model_can_reply_without_external_actions(self):
        model = ScriptedModel(responses=[AIMessage(content="", tool_calls=[{
            "id": "reply", "name": "respond", "args": {"message": "De nada."},
        }])])
        with patch("app.services.chat_service.agent", build_agent(model)), TestClient(app) as client:
            response = client.post("/chat/", params={"session_id": "saludo"}, json={"message": "Gracias"})
        self.assertEqual(response.json()["response"], "De nada.")

    def test_chat_returns_calendar_summary_with_exact_event_title(self):
        model = ScriptedModel(responses=[AIMessage(content="", tool_calls=[{
            "id": "agenda", "name": "calendar_summary", "args": {"today": True},
        }])])
        with (
            patch("app.services.google.calendar.get_calendar_service") as calendar,
            patch("app.services.chat_service.agent", build_agent(model)),
            TestClient(app) as client,
        ):
            calendar.return_value.events.return_value.list.return_value.execute.return_value = {
                "items": [{"summary": "Revisión de Jarvis", "start": {"date": "2026-12-08"}}]
            }
            response = client.post("/chat/", params={"session_id": "agenda"},
                                   json={"message": "¿Qué eventos tengo hoy?"})
        self.assertIn("2026-12-08 (todo el día) · Revisión de Jarvis", response.json()["response"])

    def test_openai_temperature_depends_on_model(self):
        with patch.multiple(settings, LLM_PROVIDER="openai", OPENAI_API_KEY="testing",
                            TEMPERATURE=0.7):
            with patch.object(settings, "OPENAI_MODEL", "gpt-6-luna"):
                luna = get_llm()
                self.assertIsNone(luna.temperature)
                self.assertTrue(luna.use_responses_api)
            with patch.object(settings, "OPENAI_MODEL", "gpt-4o-mini"):
                self.assertEqual(get_llm().temperature, 0.7)
