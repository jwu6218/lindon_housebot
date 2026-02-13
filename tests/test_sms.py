"""SMS module tests with mocked Twilio client."""

import os
from unittest.mock import patch, MagicMock

from sms import send


@patch.dict(os.environ, {
    "TWILIO_ACCOUNT_SID": "ACtest123",
    "TWILIO_AUTH_TOKEN": "test_token",
    "TWILIO_FROM_NUMBER": "+15550000000",
})
@patch("sms.Client")
class TestSend:
    def test_sends_message_with_correct_params(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_message = MagicMock()
        mock_message.sid = "SM12345"
        mock_client.messages.create.return_value = mock_message

        sid = send(to="+15551234567", body="Hello!")

        mock_client_cls.assert_called_once_with("ACtest123", "test_token")
        mock_client.messages.create.assert_called_once_with(
            to="+15551234567",
            from_="+15550000000",
            body="Hello!",
        )
        assert sid == "SM12345"

    def test_returns_sid(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_message = MagicMock()
        mock_message.sid = "SM99999"
        mock_client.messages.create.return_value = mock_message

        result = send(to="+15559999999", body="Test")

        assert result == "SM99999"

    def test_propagates_twilio_error(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.messages.create.side_effect = Exception("Auth failed")

        try:
            send(to="+15551234567", body="Hello!")
            assert False, "Should have raised"
        except Exception as e:
            assert "Auth failed" in str(e)
