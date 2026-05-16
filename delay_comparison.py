"""CSC111 Project 2: simulated vs actual delay comparison.

This module adds a simple comparison layer on top of the existing delay
simulation. It reuses run_delay_simulation so that the comparison always stays
consistent with the propagation rules used elsewhere in the project.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from airport_info import format_airport
from delay_simulation import run_delay_simulation
from models import DisruptionScenario, Flight, SimulationResult
from utils import minutes_to_hhmm_string


@dataclass
class DelayComparisonRecord:
    """Store one simulated-vs-actual comparison for a flight.

    Instance Attributes:
    - flight_id:
        the project flight identifier
    - simulated_delay:
        the delay predicted by the simulation, in minutes
    - actual_delay:
        the observed departure delay from the dataset, in minutes
    - signed_error:
        simulated_delay - actual_delay
    - absolute_error:
        abs(simulated_delay - actual_delay)
    """

    flight_id: str
    simulated_delay: int
    actual_delay: int
    signed_error: int
    absolute_error: int


@dataclass
class DelayComparisonSummary:
    """Store one overall summary for a comparison scenario.

    Instance Attributes:
    - scenario:
        the disruption scenario that was compared
    - compared_flights:
        number of flights included in the comparison
    - actually_delayed_flights:
        how many compared flights had positive actual departure delay
    - total_simulated_delay:
        sum of simulated delays over all compared flights
    - total_actual_delay:
        sum of actual departure delays over all compared flights
    - mean_signed_error:
        average of simulated - actual, in minutes
    - mean_absolute_error:
        average absolute error, in minutes
    - median_absolute_error:
        median absolute error, in minutes
    - within_15_minutes:
        number of compared flights whose prediction was within 15 minutes
    - within_15_percentage:
        percentage of compared flights whose prediction was within 15 minutes
    """

    scenario: DisruptionScenario
    compared_flights: int
    actually_delayed_flights: int
    total_simulated_delay: int
    total_actual_delay: int
    mean_signed_error: float
    mean_absolute_error: float
    median_absolute_error: float
    within_15_minutes: int
    within_15_percentage: float


def compare_simulated_to_actual_delays(
    flights: list[Flight],
    scenario: DisruptionScenario
) -> tuple[SimulationResult, DelayComparisonSummary, list[DelayComparisonRecord]]:
    """Run the simulation and compare it to actual departure delays.
    """
    result = run_delay_simulation(flights, scenario)
    records = build_delay_comparison_records(flights, result)
    summary = summarize_delay_comparison(result, records)
    return result, summary, records


def build_delay_comparison_records(
    flights: list[Flight],
    result: SimulationResult
) -> list[DelayComparisonRecord]:
    """Return per-flight comparison records for one simulation result.

    Only flights with positive simulated delay are included.
    Records are returned in chronological order of scheduled departure.
    """
    flights_by_id = {f.flight_id: f for f in flights}
    compared_flights = []

    for flight_id, simulated_delay in result.delay_by_flight.items():
        if flight_id not in flights_by_id:
            continue

        flight = flights_by_id[flight_id]
        actual_delay = flight.dep_delay
        signed_error = simulated_delay - actual_delay

        compared_flights.append((flight.dep_time_abs,
                                 DelayComparisonRecord(
                                     flight_id=flight_id,
                                     simulated_delay=simulated_delay,
                                     actual_delay=actual_delay,
                                     signed_error=signed_error,
                                     absolute_error=abs(signed_error)
                                 )))

    compared_flights.sort(key=lambda item: item[0])
    return [record for _, record in compared_flights]


def summarize_delay_comparison(
    result: SimulationResult,
    records: list[DelayComparisonRecord]
) -> DelayComparisonSummary:
    """Return one overall summary for the simulated-vs-actual comparison.

    >>> scenario = DisruptionScenario('ATL', 600, 900, 60)
    >>> result = SimulationResult(scenario)
    >>> summarize_delay_comparison(result, []).compared_flights
    0
    """
    if records == []:
        return DelayComparisonSummary(
            scenario=result.scenario,
            compared_flights=0,
            actually_delayed_flights=0,
            total_simulated_delay=0,
            total_actual_delay=0,
            mean_signed_error=0.0,
            mean_absolute_error=0.0,
            median_absolute_error=0.0,
            within_15_minutes=0,
            within_15_percentage=0.0
        )

    total_simulated = sum(record.simulated_delay for record in records)
    total_actual = sum(record.actual_delay for record in records)
    signed_errors = [record.signed_error for record in records]
    absolute_errors = [record.absolute_error for record in records]
    within_15 = len([record for record in records if record.absolute_error <= 15])
    actually_delayed = len([record for record in records if record.actual_delay > 0])

    return DelayComparisonSummary(
        scenario=result.scenario,
        compared_flights=len(records),
        actually_delayed_flights=actually_delayed,
        total_simulated_delay=total_simulated,
        total_actual_delay=total_actual,
        mean_signed_error=sum(signed_errors) / len(signed_errors),
        mean_absolute_error=sum(absolute_errors) / len(absolute_errors),
        median_absolute_error=float(median(absolute_errors)),
        within_15_minutes=within_15,
        within_15_percentage=100 * within_15 / len(records)
    )


def print_delay_comparison_summary(summary: DelayComparisonSummary) -> None:
    """Print a readable one-level comparison summary."""
    scenario = summary.scenario

    print('\n=== Simulated vs Actual Delay Comparison ===')
    print(f'Airport: {format_airport(scenario.airport_code)}')
    print(f'Disruption window: {minutes_to_hhmm_string(scenario.start_minute)} - '
          f'{minutes_to_hhmm_string(scenario.end_minute)}')
    print(f'Starting delay added to directly affected flights: '
          f'{scenario.initial_delay_minutes} minutes')

    print(f'\nFlights compared: {summary.compared_flights}')
    print(f'Compared flights that were actually delayed in the dataset: '
          f'{summary.actually_delayed_flights}')
    print(f'Total simulated delay across compared flights: '
          f'{summary.total_simulated_delay} minutes')
    print(f'Total actual departure delay across compared flights: '
          f'{summary.total_actual_delay} minutes')
    print(f'Average signed error (simulated - actual): '
          f'{summary.mean_signed_error:.1f} minutes')
    print(f'Mean absolute error: {summary.mean_absolute_error:.1f} minutes')
    print(f'Median absolute error: {summary.median_absolute_error:.1f} minutes')
    print(f'Predictions within 15 minutes of actual: {summary.within_15_minutes} '
          f'({summary.within_15_percentage:.1f}%)')


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['models', 'statistics', 'airport_info', 'delay_simulation', 'utils', 'dataclasses'],
        'allowed-io': ['print_delay_comparison_summary'],
        'max-line-length': 120,
        'disable': ['R0902', 'C9103']
    })
