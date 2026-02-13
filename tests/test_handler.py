"""Handler tests with mocked SMS."""

import datetime
import os
from unittest.mock import patch, MagicMock

from handler import handler

MOCK_RECIPIENTS = "+15551234567,+15559876543"


def _make_config(enabled=True, reminders=None, max_daily_sends=20):
    if reminders is None:
        reminders = [
            {
                "name": "recycling",
                "enabled": True,
                "message": "Take out recycling!",
                "schedule": {
                    "type": "biweekly",
                    "day": "Tuesday",
                    "reference_date": "2026-02-03",
                    "send_offset_days": -1,
                },
            }
        ]
    return {
        "enabled": enabled,
        "defaults": {
            "timezone": "America/Los_Angeles",
            "max_daily_sends": max_daily_sends,
        },
        "reminders": reminders,
    }


@patch.dict(os.environ, {"RECIPIENTS": MOCK_RECIPIENTS})
@patch("handler.send")
@patch("handler._load_config")
@patch("handler._today")
class TestHandler:
    def test_sends_on_matching_day(self, mock_today, mock_config, mock_send):
        mock_today.return_value = datetime.date(2026, 2, 2)  # Monday before recycling
        mock_config.return_value = _make_config()
        mock_send.return_value = "SM123"

        result = handler({}, None)

        assert result["sent"] == 2
        assert not result["cap_reached"]
        assert mock_send.call_count == 2
        mock_send.assert_any_call(to="+15551234567", body="Take out recycling!")
        mock_send.assert_any_call(to="+15559876543", body="Take out recycling!")

    def test_skips_on_non_matching_day(self, mock_today, mock_config, mock_send):
        mock_today.return_value = datetime.date(2026, 2, 3)  # Tuesday (event day, not send day)
        mock_config.return_value = _make_config()

        result = handler({}, None)

        assert result["sent"] == 0
        mock_send.assert_not_called()

    def test_global_kill_switch(self, mock_today, mock_config, mock_send):
        mock_config.return_value = _make_config(enabled=False)

        result = handler({}, None)

        assert result["sent"] == 0
        assert result["skipped_global"] is True
        mock_send.assert_not_called()
        mock_today.assert_not_called()

    def test_daily_send_cap(self, mock_today, mock_config, mock_send):
        mock_today.return_value = datetime.date(2026, 2, 2)
        # Two reminders that both match, 2 recipients each = 4 sends needed
        reminders = [
            {
                "name": "recycling",
                "enabled": True,
                "message": "Recycling!",
                "schedule": {
                    "type": "biweekly",
                    "day": "Tuesday",
                    "reference_date": "2026-02-03",
                    "send_offset_days": -1,
                },
            },
            {
                "name": "another",
                "enabled": True,
                "message": "Another!",
                "schedule": {
                    "type": "weekly",
                    "day": "Tuesday",
                    "send_offset_days": -1,
                },
            },
        ]
        mock_config.return_value = _make_config(
            reminders=reminders, max_daily_sends=3
        )
        mock_send.return_value = "SM123"

        result = handler({}, None)

        assert result["sent"] == 3
        assert result["cap_reached"] is True

    def test_per_reminder_recipients(self, mock_today, mock_config, mock_send):
        mock_today.return_value = datetime.date(2026, 2, 11)  # Wednesday
        reminders = [
            {
                "name": "dentist",
                "enabled": True,
                "message": "Dentist tomorrow!",
                "recipients": ["+15551111111"],
                "schedule": {
                    "type": "weekly",
                    "day": "Wednesday",
                    "send_offset_days": 0,
                },
            }
        ]
        mock_config.return_value = _make_config(reminders=reminders)
        mock_send.return_value = "SM456"

        result = handler({}, None)

        assert result["sent"] == 1
        mock_send.assert_called_once_with(to="+15551111111", body="Dentist tomorrow!")

    def test_send_failure_logged_but_continues(self, mock_today, mock_config, mock_send):
        mock_today.return_value = datetime.date(2026, 2, 2)
        mock_config.return_value = _make_config()
        mock_send.side_effect = [Exception("Twilio down"), "SM789"]

        result = handler({}, None)

        # First send fails, second succeeds
        assert result["sent"] == 1
        assert any(r.get("reason") == "error" for r in result["results"])
