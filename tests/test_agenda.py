import os
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from googleapiclient.errors import HttpError
from httplib2 import Response
from langchain_core.messages import AIMessage, HumanMessage

with patch.dict(os.environ, {"LLM_PROVIDER": "ollama"}):
    from app.agents.graph import _JarvisRoute, jarvis_supervisor
    from app.main import app
    from app.services.chat_service import parse_agent_response

from app.services.google.calendar import calendar_summary


class AgendaTests(TestCase):
    def query(self, question, page):
        with (
            patch("app.agents.graph._llm") as model,
            patch("app.services.google.calendar.get_calendar_service") as calendar,
        ):
            list_events = calendar.return_value.events.return_value.list
            list_events.return_value.execute.return_value = page
            result = TestClient(app).post(
                "/chat/", params={"session_id": self.id()}, json={"message": question}
            )
            self.assertEqual(result.status_code, 200, result.text)
            model.with_structured_output.assert_not_called()
            list_events.assert_called_once()
            return result.json()["response"], list_events.call_args.kwargs

    def test_today_reads_calendar_for_one_local_day(self):
        text, args = self.query("que eventos tengo hoy?", {
            "items": [{"summary": "Día libre", "start": {"date": "2026-12-07"}}]
        })
        self.assertIn("Día libre", text)
        start = datetime.fromisoformat(args["timeMin"])
        self.assertIsNotNone(start.utcoffset())
        self.assertEqual((start.hour, start.minute, start.second), (0, 0, 0))
        self.assertEqual(datetime.fromisoformat(args["timeMax"]), start + timedelta(days=1))

    def test_overview_reports_empty_calendar(self):
        text, args = self.query("como va mi calendario?", {"items": []})
        self.assertIn("No hay eventos", text)
        self.assertEqual(args["calendarId"], "primary")

    def test_disabled_api_explains_how_to_enable_it(self):
        error = HttpError(
            Response({"status": "403"}),
            b'{"error":{"message":"disabled","errors":[{"reason":"accessNotConfigured"}]}}',
        )
        with patch("app.services.google.calendar.get_calendar_service", side_effect=error):
            text = calendar_summary(today=True)
        self.assertIn("Habilita Google Calendar API", text)
        self.assertNotIn("HttpError", text)

    def test_other_intents_still_use_the_supervisor(self):
        for question, route in (
            ("¿Qué eventos tengo hoy y cuál puedo cancelar?", "google_node"),
            ("Cambia mi cita del lunes al martes", "google_node"),
            ("¿Qué eventos tengo mañana?", "google_node"),
            ("¿Qué eventos hay hoy en mi ciudad?", "researcher_node"),
            ("Hola!", "general_node"),
        ):
            with self.subTest(question=question), patch("app.agents.graph._llm") as model:
                router = model.with_structured_output.return_value
                router.invoke.return_value = _JarvisRoute(next=route)
                result = jarvis_supervisor({"messages": [HumanMessage(content=question)]})
                self.assertEqual(result.goto, route)
                router.invoke.assert_called_once()

    def test_tool_syntax_and_echo_cannot_pass_as_final_answers(self):
        for message in (
            AIMessage(content="tool call: list_events"),
            AIMessage(content='{"name":"researcher","parameters":{"query":"eventos hoy"}}'),
            HumanMessage(content="¿Qué eventos tengo hoy?"),
        ):
            with self.subTest(message=message):
                self.assertIn("No pude", parse_agent_response(message))
        self.assertEqual(parse_agent_response(AIMessage(content="¡Hola!")), "¡Hola!")
