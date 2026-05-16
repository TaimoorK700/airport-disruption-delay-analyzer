"""CSC111 Project 2: raw dataset preprocessing.

This module reads the original large flight dataset and converts it into a
smaller cleaned CSV that the rest of the project will use.
"""
from __future__ import annotations

import csv
from datetime import date, datetime
from typing import Any, Optional


REQUIRED_COLUMNS = [
    'FL_DATE',
    'OP_UNIQUE_CARRIER',
    'TAIL_NUM',
    'OP_CARRIER_FL_NUM',
    'ORIGIN',
    'DEST',
    'CRS_DEP_TIME',
    'CRS_ARR_TIME',
    'DEP_DELAY_NEW',
    'ARR_DELAY_NEW',
    'CANCELLED',
    'DIVERTED',
    'LATE_AIRCRAFT_DELAY'
]


OUTPUT_COLUMNS = [
    'FL_DATE',
    'CARRIER',
    'TAIL_NUM',
    'FLIGHT_NUM',
    'ORIGIN',
    'DEST',
    'CRS_DEP_TIME',
    'CRS_ARR_TIME',
    'DEP_DELAY_NEW',
    'ARR_DELAY_NEW',
    'CANCELLED',
    'DIVERTED',
    'LATE_AIRCRAFT_DELAY'
]


def build_clean_dataset(raw_path: str,
                        output_path: str,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        carrier_filter: Optional[str] = None,
                        max_rows: Optional[int] = None) -> None:
    """Read the raw dataset and write a smaller cleaned CSV.

    The cleaned output should:
    - include only the columns needed by the project
    - contain standardized missing values
    - exclude rows missing essential fields
    - optionally include only rows within a date range
    - optionally include only one carrier
    - optionally stop after max_rows cleaned rows
    """
    if start_date is not None:
        start_date = _normalize_date(start_date)

    if end_date is not None:
        end_date = _normalize_date(end_date)

    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValueError('start_date cannot be after end_date')
    raw_rows = iter_raw_rows(raw_path)

    cleaned_rows = []
    rows_read = 0
    rows_kept = 0
    skipped_missing_columns = 0
    skipped_filters = 0
    skipped_missing_values = 0

    for row in raw_rows:
        rows_read += 1

        if not all(column in row for column in REQUIRED_COLUMNS):
            skipped_missing_columns += 1
            continue

        if not row_matches_filters(row, start_date, end_date, carrier_filter):
            skipped_filters += 1
            continue

        if not row_has_required_values(row):
            skipped_missing_values += 1
            continue

        cleaned_rows.append(clean_row(row))
        rows_kept += 1

        if max_rows is not None and rows_kept >= max_rows:
            break

    write_clean_rows(cleaned_rows, output_path)

    print(
        f'Preprocessing complete. Read {rows_read} rows; '
        f'kept {rows_kept}; '
        f'skipped {skipped_missing_columns + skipped_filters + skipped_missing_values} '
        f'({skipped_missing_columns} missing columns, '
        f'{skipped_filters} filtered out, '
        f'{skipped_missing_values} missing required values).'
    )


def iter_raw_rows(raw_path: str) -> list[dict[str, Any]]:
    """Return the raw CSV rows as a list of dictionaries.
    """
    if not raw_path.lower().endswith('.csv'):
        raise ValueError('raw_path must end with .csv')

    with open(raw_path, 'r', newline='') as file:
        csv_reader = csv.DictReader(file)
        return [_normalize_row_keys(row) for row in csv_reader]


def row_has_required_values(row: dict[str, Any]) -> bool:
    """Return whether row has all fields needed for baseline analysis.

    Essential fields for the baseline:
    - FL_DATE
    - ORIGIN, DEST
    - CRS_DEP_TIME, CRS_ARR_TIME
    - OP_UNIQUE_CARRIER
    - OP_CARRIER_FL_NUM

    Tail number can be missing; that row can still be used for graph analysis,
    but not for aircraft-rotation simulation.

    >>> row_has_required_values({'FL_DATE': '2025-01-01', 'ORIGIN': 'ATL',
    ... 'DEST': 'JFK', 'CRS_DEP_TIME': '930', 'CRS_ARR_TIME': '1145',
    ... 'OP_UNIQUE_CARRIER': 'AA', 'OP_CARRIER_FL_NUM': '123'})
    True
    >>> row_has_required_values({'FL_DATE': '2025-01-01', 'ORIGIN': '',
    ... 'DEST': 'JFK', 'CRS_DEP_TIME': '930', 'CRS_ARR_TIME': '1145',
    ... 'OP_UNIQUE_CARRIER': 'AA', 'OP_CARRIER_FL_NUM': '123'})
    False
    """
    required_fields = [
        'FL_DATE',
        'ORIGIN',
        'DEST',
        'CRS_DEP_TIME',
        'CRS_ARR_TIME',
        'OP_UNIQUE_CARRIER',
        'OP_CARRIER_FL_NUM'
    ]

    return all(field in row and not _is_missing(row[field])
               for field in required_fields)


def row_matches_filters(row: dict[str, Any],
                        start_date: Optional[str],
                        end_date: Optional[str],
                        carrier_filter: Optional[str]) -> bool:
    """Return whether row passes the optional date-range/carrier filters.

    >>> row = {'FL_DATE': '2025-01-14', 'OP_UNIQUE_CARRIER': 'AA'}
    >>> row_matches_filters(row, '2025-01-01', '2025-01-31', None)
    True
    >>> row_matches_filters(row, '2025-01-15', '2025-01-31', None)
    False
    >>> row_matches_filters(row, None, None, 'AA')
    True
    >>> row_matches_filters(row, None, None, 'DL')
    False
    >>> row_matches_filters(row, None, None, None)
    True
    """
    flight_date = _normalize_date(row['FL_DATE'])

    if start_date is not None and flight_date < start_date:
        return False

    if end_date is not None and flight_date > end_date:
        return False

    if (carrier_filter is not None
            and str(row['OP_UNIQUE_CARRIER']).strip().upper() != carrier_filter.upper()):
        return False

    return True


def clean_row(row: dict[str, Any]) -> dict[str, str]:
    """Return a cleaned row using the project's standardized output columns.

    >>> cleaned = clean_row({
    ...     'FL_DATE': '2025-01-01',
    ...     'OP_UNIQUE_CARRIER': 'AA',
    ...     'TAIL_NUM': '',
    ...     'OP_CARRIER_FL_NUM': '101',
    ...     'ORIGIN': 'ATL',
    ...     'DEST': 'JFK',
    ...     'CRS_DEP_TIME': '930',
    ...     'CRS_ARR_TIME': '1145',
    ...     'DEP_DELAY_NEW': '',
    ...     'ARR_DELAY_NEW': '12',
    ...     'CANCELLED': '0.00',
    ...     'DIVERTED': '0.00',
    ...     'LATE_AIRCRAFT_DELAY': ''
    ... })
    >>> cleaned['CARRIER']
    'AA'
    >>> cleaned['TAIL_NUM']
    'UNKNOWN'
    >>> cleaned['DEP_DELAY_NEW']
    '0'

    Implementation notes:
    - Rename columns to simpler project names.
    - Normalize missing tail numbers to 'UNKNOWN'.
    - Normalize missing numeric delay values to '0'.
    - Standardize airport codes and carrier codes to uppercase.
    """
    return {
        'FL_DATE': _normalize_date(row['FL_DATE']),
        'CARRIER': str(row['OP_UNIQUE_CARRIER']).strip().upper(),
        'TAIL_NUM': normalize_tail_number(row.get('TAIL_NUM')),
        'FLIGHT_NUM': _normalize_flight_number(row.get('OP_CARRIER_FL_NUM')),
        'ORIGIN': str(row['ORIGIN']).strip().upper(),
        'DEST': str(row['DEST']).strip().upper(),
        'CRS_DEP_TIME': _normalize_scheduled_time(row['CRS_DEP_TIME']),
        'CRS_ARR_TIME': _normalize_scheduled_time(row['CRS_ARR_TIME']),
        'DEP_DELAY_NEW': normalize_delay(row.get('DEP_DELAY_NEW')),
        'ARR_DELAY_NEW': normalize_delay(row.get('ARR_DELAY_NEW')),
        'CANCELLED': _normalize_flag(row.get('CANCELLED')),
        'DIVERTED': _normalize_flag(row.get('DIVERTED')),
        'LATE_AIRCRAFT_DELAY': normalize_delay(row.get('LATE_AIRCRAFT_DELAY'))
    }


def normalize_tail_number(value: Any) -> str:
    """Return a standardized tail number string.

    >>> normalize_tail_number('')
    'UNKNOWN'
    >>> normalize_tail_number(None)
    'UNKNOWN'
    >>> normalize_tail_number('n123aa')
    'N123AA'
    """
    if _is_missing(value):
        return 'UNKNOWN'

    return str(value).strip().upper()


def normalize_delay(value: Any) -> str:
    """Return a cleaned non-negative integer delay string.

    Missing values should become '0'.

    >>> normalize_delay('')
    '0'
    >>> normalize_delay(None)
    '0'
    >>> normalize_delay('12')
    '12'
    >>> normalize_delay('12.0')
    '12'
    >>> normalize_delay('-4')
    '0'
    """
    if _is_missing(value):
        return '0'

    try:
        delay = int(float(str(value).strip()))
    except (TypeError, ValueError):
        return '0'

    return str(max(0, delay))


def write_clean_rows(rows: list[dict[str, str]], output_path: str) -> None:
    """Write cleaned rows to a CSV file.
    """
    with open(output_path, 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _is_missing(value: Any) -> bool:
    """Return whether value should be treated as missing."""
    if value is None:
        return True

    if isinstance(value, str):
        stripped = value.strip()
        return stripped == '' or stripped.upper() in {'NA', 'N/A', 'NONE', 'NULL'}

    return False


def _normalize_header_name(header: Any) -> str:
    """Return a standardized uppercase header name with surrounding spaces removed."""
    if header is None:
        return ''
    return str(header).strip().upper()


def _normalize_row_keys(row: dict[Any, Any]) -> dict[str, Any]:
    """Return a copy of row with standardized header names."""
    normalized = {}
    for key, value in row.items():
        header = _normalize_header_name(key)
        if header != '':
            normalized[header] = value
    return normalized


def _normalize_flight_number(value: Any) -> str:
    """Return a standardized flight number string."""
    if _is_missing(value):
        return 'UNKNOWN'

    text = str(value).strip()
    try:
        return str(int(float(text)))
    except (TypeError, ValueError):
        return text.upper()


def _parse_any_date(value: Any) -> date:
    """Return a date parsed from common raw/clean dataset date formats."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    text = str(value).strip()
    if text == '':
        raise ValueError('Cannot normalize a blank date value.')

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
        return datetime.strptime(text, '%m/%d/%Y %I:%M:%S %p').date()
    except ValueError:
        raise ValueError(f'Unrecognized date format: {value}')


def _normalize_date(value: Any) -> str:
    """Return a standardized YYYY-MM-DD date string.

    >>> _normalize_date('2025-01-01')
    '2025-01-01'
    >>> _normalize_date('1/1/2025 12:00:00 AM')
    '2025-01-01'
    """
    return _parse_any_date(value).strftime('%Y-%m-%d')


def _normalize_scheduled_time(value: Any) -> str:
    """Return a scheduled HHMM time string padded to four digits.

    >>> _normalize_scheduled_time('930')
    '0930'
    >>> _normalize_scheduled_time(45)
    '0045'
    >>> _normalize_scheduled_time('1200.0')
    '1200'
    """
    text = str(value).strip()

    try:
        number = int(float(text))
        return f'{number:04d}'
    except (TypeError, ValueError):
        digits_only = ''.join(character for character in text if character.isdigit())
        return digits_only.zfill(4)


def _normalize_flag(value: Any) -> str:
    """Return a standardized 0/1 string for cancelled/diverted flags.

    >>> _normalize_flag('0.00')
    '0'
    >>> _normalize_flag('1')
    '1'
    >>> _normalize_flag('')
    '0'
    """
    if _is_missing(value):
        return '0'

    try:
        return '1' if float(str(value).strip()) >= 1.0 else '0'
    except (TypeError, ValueError):
        return '0'


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['datetime', 'typing', 'csv'],
        'allowed-io': ['build_clean_dataset', 'write_clean_rows', 'iter_raw_rows'],
        'max-line-length': 120,
        'disable': ['R0913']
    })
