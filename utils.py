"""CSC111 Project 2: utility helper functions.

This module contains small reusable helper functions for working with times,
dates, and dataset field values across the project.

It provides conversions between hhmm values and minutes after midnight,
date-parsing helpers, functions for computing absolute arrival times and day
offsets, and simple helpers for checking time windows and reading dataset
boolean fields.
"""
from __future__ import annotations

from datetime import date, datetime


def hhmm_to_minutes(hhmm: int | str) -> int:
    """Convert a 24-hour hhmm value into minutes after midnight.

    This helper accepts either an integer or a numeric string because the
    cleaned CSV stores scheduled times as strings.
    """
    if isinstance(hhmm, str):
        stripped = hhmm.strip()
        if stripped == '':
            raise ValueError('Invalid hhmm value: blank string')
        try:
            hhmm_value = int(float(stripped))
        except ValueError as exc:
            raise ValueError(f'Invalid hhmm value: {hhmm}') from exc
    else:
        hhmm_value = int(hhmm)

    if hhmm_value < 0:
        raise ValueError(f'Invalid hhmm value: {hhmm}')

    hours = hhmm_value // 100
    minutes = hhmm_value % 100

    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError(f'Invalid hhmm value: {hhmm}')

    return hours * 60 + minutes


def minutes_to_hhmm_string(minutes: int) -> str:
    """Return a time string in HH:MM format."""
    if not 0 <= minutes < 1440:
        raise ValueError(f'Invalid minutes-after-midnight value: {minutes}')

    hours = minutes // 60
    mins = minutes % 60
    return f'{hours:02}:{mins:02}'


def parse_date(date_str: str | date) -> date:
    """Parse a project date value into a date object.

    This accepts both the cleaned YYYY-MM-DD format and the raw slash format
    that can appear in older cleaned files.
    """
    if isinstance(date_str, datetime):
        return date_str.date()

    if isinstance(date_str, date):
        return date_str

    text = str(date_str).strip()
    if text == '':
        raise ValueError('Invalid date value: blank string')

    if '-' in text:
        parts = text.split()[0].split('-')
        if len(parts) == 3:
            try:
                year = int(parts[0])
                month = int(parts[1])
                day_num = int(parts[2])
                return date(year, month, day_num)
            except ValueError:
                pass

    if '/' in text:
        parts = text.split()[0].split('/')
        if len(parts) == 3:
            try:
                month = int(parts[0])
                day_num = int(parts[1])
                year = int(parts[2])
                return date(year, month, day_num)
            except ValueError:
                pass

    try:
        return datetime.strptime(text, '%Y-%m-%d').date()
    except ValueError as exc:
        raise ValueError(f'Invalid date value: {date_str}') from exc


def absolute_day_offset(current: date, first_day: date) -> int:
    """Return how many days current is after first_day."""
    return (current - first_day).days


def compute_absolute_arrival(dep_local: int, arr_local: int, dep_abs: int) -> int:
    """Return the absolute arrival minute, handling overnight flights."""
    if not 0 <= dep_local < 1440:
        raise ValueError(f'Invalid local departure time: {dep_local}')
    if not 0 <= arr_local < 1440:
        raise ValueError(f'Invalid local arrival time: {arr_local}')
    if dep_abs < dep_local:
        raise ValueError('dep_abs must be an absolute minute at or after dep_local on day 0.')

    departure_day_start = dep_abs - dep_local

    if arr_local >= dep_local:
        return departure_day_start + arr_local
    return departure_day_start + 1440 + arr_local


def time_in_window(value: int, start: int, end: int) -> bool:
    """Return whether value lies in the half-open interval [start, end)."""
    return start <= value < end


def bool_from_dataset(value: str) -> bool:
    """Return the boolean meaning of a dataset field like '0.00' or '1.00'."""
    stripped = value.strip()

    try:
        numeric_value = float(stripped)
    except ValueError as exc:
        raise ValueError(f'Invalid dataset boolean value: {value}') from exc

    if numeric_value == 0.0:
        return False
    if numeric_value == 1.0:
        return True
    raise ValueError(f'Invalid dataset boolean value: {value}')


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['datetime'],
        'allowed-io': [],
        'max-line-length': 120,
        'disable': []
    })
