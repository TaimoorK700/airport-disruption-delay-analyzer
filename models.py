"""CSC111 Project 2: shared project data model classes.

This module contains the main data classes used throughout the project,
including disruption scenarios, cleaned flight records, airport impact
results, and delay simulation results.

These classes store the core project data in a structured way so that the
other modules can load, analyze, simulate, and visualize flight disruptions
consistently.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from utils import time_in_window


class DisruptionScenario:
    """A disruption scenario chosen by the user or by the default settings.

    Instance Attributes:
    - airport_code:
        the airport where the disruption begins
    - start_minute:
        start of the disruption window, in minutes after midnight
    - end_minute:
        end of the disruption window, in minutes after midnight
    - initial_delay_minutes:
        the delay injected into matching departing flights
    - target_date:
        optional date filter

    Representation Invariants:
    - len(self.airport_code) == 3
    - 0 <= self.start_minute < self.end_minute <= 1440
    - self.initial_delay_minutes > 0
    """

    airport_code: str
    start_minute: int
    end_minute: int
    initial_delay_minutes: int
    target_date: Optional[date]

    def __init__(self, airport_code: str, start_minute: int, end_minute: int,
                 initial_delay_minutes: int, target_date: Optional[date] = None) -> None:
        """Initialize this disruption scenario."""
        self.airport_code = airport_code.strip().upper()
        self.start_minute = start_minute
        self.end_minute = end_minute
        self.initial_delay_minutes = initial_delay_minutes
        self.target_date = target_date
        if len(self.airport_code) != 3:
            raise ValueError('airport_code must be a 3-letter airport code.')

        if not 0 <= self.start_minute < self.end_minute <= 1440:
            raise ValueError('start_minute and end_minute must satisfy '
                             '0 <= start_minute < end_minute <= 1440.')

        if self.initial_delay_minutes <= 0:
            raise ValueError('initial_delay_minutes must be positive.')

    def __repr__(self) -> str:
        """Return a developer-friendly string representation of this scenario."""
        return (
            f"DisruptionScenario({self.airport_code!r}, {self.start_minute!r}, "
            f"{self.end_minute!r}, {self.initial_delay_minutes!r}, "
            f"{self.target_date!r})"
        )


class Flight:
    """A single cleaned flight record used by the project.

    The program should create Flight objects only from the cleaned CSV.

    Instance Attributes:
    - flight_id:
        a unique project-generated identifier
    - flight_date:
        the date of departure
    - carrier:
        airline code
    - tail_num:
        aircraft tail number, or 'UNKNOWN'
    - flight_num:
        carrier flight number
    - origin:
        origin airport code
    - destination:
        destination airport code
    - dep_time_local:
        departure clock time, in minutes after midnight
    - arr_time_local:
        arrival clock time, in minutes after midnight
    - dep_time_abs:
        absolute departure minute relative to the first day in the dataset
    - arr_time_abs:
        absolute arrival minute relative to the first day in the dataset
    - dep_delay:
        observed departure delay
    - arr_delay:
        observed arrival delay
    - cancelled:
        whether the flight was cancelled
    - diverted:
        whether the flight was diverted
    - late_aircraft_delay:
        the late-aircraft delay component if available

    Representation Invariants:
    - self.origin != self.destination
    - self.dep_time_abs < self.arr_time_abs
    - self.dep_delay >= 0
    - self.arr_delay >= 0
    """

    flight_id: str
    flight_date: date
    carrier: str
    tail_num: str
    flight_num: str
    origin: str
    destination: str
    dep_time_local: int
    arr_time_local: int
    dep_time_abs: int
    arr_time_abs: int
    dep_delay: int
    arr_delay: int
    cancelled: bool
    diverted: bool
    late_aircraft_delay: int

    def __init__(self, flight_id: str, flight_date: date, carrier: str,
                 tail_num: str, flight_num: str, origin: str, destination: str,
                 dep_time_local: int, arr_time_local: int,
                 dep_time_abs: int, arr_time_abs: int, dep_delay: int,
                 arr_delay: int, cancelled: bool, diverted: bool,
                 late_aircraft_delay: int) -> None:
        """Initialize this flight."""
        self.flight_id = flight_id.strip()
        self.flight_date = flight_date
        self.carrier = carrier.strip().upper()

        cleaned_tail = tail_num.strip().upper()
        self.tail_num = cleaned_tail if cleaned_tail != '' else 'UNKNOWN'

        cleaned_flight_num = flight_num.strip()
        self.flight_num = cleaned_flight_num if cleaned_flight_num != '' else 'UNKNOWN'

        self.origin = origin.strip().upper()
        self.destination = destination.strip().upper()
        self.dep_time_local = dep_time_local
        self.arr_time_local = arr_time_local
        self.dep_time_abs = dep_time_abs
        self.arr_time_abs = arr_time_abs
        self.dep_delay = dep_delay
        self.arr_delay = arr_delay
        self.cancelled = cancelled
        self.diverted = diverted
        self.late_aircraft_delay = late_aircraft_delay

        if self.origin == self.destination:
            raise ValueError('origin and destination must be different.')

        if not 0 <= self.dep_time_local < 1440:
            raise ValueError('dep_time_local must be in [0, 1440).')

        if not 0 <= self.arr_time_local < 1440:
            raise ValueError('arr_time_local must be in [0, 1440).')

        if self.dep_time_abs >= self.arr_time_abs:
            raise ValueError('dep_time_abs must be earlier than arr_time_abs.')

        if self.dep_delay < 0:
            raise ValueError('dep_delay must be non-negative.')

        if self.arr_delay < 0:
            raise ValueError('arr_delay must be non-negative.')

        if self.late_aircraft_delay < 0:
            raise ValueError('late_aircraft_delay must be non-negative.')

    def turnaround_buffer(self, next_flight: Flight) -> int:
        """Return the scheduled turnaround time before next_flight.

        >>> f1 = Flight('1', date(2025, 1, 1), 'AA', 'N1', '101', 'ATL', 'JFK',
        ...             600, 720, 600, 720, 0, 0, False, False, 0)
        >>> f2 = Flight('2', date(2025, 1, 1), 'AA', 'N1', '102', 'JFK', 'BOS',
        ...             780, 840, 780, 840, 0, 0, False, False, 0)
        >>> f1.turnaround_buffer(f2)
        60
        """
        return next_flight.dep_time_abs - self.arr_time_abs

    def matches_scenario(self, scenario: DisruptionScenario) -> bool:
        """Return whether this flight is directly affected by scenario.

        A flight matches when:
        - it departs from scenario.airport_code
        - its departure clock time is in the disruption window
        - its date matches if target_date is not None

        >>> s = DisruptionScenario('ATL', 600, 900, 60)
        >>> f = Flight('1', date(2025, 1, 1), 'AA', 'N1', '101', 'ATL', 'JFK',
        ...            630, 750, 630, 750, 0, 0, False, False, 0)
        >>> f.matches_scenario(s)
        True
        """
        if self.origin != scenario.airport_code:
            return False

        if not time_in_window(self.dep_time_local,
                              scenario.start_minute,
                              scenario.end_minute):
            return False

        if scenario.target_date is not None and self.flight_date != scenario.target_date:
            return False

        return True

    def __repr__(self) -> str:
        """Return a string representation of this flight."""
        return (
            f"Flight({self.flight_id!r}, {self.flight_date!r}, {self.carrier!r}, "
            f"{self.tail_num!r}, {self.flight_num!r}, {self.origin!r}, "
            f"{self.destination!r}, {self.dep_time_local!r}, "
            f"{self.arr_time_local!r}, {self.dep_time_abs!r}, "
            f"{self.arr_time_abs!r}, {self.dep_delay!r}, {self.arr_delay!r}, "
            f"{self.cancelled!r}, {self.diverted!r}, "
            f"{self.late_aircraft_delay!r})"
        )


class AirportImpactResult:
    """Stores the connectivity impact of removing one airport."""

    airport_code: str
    baseline_components: int
    new_components: int
    baseline_largest_component: int
    new_largest_component: int
    criticality_score: float

    def __init__(self, airport_code: str, baseline_components: int,
                 new_components: int, baseline_largest_component: int,
                 new_largest_component: int, criticality_score: float) -> None:
        """Initialize this airport impact result."""
        self.airport_code = airport_code.strip().upper()
        self.baseline_components = baseline_components
        self.new_components = new_components
        self.baseline_largest_component = baseline_largest_component
        self.new_largest_component = new_largest_component
        self.criticality_score = criticality_score

        if len(self.airport_code) != 3:
            raise ValueError('airport_code must be a 3-letter airport code.')

        if self.baseline_components < 0 or self.new_components < 0:
            raise ValueError('Component counts must be non-negative.')

        if self.baseline_largest_component < 0 or self.new_largest_component < 0:
            raise ValueError('Largest component sizes must be non-negative.')

        if self.criticality_score < 0:
            raise ValueError('criticality_score must be non-negative.')

    def __repr__(self) -> str:
        """Return a string representation of this result."""
        return (
            f"AirportImpactResult({self.airport_code!r}, "
            f"{self.baseline_components!r}, {self.new_components!r}, "
            f"{self.baseline_largest_component!r}, "
            f"{self.new_largest_component!r}, {self.criticality_score!r})"
        )


class SimulationResult:
    """Stores the result of one delay-propagation simulation.

    Instance Attributes:
    - scenario:
        the disruption scenario that was run
    - injected_flight_ids:
        flights directly hit by the scenario
    - delay_by_flight:
        final simulated delay for each affected flight
    - predecessor:
        maps a delayed flight to the previous delayed flight in its chain
    - total_delay:
        total simulated delay over all affected flights
    - propagated_count:
        number of flights affected beyond the directly disrupted ones
    - longest_chain:
        one longest propagation chain as a list of flight IDs
    """

    scenario: DisruptionScenario
    injected_flight_ids: set[str]
    delay_by_flight: dict[str, int]
    predecessor: dict[str, Optional[str]]
    total_delay: int
    propagated_count: int
    longest_chain: list[str]

    def __init__(self, scenario: DisruptionScenario) -> None:
        """Initialize this simulation result with empty/default values."""
        self.scenario = scenario
        self.injected_flight_ids = set()
        self.delay_by_flight = {}
        self.predecessor = {}
        self.total_delay = 0
        self.propagated_count = 0
        self.longest_chain = []

    def recompute_summary_fields(self) -> None:
        """Recompute total_delay and propagated_count from stored results.

        >>> scenario = DisruptionScenario('ATL', 600, 900, 60)
        >>> result = SimulationResult(scenario)
        >>> result.injected_flight_ids = {'A'}
        >>> result.delay_by_flight = {'A': 60, 'B': 25, 'C': 10}
        >>> result.recompute_summary_fields()
        >>> result.total_delay
        95
        >>> result.propagated_count
        2
        """
        self.total_delay = sum(self.delay_by_flight.values())
        self.propagated_count = len(
            [flight_id for flight_id in self.delay_by_flight
             if flight_id not in self.injected_flight_ids]
        )

    def __repr__(self) -> str:
        """Return a string representation of this result."""
        return (
            f"SimulationResult({self.scenario!r}, {self.injected_flight_ids!r}, "
            f"{self.delay_by_flight!r}, {self.predecessor!r}, "
            f"{self.total_delay!r}, {self.propagated_count!r}, "
            f"{self.longest_chain!r})"
        )


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['datetime', 'typing', 'utils'],
        'allowed-io': [],
        'max-line-length': 120,
        'disable': ['R0913', 'R0902', 'R0914']
    })
