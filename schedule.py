"""Pure date-math logic for evaluating reminder schedules."""

import datetime


DAY_NAMES = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


def _parse_day(day_name: str) -> int:
    """Convert day name string to weekday int (Monday=0)."""
    return DAY_NAMES[day_name.lower()]


def _check_biweekly(schedule: dict, today: datetime.date) -> bool:
    """Check if today is an event day on a biweekly cycle."""
    target_day = _parse_day(schedule["day"])
    # Must be the correct day of the week
    if today.weekday() != target_day:
        return False
    ref = datetime.date.fromisoformat(schedule["reference_date"])
    # Normalize reference to the target weekday in its week
    ref_week_start = ref - datetime.timedelta(days=ref.weekday())
    ref_event_day = ref_week_start + datetime.timedelta(days=target_day)
    # Count weeks between reference event day and today
    delta_days = (today - ref_event_day).days
    delta_weeks = delta_days // 7
    return delta_weeks % 2 == 0


def _check_weekly(schedule: dict, today: datetime.date) -> bool:
    """Check if today falls on the specified weekday."""
    target_day = _parse_day(schedule["day"])
    return today.weekday() == target_day


def _check_monthly(schedule: dict, today: datetime.date) -> bool:
    """Check if today is the specified day of the month."""
    return today.day == schedule["day_of_month"]


def _check_specific_dates(schedule: dict, today: datetime.date) -> bool:
    """Check if today is one of the listed specific dates."""
    dates = [datetime.date.fromisoformat(d) for d in schedule["dates"]]
    return today in dates


_SCHEDULE_CHECKERS = {
    "biweekly": _check_biweekly,
    "weekly": _check_weekly,
    "monthly": _check_monthly,
    "specific_dates": _check_specific_dates,
}


def should_send_today(reminder: dict, today: datetime.date) -> bool:
    """Determine whether a reminder should fire today.

    Applies send_offset_days: if offset is -1, we check whether the *event*
    occurs on today - offset (i.e. tomorrow), so we send the day before.
    """
    if not reminder.get("enabled", True):
        return False

    schedule = reminder["schedule"]
    schedule_type = schedule["type"]
    offset = schedule.get("send_offset_days", 0)

    checker = _SCHEDULE_CHECKERS.get(schedule_type)
    if checker is None:
        raise ValueError(f"Unknown schedule type: {schedule_type}")

    # The event date we're checking is today minus the offset.
    # e.g. offset=-1 means we send the day before, so event_date = today + 1
    event_date = today - datetime.timedelta(days=offset)
    return checker(schedule, event_date)
