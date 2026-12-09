from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from googleapiclient.errors import HttpError
from httplib2 import Response

from app.agents.tools import TOOLS
from app.services.google.calendar import calendar_summary


class AgendaTests(TestCase):
    def query(self, today, page):
        summary = next(tool for tool in TOOLS if tool.name == "calendar_summary")
        with patch("app.services.google.calendar.get_calendar_service") as calendar:
            list_events = calendar.return_value.events.return_value.list
            list_events.return_value.execute.return_value = page
            text = summary.invoke({"today": today})
            list_events.assert_called_once()
            return text, list_events.call_args.kwargs

    def test_today_reads_calendar_for_one_local_day(self):
        text, args = self.query(True, {
            "items": [{"summary": "Día libre", "start": {"date": "2026-12-07"}}]
        })
        self.assertIn("Día libre", text)
        start = datetime.fromisoformat(args["timeMin"])
        self.assertIsNotNone(start.utcoffset())
        self.assertEqual((start.hour, start.minute, start.second), (0, 0, 0))
        self.assertEqual(datetime.fromisoformat(args["timeMax"]), start + timedelta(days=1))

    def test_overview_reports_empty_calendar(self):
        text, args = self.query(False, {"items": []})
        self.assertIn("No hay eventos", text)
        self.assertEqual(args["calendarId"], "primary")
        self.assertEqual(datetime.fromisoformat(args["timeMax"]) -
                         datetime.fromisoformat(args["timeMin"]), timedelta(days=7))

    def test_disabled_api_explains_how_to_enable_it(self):
        error = HttpError(
            Response({"status": "403"}),
            b'{"error":{"message":"disabled","errors":[{"reason":"accessNotConfigured"}]}}',
        )
        with patch("app.services.google.calendar.get_calendar_service", side_effect=error):
            text = calendar_summary(today=True)
        self.assertIn("Habilita Google Calendar API", text)
        self.assertNotIn("HttpError", text)
