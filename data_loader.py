"""CSC111 Project 2: cleaned flight data loading and grouping.

This module contains the functions used to read the cleaned flight dataset
from a CSV file and convert each row into a Flight object.

It also provides helper functions for generating stable flight IDs, grouping
flights by tail number or origin airport, and determining the overall date
range of the loaded dataset.
"""
from __future__ import annotations

import csv
from datetime import date

from models import Flight
from utils import (
    absolute_day_offset, bool_from_dataset, compute_absolute_arrival,
    hhmm_to_minutes, parse_date
)


def load_flights(clean_csv_path: str,
                 include_cancelled: bool = False,
                 include_diverted: bool = False) -> list[Flight]:
    """Load Flight objects from the cleaned CSV."""
    with open(clean_csv_path, newline='') as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)

    if rows == []:
        return []

    dates = [parse_date(r['FL_DATE']) for r in rows if _value(r, 'FL_DATE') != '']
    if dates == []:
        return []

    first_day = min(dates)
    flights = []

    for row in rows:
        cancelled = bool_from_dataset(_value(row, 'CANCELLED', default='0'))
        diverted = bool_from_dataset(_value(row, 'DIVERTED', default='0'))

        if cancelled and not include_cancelled:
            continue
        if diverted and not include_diverted:
            continue

        flights.append(make_flight_from_row(row, first_day))

    flights.sort(key=lambda flight: flight.dep_time_abs)
    return flights


def make_flight_from_row(row: dict[str, str], first_day: date) -> Flight:
    """Convert one cleaned CSV row into a Flight object."""
    flight_date = parse_date(_value(row, 'FL_DATE'))
    carrier = _value(row, 'CARRIER', 'OP_UNIQUE_CARRIER', default='UNKNOWN')
    tail_num = _value(row, 'TAIL_NUM', default='UNKNOWN')
    flight_num = _value(row, 'FLIGHT_NUM', 'FL_NUM', 'OP_CARRIER_FL_NUM', default='UNKNOWN')
    origin = _value(row, 'ORIGIN', default='UNKNOWN')
    dest = _value(row, 'DEST', default='UNKNOWN')

    dep_time_local = hhmm_to_minutes(_value(row, 'CRS_DEP_TIME', default='0000'))
    arr_time_local = hhmm_to_minutes(_value(row, 'CRS_ARR_TIME', default='0000'))

    day_offset = _safe_absolute_day_offset(flight_date, first_day)
    dep_time_abs = day_offset + dep_time_local
    arr_time_abs = _safe_compute_absolute_arrival(dep_abs=dep_time_abs,
                                                  dep_local=dep_time_local,
                                                  arr_local=arr_time_local)

    dep_delay = _int_from_dataset(_value(row, 'DEP_DELAY_NEW', default='0'))
    arr_delay = _int_from_dataset(_value(row, 'ARR_DELAY_NEW', default='0'))
    cancelled = bool_from_dataset(_value(row, 'CANCELLED', default='0'))
    diverted = bool_from_dataset(_value(row, 'DIVERTED', default='0'))
    late_aircraft_delay = _int_from_dataset(_value(row, 'LATE_AIRCRAFT_DELAY', default='0'))

    flight_id = generate_flight_id(row, dep_time_abs)

    return Flight(
        flight_id, flight_date, carrier, tail_num, flight_num, origin, dest,
        dep_time_local, arr_time_local, dep_time_abs, arr_time_abs,
        dep_delay, arr_delay, cancelled, diverted, late_aircraft_delay
    )


def generate_flight_id(row: dict[str, str], dep_abs: int) -> str:
    """Return a stable unique flight ID."""
    raw_date = _value(row, 'FL_DATE', default='UNKNOWN-DATE')
    try:
        flight_date = parse_date(raw_date).strftime('%Y-%m-%d')
    except ValueError:
        flight_date = raw_date

    carrier = _value(row, 'CARRIER', 'OP_UNIQUE_CARRIER', default='UNKNOWN-CARRIER')
    flight_num = _value(row, 'FLIGHT_NUM', 'FL_NUM', 'OP_CARRIER_FL_NUM', default='UNKNOWN-FLIGHT')
    tail_num = _value(row, 'TAIL_NUM', default='UNKNOWN-TAIL')
    origin = _value(row, 'ORIGIN', default='UNKNOWN-ORIGIN')
    dest = _value(row, 'DEST', default='UNKNOWN-DEST')

    return f'{flight_date}|{carrier}|{flight_num}|{tail_num}|{origin}|{dest}|{dep_abs}'


def group_flights_by_tail(flights: list[Flight]) -> dict[str, list[Flight]]:
    """Return flights grouped by tail number."""
    grouped = {}

    for flight in flights:
        tail_num = flight.tail_num
        if tail_num in {'', 'UNKNOWN'}:
            continue

        if tail_num not in grouped:
            grouped[tail_num] = []
        grouped[tail_num].append(flight)

    for tail_num in grouped:
        grouped[tail_num].sort(key=lambda flight: flight.dep_time_abs)

    return grouped


def group_flights_by_origin(flights: list[Flight]) -> dict[str, list[Flight]]:
    """Return flights grouped by origin airport."""
    grouped = {}

    for flight in flights:
        origin = flight.origin
        if origin not in grouped:
            grouped[origin] = []
        grouped[origin].append(flight)

    for origin in grouped:
        grouped[origin].sort(key=lambda flight: flight.dep_time_abs)

    return grouped


def dataset_date_range(flights: list[Flight]) -> tuple[date, date]:
    """Return the first and last dates appearing in flights."""
    if flights == []:
        raise ValueError('dataset_date_range requires a non-empty flight list.')

    dates = [_get_flight_date(flight) for flight in flights]
    return min(dates), max(dates)


def _value(row: dict[str, str], *keys: str, default: str = '') -> str:
    """Return the first non-empty value in row for one of the given keys."""
    for key in keys:
        if key in row and row[key].strip() != '':
            return row[key].strip()
    return default


def _int_from_dataset(value: str) -> int:
    """Convert a dataset numeric string to an int."""
    if value.strip() == '':
        return 0
    return int(float(value))


def _safe_absolute_day_offset(current_day: date, first_day: date) -> int:
    """Return the absolute day offset in minutes."""
    diff_days = (current_day - first_day).days

    try:
        offset = absolute_day_offset(current_day, first_day)
    except TypeError:
        offset = absolute_day_offset(first_day, current_day)

    if offset == diff_days:
        return diff_days * 1440
    return offset


def _safe_compute_absolute_arrival(dep_abs: int, dep_local: int, arr_local: int) -> int:
    """Return the absolute arrival time.

    The cleaned dataset stores only local departure and arrival clock times, not
    time zones. For routes that cross time zones, a direct same-day/next-day
    comparison can produce impossible results, so this helper falls back to a
    simple duration heuristic when necessary.
    """
    try:
        arrival_abs = compute_absolute_arrival(dep_local, arr_local, dep_abs)
        if arrival_abs > dep_abs:
            duration = arrival_abs - dep_abs
            if duration <= 540:
                return arrival_abs
    except (TypeError, ValueError):
        pass

    return dep_abs + _estimate_scheduled_duration(dep_local, arr_local)


def _estimate_scheduled_duration(dep_local: int, arr_local: int) -> int:
    """Estimate a positive scheduled duration from local clock times only."""
    duration = (arr_local - dep_local) % 1440

    if duration == 0:
        return 60

    while duration > 540:
        duration -= 60

    if duration < 30:
        duration += 60

    return duration


def _get_flight_date(flight: Flight) -> date:
    """Return the date stored in flight."""
    if hasattr(flight, 'flight_date'):
        return flight.flight_date
    return flight.flight_date


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['models', 'utils', 'csv', 'datetime'],
        'allowed-io': ['load_flights'],
        'max-line-length': 120,
        'disable': ['R0914']
    })
