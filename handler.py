"""Lambda entry point: loads config, evaluates schedules, sends SMS."""

import datetime
import logging
import os
from pathlib import Path

import yaml

from schedule import should_send_today
from sms import send

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def _load_config() -> dict:
    config_path = Path(__file__).parent / "reminders.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def _today(timezone_name: str) -> datetime.date:
    try:
        import zoneinfo
        tz = zoneinfo.ZoneInfo(timezone_name)
    except ImportError:
        # Fallback for environments without zoneinfo
        import pytz
        tz = pytz.timezone(timezone_name)
    return datetime.datetime.now(tz).date()


def handler(event, context):
    config = _load_config()

    # Global kill switch
    if not config.get("enabled", True):
        logger.info("Global kill switch is OFF — skipping all reminders")
        return {"sent": 0, "skipped_global": True}

    defaults = config.get("defaults", {})
    timezone = defaults.get("timezone", "America/Los_Angeles")
    default_recipients = [
        r.strip() for r in os.environ.get("RECIPIENTS", "").split(",") if r.strip()
    ]
    max_sends = defaults.get("max_daily_sends", 20)
    today = _today(timezone)

    sent_count = 0
    results = []

    for reminder in config.get("reminders", []):
        name = reminder.get("name", "unnamed")

        if not should_send_today(reminder, today):
            logger.info("Skipping %s — not scheduled for %s", name, today)
            results.append({"name": name, "sent": False, "reason": "not_scheduled"})
            continue

        recipients = reminder.get("recipients", default_recipients)
        message = reminder["message"]

        for recipient in recipients:
            if sent_count >= max_sends:
                logger.error(
                    "Daily send cap (%d) reached — stopping sends", max_sends
                )
                results.append({
                    "name": name,
                    "sent": False,
                    "reason": "cap_reached",
                })
                return {
                    "sent": sent_count,
                    "cap_reached": True,
                    "results": results,
                    "date": str(today),
                }

            try:
                sid = send(to=recipient, body=message)
                sent_count += 1
                logger.info("Sent %s to %s (SID: %s)", name, recipient, sid)
                results.append({
                    "name": name,
                    "to": recipient,
                    "sent": True,
                    "sid": sid,
                })
            except Exception:
                logger.exception("Failed to send %s to %s", name, recipient)
                results.append({
                    "name": name,
                    "to": recipient,
                    "sent": False,
                    "reason": "error",
                })

    summary = {
        "sent": sent_count,
        "cap_reached": False,
        "results": results,
        "date": str(today),
    }
    logger.info("Handler complete: %s", summary)
    return summary
