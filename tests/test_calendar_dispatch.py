import os
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, HumanMessage

with patch.dict(os.environ, {"LLM_PROVIDER": "ollama"}):
    from app.agents.agent_google.graph import _GooglePlan, google_supervisor, next_service
    from app.agents.agent_google.nodes.calendar_node import _build_prompt
    from app.agents.select_llm import get_llm
    from app.core.config import settings


class CalendarDispatchTests(TestCase):
    def test_dispatches_each_requested_service_once(self):
        messages = [AIMessage(content="Eventos de esta semana…"),
                    HumanMessage(content="Agenda una cita mañana de 8 a 17")]
        with patch("app.agents.agent_google.graph._llm") as model:
            router = model.with_structured_output.return_value
            router.invoke.return_value = _GooglePlan(services=["calendar_node", "calendar_node", "gmail_node"])
            first = google_supervisor({"messages": messages})
            self.assertEqual(first.goto, "calendar_node")
            second = next_service(first.update)
            self.assertEqual(second.goto, "gmail_node")
            self.assertEqual(next_service(second.update).goto, "__end__")
            router.invoke.assert_called_once()

    def test_calendar_knows_the_local_date_for_relative_requests(self):
        prompt = _build_prompt({"messages": [HumanMessage(content="agenda para mañana")]})
        today = datetime.now(ZoneInfo("America/Mexico_City")).date()
        self.assertIn(today.isoformat(), prompt[0].content)
        self.assertIn("America/Mexico_City", prompt[0].content)

    def test_openai_temperature_depends_on_model(self):
        with patch.multiple(settings, LLM_PROVIDER="openai", OPENAI_API_KEY="testing",
                            TEMPERATURE=0.7):
            with patch.object(settings, "OPENAI_MODEL", "gpt-6-luna"):
                luna = get_llm()
                self.assertIsNone(luna.temperature)
                self.assertTrue(luna.use_responses_api)
            with patch.object(settings, "OPENAI_MODEL", "gpt-4o-mini"):
                self.assertEqual(get_llm().temperature, 0.7)
