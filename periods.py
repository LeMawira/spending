"""The date, money and sky calculations. Nothing in this file knows about Flask or web pages."""

import math
import re
from datetime import date, timedelta


def parse_date(text):
    """Turn "2026-12-15" into a date. Raises ValueError for anything else."""
    day = date.fromisoformat(text)
    if day.isoformat() != text:  # fromisoformat also accepts other styles, such as "20261215"
        raise ValueError(f"Not a YYYY-MM-DD date: {text}")
    return day


def period_range(kind, day):
    """First and last day (inclusive) of the "day", "week" or "month" containing day."""
    if kind == "week":
        start = day - timedelta(days=day.weekday())  # weekday() is 0 on Monday
        return start, start + timedelta(days=6)
    if kind == "month":
        start = day.replace(day=1)
        # 31 days after the 1st is always in the next month
        next_month = (start + timedelta(days=31)).replace(day=1)
        return start, next_month - timedelta(days=1)
    return day, day


def step_period(kind, day, count):
    """First day of the next period (count = 1) or the previous one (count = -1)."""
    start, end = period_range(kind, day)
    if count == 1:
        return end + timedelta(days=1)
    day_before = start - timedelta(days=1)
    return period_range(kind, day_before)[0]


def in_period(expenses, kind, day):
    """Only the expenses that fall in the same day, week or month as day."""
    start, end = period_range(kind, day)
    return [e for e in expenses if start <= parse_date(e["date"]) <= end]


def total(expenses):
    return sum(e["amount"] for e in expenses)


def daily_totals(expenses, kind, day):
    """One {date, amount} for every day of the period, including days with no spending."""
    current, end = period_range(kind, day)
    days = []
    while current <= end:
        days.append({"date": current, "amount": total(in_period(expenses, "day", current))})
        current += timedelta(days=1)
    return days


def parse_amount(text):
    """Turn "12.5" or "12,5" into 1250 (hundredths). Returns None unless it is a positive amount.

    Whole numbers are used because decimals are not exact: in Python, 0.1 + 0.2 is not 0.3.
    """
    # Up to 9 digits, then optionally a dot or comma with 1 or 2 more digits
    match = re.fullmatch(r"([0-9]{0,9})(?:[.,]([0-9]{1,2}))?", text.strip())
    if not match:
        return None
    whole = match[1] or "0"
    hundredths = (match[2] or "").ljust(2, "0")  # "5" means 50 hundredths
    amount = int(whole) * 100 + int(hundredths)
    return amount if amount > 0 else None


def sky_at(hour):
    """Where the sun or moon is at an hour of the day (0 to 24, fractions allowed)."""
    # shortcut: sunrise is always 6:00 and sunset 18:00, use real times if the app ever knows the location
    since_rise = (hour + 6) % 12
    from_horizon = min(since_rise, 12 - since_rise)  # hours from the nearest rise or set
    body = "sun" if 6 <= hour < 18 else "moon"
    return {
        "body": body,
        "across": since_rise / 12,  # 0 is the left edge, 1 is the right edge
        "height": math.sin(since_rise / 12 * math.pi),  # 0 is the horizon, 1 is the top
        "warm": max(0, 1 - from_horizon / 2),
        "night": min(1, from_horizon / 2) if body == "moon" else 0,
    }
