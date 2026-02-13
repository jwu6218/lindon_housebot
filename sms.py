"""Thin Twilio wrapper for sending SMS messages."""

import os

from twilio.rest import Client


def _get_client() -> Client:
    return Client(
        os.environ["TWILIO_ACCOUNT_SID"],
        os.environ["TWILIO_AUTH_TOKEN"],
    )


def send(to: str, body: str) -> str:
    """Send an SMS and return the message SID."""
    client = _get_client()
    message = client.messages.create(
        to=to,
        from_=os.environ["TWILIO_FROM_NUMBER"],
        body=body,
    )
    return message.sid
