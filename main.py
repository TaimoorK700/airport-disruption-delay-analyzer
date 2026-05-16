"""CSC111 Project 2: main program runner.

This module coordinates the full project workflow from start to finish. It
ensures that a cleaned dataset is available, loads the flight data, builds the
airport network, ranks airports by criticality score, prompts the user for a
disruption scenario, runs the delay simulation, and displays the resulting
summaries and visualizations.
"""
from __future__ import annotations

from pathlib import Path
from datetime import date

from airport_info import format_airport
from airport_graph import build_airport_graph, rank_airport_criticality
from data_loader import dataset_date_range, load_flights
from delay_comparison import (
    compare_simulated_to_actual_delays,
    print_delay_comparison_summary
)
from models import DisruptionScenario, AirportImpactResult, SimulationResult
from preprocess_raw_data import build_clean_dataset
from utils import hhmm_to_minutes, minutes_to_hhmm_string, parse_date
from visualization import (
    make_airport_map_figure,
    make_north_america_airport_map_figure,
    make_airport_ranking_figure,
    show_figures
)

RAW_DATA_FILE = Path(__file__).with_name('T_ONTIME_REPORTING.csv')
CLEAN_DATA_FILE = Path(__file__).with_name('flights_clean.csv')

PREPROCESS_START_DATE = '2025-01-01'
PREPROCESS_END_DATE = '2025-01-05'
PREPROCESS_MAX_ROWS = None


def run_project(clean_data_file: str | Path = CLEAN_DATA_FILE) -> None:
    """Run the project."""
    clean_data_path = Path(clean_data_file)
    ensure_cleaned_dataset_exists(clean_data_path)

    print('Loading flights...')
    flights = load_flights(str(clean_data_path))

    if flights == []:
        print('No flights were loaded. Check the cleaned CSV path and contents.')
        return

    print(f'Loaded {len(flights)} flights')

    print('Building airport graph...')
    graph = build_airport_graph(flights)
    print(f'Airports: {len(graph.airports())}, Routes: {graph.edge_count()}')

    print('Computing airport criticality...')
    impacts = rank_airport_criticality(graph)
    if impacts == []:
        print('No airport rankings could be computed.')
        return

    print_airport_rankings(impacts)

    start_date, end_date = dataset_date_range(flights)
    mode = prompt_run_mode()

    if mode == 'default':
        top_airport = impacts[0].airport_code
        scenario = build_default_scenario(top_airport, start_date)
        print('\nUsing the default example based on the highest-ranked airport.')
    else:
        scenario = prompt_custom_scenario(graph.airports(), start_date, end_date)

    print_scenario_description(scenario)

    print('\nRunning delay simulation...')
    result, comparison_summary, _ = compare_simulated_to_actual_delays(flights, scenario)
    print_simulation_summary(result)
    print_delay_comparison_summary(comparison_summary)

    figures = [
        make_north_america_airport_map_figure(graph, flights, impacts),
        make_airport_map_figure(graph, flights, impacts),
        make_airport_ranking_figure(impacts)
    ]
    show_figures(figures)


def ensure_cleaned_dataset_exists(clean_data_file: Path,
                                  raw_data_file: Path = RAW_DATA_FILE) -> None:
    """Ensure that the cleaned dataset exists before loading it.

    If the cleaned dataset is missing but the raw dataset exists, generate the
    cleaned dataset automatically using the project's current preprocessing
    settings.
    """
    if clean_data_file.exists():
        print(f'Using existing cleaned dataset: {clean_data_file.name}')
        return

    if not raw_data_file.exists():
        raise FileNotFoundError(
            f'Could not find {clean_data_file.name} or {raw_data_file.name}. '
            f'Include one of these files in the project folder.'
        )

    print(
        f'Cleaned dataset was not found. Generating it from '
        f'{raw_data_file.name}...'
    )
    print("This may take some time since the dataset is ~ 400,000 lines long.")
    build_clean_dataset(
        str(raw_data_file),
        str(clean_data_file),
        start_date=PREPROCESS_START_DATE,
        end_date=PREPROCESS_END_DATE,
        carrier_filter=None,
        max_rows=PREPROCESS_MAX_ROWS
    )
    print(f'Finished generating {clean_data_file.name}.')


def prompt_run_mode() -> str:
    """Ask the user whether to use the default example or a custom scenario."""
    while True:
        choice = input('Use the default example or enter your own scenario? '
                       '(default/custom): ').strip().lower()

        if choice in {'default', 'custom'}:
            return choice

        print("Invalid input. Please enter 'default' or 'custom'.")


def build_default_scenario(top_airport_code: str, target_date: date) -> DisruptionScenario:
    """Return a reasonable default disruption scenario."""
    return DisruptionScenario(
        airport_code=top_airport_code,
        start_minute=hhmm_to_minutes(1400),
        end_minute=hhmm_to_minutes(1800),
        initial_delay_minutes=60,
        target_date=target_date
    )


def prompt_custom_scenario(valid_airports: set[str], start_date: date, end_date: date) -> DisruptionScenario:
    """Prompt the user to build a custom scenario."""
    while True:
        airport = input('Enter the airport code where the disruption begins '
                        '(for example, ATL): ').strip().upper()
        if airport in valid_airports:
            break
        print('Invalid airport code. Try again.')

    while True:
        try:
            start_time = int(input('Start time of the disruption window '
                                   '(HHMM, for example 1400): ').strip())
            end_time = int(input('End time of the disruption window '
                                 '(HHMM, for example 1800): ').strip())
            start_min = hhmm_to_minutes(start_time)
            end_min = hhmm_to_minutes(end_time)
            if start_min >= end_min:
                print('The end time must be later than the start time.')
                continue
            break
        except ValueError:
            print('Invalid time. Please enter a valid HHMM value.')

    while True:
        try:
            delay = int(input('Starting delay to inject into matching flights '
                              '(minutes, for example 60): ').strip())
            if delay <= 0:
                print('The starting delay must be positive.')
                continue
            break
        except ValueError:
            print('Invalid delay. Please enter a positive integer.')

    while True:
        date_input = input(
            f'Date of the disruption between {start_date} and {end_date} '
            '(YYYY-MM-DD, press Enter to use all dates): '
        ).strip()
        if date_input == '':
            chosen_date = None
            break

        try:
            chosen_date = parse_date(date_input)
        except ValueError:
            print('Invalid date format. Please use YYYY-MM-DD.')
            continue

        if not start_date <= chosen_date <= end_date:
            print('That date is outside the dataset range. Try again.')
            continue
        break

    return DisruptionScenario(
        airport_code=airport,
        start_minute=start_min,
        end_minute=end_min,
        initial_delay_minutes=delay,
        target_date=chosen_date
    )


def print_airport_rankings(impacts: list[AirportImpactResult], limit: int = 10) -> None:
    """Print the top airport rankings."""
    print('\nAirports whose disruption hurts the network most:')
    print('-' * 90)

    for i, impact in enumerate(impacts[:limit], start=1):
        airport_label = format_airport(impact.airport_code)
        print(f'{i}. {airport_label} | Criticality score: {impact.criticality_score:.2f}')


def print_scenario_description(scenario: DisruptionScenario) -> None:
    """Print a readable explanation of the scenario being simulated."""
    print('\nScenario being simulated:')
    print(f'- Disrupted airport: {format_airport(scenario.airport_code)}')
    print(f'- Disruption window: {minutes_to_hhmm_string(scenario.start_minute)} '
          f'to {minutes_to_hhmm_string(scenario.end_minute)}')
    print(f'- Starting delay added to matching flights: '
          f'{scenario.initial_delay_minutes} minutes')
    if scenario.target_date is not None:
        print(f'- Date filter: {scenario.target_date}')
    else:
        print('- Date filter: all dates in the cleaned dataset')


def print_simulation_summary(result: SimulationResult) -> None:
    """Print a readable summary of the simulation result."""
    scenario = result.scenario

    print('\n=== Delay Simulation Summary ===')
    print(f'Airport: {format_airport(scenario.airport_code)}')
    print(f'Disruption window: {minutes_to_hhmm_string(scenario.start_minute)} - '
          f'{minutes_to_hhmm_string(scenario.end_minute)}')
    print(f'Starting delay added to directly affected flights: '
          f'{scenario.initial_delay_minutes} minutes')

    print('\nFlights delayed immediately at the disrupted airport: '
          f'{len(result.injected_flight_ids)}')
    print('Additional later flights delayed because the same aircraft was '
          f'already late: {result.propagated_count}')
    print(f'Total simulated delay across all affected flights: '
          f'{result.total_delay} minutes')
    print('Longest sequence of same-aircraft flights affected by this delay: '
          f'{len(result.longest_chain)}')


if __name__ == '__main__':
    run_project()

    # import python_ta
    # python_ta.check_all(config={
    #     'extra-imports': ['airport_info', 'airport_graph', 'data_loader', 'delay_comparison', 'models', 'utils',
    #                       'preprocess_raw_data', 'visualization', 'pathlib', 'datetime'],
    #     'allowed-io': ['run_project', 'ensure_cleaned_dataset_exists', 'prompt_run_mode',
    #                    'prompt_custom_scenario', 'print_airport_rankings', 'print_scenario_description',
    #                    'print_simulation_summary'],
    #     'max-line-length': 120,
    #     'disable': ['R9711', 'E9969']
    # })
