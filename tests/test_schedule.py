"""Unit tests for schedule evaluation logic."""

import datetime

import pytest

from schedule import should_send_today


# --- Biweekly schedule ---

def _recycling_reminder(enabled=True, offset=-1):
    return {
        "name": "recycling",
        "enabled": enabled,
        "message": "Take out recycling!",
        "schedule": {
            "type": "biweekly",
            "day": "Tuesday",
            "reference_date": "2026-02-03",  # A Tuesday
            "send_offset_days": offset,
        },
    }


class TestBiweekly:
    def test_send_day_before_event(self):
        # Reference Tuesday is 2026-02-03; offset=-1 means send on Monday 02-02
        assert should_send_today(_recycling_reminder(), datetime.date(2026, 2, 2))

    def test_skip_event_day_itself_with_offset(self):
        # With offset=-1, should NOT send on the Tuesday itself
        assert not should_send_today(_recycling_reminder(), datetime.date(2026, 2, 3))

    def test_send_on_next_biweekly_cycle(self):
        # Two weeks later: Monday 2026-02-16 (day before Tuesday 02-17)
        assert should_send_today(_recycling_reminder(), datetime.date(2026, 2, 16))

    def test_skip_off_week(self):
        # One week after reference: Monday 2026-02-09 is the off-week
        assert not should_send_today(_recycling_reminder(), datetime.date(2026, 2, 9))

    def test_skip_off_week_tuesday(self):
        # Off-week Tuesday
        assert not should_send_today(_recycling_reminder(), datetime.date(2026, 2, 10))

    def test_zero_offset_sends_on_event_day(self):
        reminder = _recycling_reminder(offset=0)
        assert should_send_today(reminder, datetime.date(2026, 2, 3))

    def test_zero_offset_skips_day_before(self):
        reminder = _recycling_reminder(offset=0)
        assert not should_send_today(reminder, datetime.date(2026, 2, 2))

    def test_biweekly_far_future(self):
        # 10 cycles (20 weeks) from reference: Monday before Tuesday
        target_monday = datetime.date(2026, 2, 2) + datetime.timedelta(weeks=20)
        assert should_send_today(_recycling_reminder(), target_monday)

    def test_biweekly_far_future_off_week(self):
        # 10.5 cycles (21 weeks) — off-week
        target_monday = datetime.date(2026, 2, 2) + datetime.timedelta(weeks=21)
        assert not should_send_today(_recycling_reminder(), target_monday)


# --- Weekly schedule ---

def _weekly_reminder(day="Wednesday", offset=0, enabled=True):
    return {
        "name": "trash",
        "enabled": enabled,
        "message": "Take out the trash!",
        "schedule": {
            "type": "weekly",
            "day": day,
            "send_offset_days": offset,
        },
    }


class TestWeekly:
    def test_fires_on_correct_day(self):
        # 2026-02-11 is a Wednesday
        assert should_send_today(_weekly_reminder(), datetime.date(2026, 2, 11))

    def test_skips_wrong_day(self):
        # 2026-02-10 is a Tuesday
        assert not should_send_today(_weekly_reminder(), datetime.date(2026, 2, 10))

    def test_fires_every_week(self):
        wed1 = datetime.date(2026, 2, 11)
        wed2 = datetime.date(2026, 2, 18)
        assert should_send_today(_weekly_reminder(), wed1)
        assert should_send_today(_weekly_reminder(), wed2)

    def test_offset_minus_one(self):
        # offset=-1: send Tuesday (day before Wednesday)
        reminder = _weekly_reminder(offset=-1)
        assert should_send_today(reminder, datetime.date(2026, 2, 10))  # Tuesday
        assert not should_send_today(reminder, datetime.date(2026, 2, 11))  # Wednesday


# --- Monthly schedule ---

def _monthly_reminder(day_of_month=1, offset=0, enabled=True):
    return {
        "name": "furnace_filter",
        "enabled": enabled,
        "message": "Replace the furnace filter!",
        "schedule": {
            "type": "monthly",
            "day_of_month": day_of_month,
            "send_offset_days": offset,
        },
    }


class TestMonthly:
    def test_fires_on_correct_day(self):
        assert should_send_today(_monthly_reminder(), datetime.date(2026, 3, 1))

    def test_skips_wrong_day(self):
        assert not should_send_today(_monthly_reminder(), datetime.date(2026, 3, 2))

    def test_offset_minus_one(self):
        # Send day before the 1st = last day of previous month
        reminder = _monthly_reminder(offset=-1)
        assert should_send_today(reminder, datetime.date(2026, 2, 28))

    def test_fires_every_month(self):
        reminder = _monthly_reminder(day_of_month=15)
        assert should_send_today(reminder, datetime.date(2026, 1, 15))
        assert should_send_today(reminder, datetime.date(2026, 6, 15))


# --- Specific dates schedule ---

def _specific_dates_reminder(dates=None, offset=0, enabled=True):
    if dates is None:
        dates = ["2026-10-01", "2027-10-01"]
    return {
        "name": "winterize",
        "enabled": enabled,
        "message": "Schedule sprinkler blowout!",
        "schedule": {
            "type": "specific_dates",
            "dates": dates,
            "send_offset_days": offset,
        },
    }


class TestSpecificDates:
    def test_fires_on_listed_date(self):
        assert should_send_today(
            _specific_dates_reminder(), datetime.date(2026, 10, 1)
        )

    def test_fires_on_second_date(self):
        assert should_send_today(
            _specific_dates_reminder(), datetime.date(2027, 10, 1)
        )

    def test_skips_unlisted_date(self):
        assert not should_send_today(
            _specific_dates_reminder(), datetime.date(2026, 10, 2)
        )

    def test_offset_minus_one(self):
        reminder = _specific_dates_reminder(offset=-1)
        assert should_send_today(reminder, datetime.date(2026, 9, 30))
        assert not should_send_today(reminder, datetime.date(2026, 10, 1))


# --- Disabled reminders ---

class TestDisabled:
    def test_disabled_reminder_does_not_fire(self):
        reminder = _recycling_reminder(enabled=False)
        assert not should_send_today(reminder, datetime.date(2026, 2, 2))

    def test_disabled_weekly(self):
        reminder = _weekly_reminder(enabled=False)
        assert not should_send_today(reminder, datetime.date(2026, 2, 11))

    def test_disabled_monthly(self):
        reminder = _monthly_reminder(enabled=False)
        assert not should_send_today(reminder, datetime.date(2026, 3, 1))

    def test_disabled_specific_dates(self):
        reminder = _specific_dates_reminder(enabled=False)
        assert not should_send_today(reminder, datetime.date(2026, 10, 1))


# --- Unknown schedule type ---

class TestUnknownType:
    def test_raises_on_unknown_type(self):
        reminder = {
            "name": "bad",
            "enabled": True,
            "message": "nope",
            "schedule": {"type": "quarterly", "send_offset_days": 0},
        }
        with pytest.raises(ValueError, match="Unknown schedule type"):
            should_send_today(reminder, datetime.date(2026, 1, 1))
