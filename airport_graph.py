"""CSC111 Project 2: airport graph and connectivity analysis.

This module contains the graph-based computations for the airport
connectivity portion of the project.

The airport network is represented as an undirected graph where
each airport is a vertex and each observed route between two
distinct airports is an edge.
"""
from __future__ import annotations

from models import AirportImpactResult, Flight


class _Vertex:
    """A vertex in an airport graph.

    Instance Attributes:
        - item:
            The airport code stored in this vertex.
        - neighbours:
            The vertices that are adjacent to this vertex.

    Representation Invariants:
        - self.item != ''
        - self not in self.neighbours
        - all(self in u.neighbours for u in self.neighbours)
    """
    item: str
    neighbours: set[_Vertex]

    def __init__(self, item: str, neighbours: set[_Vertex]) -> None:
        """Initialize a new vertex with the given item and neighbours.

        Preconditions:
            - item != ''
        """
        self.item = item
        self.neighbours = neighbours

    def degree(self) -> int:
        """Return the degree of this vertex.

        The degree is the number of distinct neighbouring vertices.

        >>> v = _Vertex('ATL', set())
        >>> u1 = _Vertex('JFK', set())
        >>> u2 = _Vertex('BOS', set())
        >>> v.neighbours.add(u1)
        >>> v.neighbours.add(u2)
        >>> v.degree()
        2
        """
        return len(self.neighbours)

    def check_connected(self, target_item: str, visited: set[_Vertex]) -> bool:
        """Return whether this vertex is connected to target_item.

        Preconditions:
            - target_item != ''
            - self not in visited

        >>> a = _Vertex('A', set())
        >>> b = _Vertex('B', set())
        >>> c = _Vertex('C', set())
        >>> a.neighbours.add(b)
        >>> b.neighbours.add(a)
        >>> b.neighbours.add(c)
        >>> c.neighbours.add(b)
        >>> a.check_connected('C', set())
        True
        >>> a.check_connected('D', set())
        False
        """
        if target_item == self.item:
            return True
        else:
            visited.add(self)
            for u in self.neighbours:
                if u not in visited and u.check_connected(target_item, visited):
                    return True

            return False

    def get_connected_items(self, visited: set[_Vertex]) -> set[str]:
        """Return all airport codes in the connected component containing self.

        Preconditions:
            - self not in visited

        >>> a = _Vertex('A', set())
        >>> b = _Vertex('B', set())
        >>> c = _Vertex('C', set())
        >>> a.neighbours.add(b)
        >>> b.neighbours.add(a)
        >>> b.neighbours.add(c)
        >>> c.neighbours.add(b)
        >>> a.get_connected_items(set()) == {'A', 'B', 'C'}
        True
        """
        visited.add(self)
        connected = {self.item}

        for u in self.neighbours:
            if u not in visited:
                connected.update(u.get_connected_items(visited))

        return connected


class AirportGraph:
    """An undirected graph where vertices are airports.

    Representation Invariants:
        - all(item == self._vertices[item].item for item in self._vertices)
        - all(neighbour.item in self._vertices
              for vertex in self._vertices.values()
              for neighbour in vertex.neighbours)
        - all(vertex in neighbour.neighbours
              for vertex in self._vertices.values()
              for neighbour in vertex.neighbours)
        - all(vertex not in vertex.neighbours
              for vertex in self._vertices.values())

    Private Instance Attributes:
        - _vertices:
            A collection of the vertices contained in this graph.
            Maps airport code to _Vertex object.
    """
    _vertices: dict[str, _Vertex]

    def __init__(self) -> None:
        """Initialize an empty airport graph (no vertices or edges).

        >>> g = AirportGraph()
        >>> g._vertices
        {}
        """
        self._vertices = {}

    def add_airport(self, code: str) -> None:
        """Add a vertex with the given airport code to this graph.

        The new vertex is not adjacent to any other vertices.

        Do nothing if code is already in this graph.

        Preconditions:
            - code != ''

        >>> g = AirportGraph()
        >>> g.add_airport('ATL')
        >>> 'ATL' in g._vertices
        True
        >>> g._vertices['ATL'].item
        'ATL'
        """
        if code not in self._vertices:
            self._vertices[code] = _Vertex(code, set())

    def add_route(self, origin: str, destination: str) -> None:
        """Add an undirected edge between the given airports in this graph.

        If either airport does not yet appear as a vertex in this graph,
        add it first.

        Preconditions:
            - origin != ''
            - destination != ''

        >>> g = AirportGraph()
        >>> g.add_route('ATL', 'JFK')
        >>> g.adjacent('ATL', 'JFK')
        True
        >>> g.adjacent('JFK', 'ATL')
        True

        """
        if origin not in self._vertices:
            self.add_airport(origin)

        if destination not in self._vertices:
            self.add_airport(destination)

        if origin == destination:
            return

        v1 = self._vertices[origin]
        v2 = self._vertices[destination]

        v1.neighbours.add(v2)
        v2.neighbours.add(v1)

    def adjacent(self, item1: str, item2: str) -> bool:
        """Return whether item1 and item2 are adjacent airports in this graph.

        Return False if item1 or item2 do not appear as vertices in this graph.

        >>> g = AirportGraph()
        >>> g.add_airport('BOS')
        >>> g.add_airport('LAX')
        >>> g.add_route('ATL', 'JFK')
        >>> g.adjacent('ATL', 'JFK')
        True
        >>> g.adjacent('ATL', 'BOS')
        False
        >>> g.adjacent('ATL', 'LAX')
        False
        """
        if item1 in self._vertices and item2 in self._vertices:
            v1 = self._vertices[item1]
            return any(v2.item == item2 for v2 in v1.neighbours)
        else:
            return False

    def airports(self) -> set[str]:
        """Return the set of airport codes in this graph.

        The returned set contains the items, not the _Vertex objects.

        >>> g = AirportGraph()
        >>> g.add_airport('ATL')
        >>> g.add_airport('JFK')
        >>> g.add_route('ATL', 'JFK')
        >>> g.airports() == {'ATL', 'JFK'}
        True
        """
        airports = set()
        for item in self._vertices:
            airports.add(item)
        return airports

    def get_neighbours(self, item: str) -> set[str]:
        """Return a set of the neighbours of the given airport code.

        The airport codes are returned, not the _Vertex objects.

        Raise a ValueError if item does not appear as a vertex in this graph.

        >>> g = AirportGraph()
        >>> g.add_route('ATL', 'JFK')
        >>> g.add_route('ATL', 'BOS')
        >>> g.get_neighbours('ATL') == {'JFK', 'BOS'}
        True
        """
        if item not in self._vertices:
            raise ValueError

        airports = set()
        v1 = self._vertices[item]
        for connected_airport in v1.neighbours:
            airports.add(connected_airport.item)
        return airports

    def degree(self, item: str) -> int:
        """Return the degree of the vertex corresponding to the given airport.

        Raise a ValueError if item does not appear as a vertex in this graph.

        >>> g = AirportGraph()
        >>> g.add_airport('ATL')
        >>> g.add_airport('JFK')
        >>> g.add_airport('BOS')
        >>> g.add_route('ATL', 'JFK')
        >>> g.degree('ATL')
        1
        >>> g.degree('BOS')
        0
        """
        if item not in self._vertices:
            raise ValueError

        v1 = self._vertices[item]
        return v1.degree()

    def edge_count(self) -> int:
        """Return the number of undirected edges in this graph.

        >>> g = AirportGraph()
        >>> g.add_route('ATL', 'JFK')
        >>> g.add_route('ATL', 'BOS')
        >>> g.edge_count()
        2
        >>> AirportGraph().edge_count()
        0
        """
        total = 0
        for vertex in self._vertices.values():
            total += vertex.degree()

        return total // 2

    def reachable_from(self, start: str) -> set[str]:
        """Return all airports reachable from start.

        Raise a ValueError if start does not appear as a vertex in this graph.

        >>> g = AirportGraph()
        >>> g.add_route('A', 'B')
        >>> g.add_route('B', 'C')
        >>> g.add_airport('D')
        >>> g.reachable_from('A') == {'A', 'B', 'C'}
        True
        >>> g.reachable_from('D') == {'D'}
        True
        """
        if start not in self._vertices:
            raise ValueError
        else:
            start_vertex = self._vertices[start]
            return start_vertex.get_connected_items(set())

    def connected_components(self) -> list[set[str]]:
        """Return the connected components of this graph.

        The order of the returned components does not matter.

        >>> g = AirportGraph()
        >>> g.add_route('A', 'B')
        >>> g.add_airport('C')
        >>> components = g.connected_components()
        >>> {frozenset(component) for component in components} == {frozenset({'A', 'B'}), frozenset({'C'})}
        True
        """
        visited = set()
        components = []

        for vertex in self._vertices.values():
            if vertex not in visited:
                component = vertex.get_connected_items(visited)
                components.append(component)

        return components

    def largest_component_size(self) -> int:
        """Return the size of the largest connected component in this graph.

        Return 0 if this graph is empty.

        >>> g = AirportGraph()
        >>> g.add_route('A', 'B')
        >>> g.add_airport('C')
        >>> g.largest_component_size()
        2
        >>> AirportGraph().largest_component_size()
        0
        """
        temp = self.connected_components()
        max_length = 0
        for item in temp:
            if len(item) > max_length:
                max_length = len(item)
        return max_length

    def copy_without_airport(self, code: str) -> AirportGraph:
        """Return a new graph with the given airport removed.

        The returned graph contains all airports except code and all edges not
        incident to code.

        Raise a ValueError if code does not appear as a vertex in this graph.

        >>> g = AirportGraph()
        >>> g.add_route('ATL', 'JFK')
        >>> g.add_route('JFK', 'BOS')
        >>> h = g.copy_without_airport('JFK')
        >>> h.airports() == {'ATL', 'BOS'}
        True
        >>> h.edge_count()
        0
        >>> g.airports() == {'ATL', 'JFK', 'BOS'}
        True
        """
        if code not in self._vertices:
            raise ValueError

        temp_graph = AirportGraph()

        for item in self._vertices:
            if item == code:
                continue
            temp_graph.add_airport(item)

        for item in self._vertices:
            if item == code:
                continue

            v1 = self._vertices[item]
            for neighbor in v1.neighbours:
                neighbor_code = neighbor.item

                if neighbor_code == code:
                    continue

                # Prevent adding the same undirected edge twice
                if item < neighbor_code:
                    temp_graph.add_route(item, neighbor_code)

        return temp_graph


def build_airport_graph(flights: list[Flight]) -> AirportGraph:
    """Build and return an airport graph from the given flights.

    Each valid, non-cancelled, non-diverted flight contributes one undirected
    edge between its origin and destination airports.

    Preconditions:
        - all(f.origin != '' and f.destination != '' for f in flights)

    >>> from datetime import date
    >>> flights = [
    ...     Flight('1', date(2025, 1, 1), 'AA', 'N1', '101',
    ...            'ATL', 'JFK', 600, 720, 600, 720,
    ...            0, 0, False, False, 0),
    ...     Flight('2', date(2025, 1, 1), 'AA', 'N2', '102',
    ...            'JFK', 'BOS', 800, 900, 800, 900,
    ...            0, 0, False, False, 0)
    ... ]
    >>> g = build_airport_graph(flights)
    >>> g.airports() == {'ATL', 'JFK', 'BOS'}
    True
    >>> g.edge_count()
    2
    """
    temp_graph = AirportGraph()
    for flight in flights:
        if flight.cancelled is False and flight.diverted is False:
            origin = flight.origin
            destination = flight.destination
            temp_graph.add_route(origin, destination)
    return temp_graph


def compute_criticality_score(baseline_components: int,
                              new_components: int,
                              baseline_largest_component: int,
                              new_largest_component: int) -> float:
    """Return a simple criticality score for an airport removal.

    This function compares the structure of the graph before and after
    removing an airport. It measures how much the connectivity of the graph
    changes due to the removal.

    The variables represent:
    - baseline_components:
        the number of connected components before removing the airport
    - new_components:
        the number of connected components after removing the airport
    - baseline_largest_component:
        the size of the largest connected component before removal
    - new_largest_component:
        the size of the largest connected component after removal

    We use these values to compare the graph before and after the change
    (removing an airport) to determine how much impact that airport had
    on connectivity.

    A larger score means the removal caused a bigger negative effect on the
    graph (e.g., breaking it into more pieces or shrinking the main connected
    component). A smaller score means the airport had little impact.

    Preconditions:
        - baseline_components >= 0
        - new_components >= 0
        - baseline_largest_component >= 0
        - new_largest_component >= 0

    >>> compute_criticality_score(1, 3, 50, 32)
    20.0
    >>> compute_criticality_score(2, 2, 10, 10)
    0.0
    """
    component_increase = new_components - baseline_components
    largest_component_loss = baseline_largest_component - new_largest_component
    return float(component_increase + largest_component_loss)


def compute_airport_impact(graph: AirportGraph,
                           airport_code: str) -> AirportImpactResult:
    """Return the connectivity impact of removing airport_code from graph.

    The returned AirportImpactResult stores baseline metrics, new metrics after
    removal, and the resulting criticality score.

    Preconditions:
        - airport_code in graph._vertices

    >>> g = AirportGraph()
    >>> g.add_route('ATL', 'JFK')
    >>> g.add_route('JFK', 'BOS')
    >>> impact = compute_airport_impact(g, 'JFK')
    >>> impact.airport_code
    'JFK'
    >>> impact.baseline_components
    1
    >>> impact.new_components
    2
    >>> impact.criticality_score > 0
    True
    """
    baseline_components = len(graph.connected_components())
    baseline_largest_component = graph.largest_component_size()

    new_graph = graph.copy_without_airport(airport_code)

    new_components = len(new_graph.connected_components())
    new_largest_component = new_graph.largest_component_size()

    score = compute_criticality_score(
        baseline_components,
        new_components,
        baseline_largest_component,
        new_largest_component
    )

    return AirportImpactResult(
        airport_code,
        baseline_components,
        new_components,
        baseline_largest_component,
        new_largest_component,
        score
    )


def rank_airport_criticality(graph: AirportGraph) -> list[AirportImpactResult]:
    """Return all airports ranked from most critical to least critical.

    The returned list is sorted in descending order by criticality_score.

    >>> g = AirportGraph()
    >>> g.add_route('ATL', 'JFK')
    >>> g.add_route('JFK', 'BOS')
    >>> ranked = rank_airport_criticality(g)
    >>> len(ranked)
    3
    >>> ranked[0].criticality_score >= ranked[-1].criticality_score
    True
    """
    codes = graph.airports()
    impacts = []

    for code in codes:
        impact = compute_airport_impact(graph, code)
        impacts.append(impact)

    impacts.sort(key=lambda impact: impact.criticality_score, reverse=True)
    return impacts


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['models'],
        'allowed-io': [],
        'max-line-length': 120
    })
