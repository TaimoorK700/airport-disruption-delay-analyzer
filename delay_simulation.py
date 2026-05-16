"""CSC111 Project 2: delay propagation simulation.

This module contains the core simulation logic for modelling how an initial
flight delay can spread through later flights using aircraft tail-number
rotations.

It includes helper functions for identifying directly disrupted flights,
computing outgoing delay after turnaround time, simulating delay propagation
through one rotation, and summarizing the overall simulation result.
"""
from __future__ import annotations

from models import DisruptionScenario, Flight, SimulationResult
from data_loader import group_flights_by_tail


def compute_outgoing_delay(current_delay: int, turnaround_buffer: int) -> int:
    """Return the delay passed from one flight to the next.

    >>> compute_outgoing_delay(80, 30)
    50
    >>> compute_outgoing_delay(20, 30)
    0
    >>> compute_outgoing_delay(30, 30)
    0
    """
    return max(0, current_delay - turnaround_buffer)


def find_directly_disrupted_flights(flights: list[Flight],
                                    scenario: DisruptionScenario) -> list[Flight]:
    """Return the flights directly hit by the disruption scenario.
    """
    disrupted = []

    for flight in flights:
        if flight.matches_scenario(scenario):
            disrupted.append(flight)

    return disrupted


def build_tail_rotations(flights: list[Flight]) -> dict[str, list[Flight]]:
    """Return aircraft rotations keyed by tail number.

    Each list should be in chronological order by absolute departure time.
    """
    grouped = group_flights_by_tail(flights)
    rotations = {}

    for tail_num in grouped:
        if tail_num != 'UNKNOWN':
            rotations[tail_num] = sorted(grouped[tail_num],
                                         key=lambda f: f.dep_time_abs)

    return rotations


def simulate_single_rotation(rotation: list[Flight],
                             scenario: DisruptionScenario,
                             result: SimulationResult) -> None:
    """Update result by simulating delay propagation on one aircraft rotation.

    The rotation list must already be sorted in chronological order.
    """
    carry_delay = 0
    incoming_predecessor = None

    for i in range(len(rotation)):
        current = rotation[i]

        if current.matches_scenario(scenario):
            injected_delay = scenario.initial_delay_minutes
            result.injected_flight_ids.add(current.flight_id)
        else:
            injected_delay = 0

        final_delay = max(carry_delay, injected_delay)

        if final_delay > 0:
            result.delay_by_flight[current.flight_id] = final_delay
            result.total_delay += final_delay

            if carry_delay > 0 and incoming_predecessor is not None:
                result.predecessor[current.flight_id] = incoming_predecessor
            elif current.flight_id not in result.predecessor:
                result.predecessor[current.flight_id] = None

        if i < len(rotation) - 1:
            next_flight = rotation[i + 1]
            buffer = current.turnaround_buffer(next_flight)
            outgoing_delay = compute_outgoing_delay(final_delay, buffer)

            if outgoing_delay > 0:
                carry_delay = outgoing_delay
                incoming_predecessor = current.flight_id
            else:
                carry_delay = 0
                incoming_predecessor = None


def reconstruct_longest_chain(predecessor: dict[str, str | None]) -> list[str]:
    """Return one longest propagation chain from the predecessor dictionary.

    >>> reconstruct_longest_chain({})
    []
    """
    if predecessor == {}:
        return []

    longest_chain = []

    for flight_id in predecessor:
        chain = []
        current = flight_id

        while current is not None:
            chain.append(current)
            current = predecessor.get(current)

        chain.reverse()

        if len(chain) > len(longest_chain):
            longest_chain = chain

    return longest_chain


def run_delay_simulation(flights: list[Flight],
                         scenario: DisruptionScenario) -> SimulationResult:
    """Run the full delay simulation.
    """
    result = SimulationResult(scenario)
    rotations = build_tail_rotations(flights)

    for tail_num in rotations:
        simulate_single_rotation(rotations[tail_num], scenario, result)

    result.propagated_count = len(result.delay_by_flight) - len(result.injected_flight_ids)
    result.longest_chain = reconstruct_longest_chain(result.predecessor)

    return result


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['models', 'data_loader'],
        'allowed-io': [],
        'max-line-length': 120,
        'disable': ['C9103', 'E9952']
    })
