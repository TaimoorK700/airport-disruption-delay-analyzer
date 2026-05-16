"""CSC111 Project 2: visualization functions.

This module contains the Plotly-based visualization functions used to display
airport criticality rankings and the airport network on maps.
"""
from __future__ import annotations

import plotly.graph_objects as go

from airport_graph import AirportGraph
from airport_info import airport_coordinates, format_airport, short_airport_label
from models import AirportImpactResult, Flight


CONTIGUOUS_US_LAT_RANGE = (24.0, 50.5)
CONTIGUOUS_US_LON_RANGE = (-125.0, -66.0)


def _top_impacts(impacts: list[AirportImpactResult],
                 limit: int = 10) -> list[AirportImpactResult]:
    """Return the top <limit> airport impacts by criticality score.

    The returned list is sorted in descending order by criticality_score.
    """
    sorted_impacts = impacts.copy()
    sorted_impacts.sort(key=lambda impact: impact.criticality_score, reverse=True)
    return sorted_impacts[:limit]


def _airport_hover_text(impact: AirportImpactResult) -> str:
    """Return formatted hover text for one airport impact result."""
    airport_label = format_airport(impact.airport_code)
    return (
        f"Airport: {airport_label}<br>"
        f"Criticality score: {impact.criticality_score}<br>"
        f"Connected pieces before removal: {impact.baseline_components}<br>"
        f"Connected pieces after removal: {impact.new_components}<br>"
        f"Largest connected group before removal: {impact.baseline_largest_component}<br>"
        f"Largest connected group after removal: {impact.new_largest_component}"
    )


def make_airport_ranking_figure(impacts: list[AirportImpactResult]) -> go.Figure:
    """Return a Plotly bar chart of the most critical airports."""
    top = _top_impacts(impacts, 10)

    airport_labels = [short_airport_label(impact.airport_code) for impact in top]
    criticality_scores = [impact.criticality_score for impact in top]
    hover_texts = [_airport_hover_text(impact) for impact in top]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=airport_labels,
        y=criticality_scores,
        hovertext=hover_texts,
        hoverinfo='text'
    ))

    fig.update_layout(
        title='Airports Whose Disruption Hurts the Network Most',
        xaxis_title='Airport',
        yaxis_title='Criticality Score'
    )

    return fig


def _build_route_counts(flights: list[Flight]) -> dict[tuple[str, str], int]:
    """Return counts of observed undirected routes in flights.

    Cancelled and diverted flights are ignored.
    """
    route_counts = {}

    for flight in flights:
        if flight.cancelled or flight.diverted:
            continue
        if flight.origin == flight.destination:
            continue

        route = tuple(sorted((flight.origin, flight.destination)))
        if route in route_counts:
            route_counts[route] += 1
        else:
            route_counts[route] = 1

    return route_counts


def _build_airport_flight_counts(flights: list[Flight]) -> tuple[dict[str, int], dict[str, int]]:
    """Return (departures_by_airport, arrivals_by_airport) from valid flights."""
    departures = {}
    arrivals = {}

    for flight in flights:
        if flight.cancelled or flight.diverted:
            continue

        if flight.origin in departures:
            departures[flight.origin] += 1
        else:
            departures[flight.origin] = 1

        if flight.destination in arrivals:
            arrivals[flight.destination] += 1
        else:
            arrivals[flight.destination] = 1

    return departures, arrivals


def _scale_marker_sizes(values: list[float],
                        min_size: float = 10.0,
                        max_size: float = 26.0) -> list[float]:
    """Return marker sizes scaled into [min_size, max_size]."""
    if values == []:
        return []

    smallest = min(values)
    largest = max(values)

    if smallest == largest:
        return [0.5 * (min_size + max_size) for _ in values]

    scaled = []
    for value in values:
        fraction = (value - smallest) / (largest - smallest)
        scaled.append(min_size + fraction * (max_size - min_size))

    return scaled


def _route_line_width(count: int, max_count: int) -> float:
    """Return a subtle line width for a route with the given count."""
    if max_count <= 1:
        return 0.35
    return 0.15 + 0.95 * (count / max_count)


def _normalized_airport_coordinates(code: str) -> tuple[float, float] | None:
    """Return validated numeric coordinates for code, if available."""
    coords = airport_coordinates(code)
    if coords is None:
        return None

    lat, lon = coords

    try:
        lat_float = float(lat)
        lon_float = float(lon)
    except (TypeError, ValueError):
        return None

    if not (-90.0 <= lat_float <= 90.0 and -180.0 <= lon_float <= 180.0):
        return None

    return lat_float, lon_float


def _is_contiguous_us_coordinate(lat: float, lon: float) -> bool:
    """Return whether the point lies in the contiguous U.S. bounding box."""
    return (CONTIGUOUS_US_LAT_RANGE[0] <= lat <= CONTIGUOUS_US_LAT_RANGE[1]
            and CONTIGUOUS_US_LON_RANGE[0] <= lon <= CONTIGUOUS_US_LON_RANGE[1])


def _should_draw_route(coords_1: tuple[float, float],
                       coords_2: tuple[float, float],
                       hide_non_mainland_routes: bool) -> bool:
    """Return whether a route should be drawn on the chosen map."""
    if not hide_non_mainland_routes:
        return True

    lat_1, lon_1 = coords_1
    lat_2, lon_2 = coords_2

    return (_is_contiguous_us_coordinate(lat_1, lon_1)
            and _is_contiguous_us_coordinate(lat_2, lon_2))


def _make_airport_map_figure(graph: AirportGraph,
                             flights: list[Flight],
                             impacts: list[AirportImpactResult],
                             *,
                             title: str,
                             scope: str,
                             projection_type: str,
                             hide_non_mainland_routes: bool,
                             route_opacity: float,
                             note_text: str | None) -> go.Figure:
    """Return one airport network map figure with the given settings."""
    fig = go.Figure()

    impact_by_code = {}
    for impact in impacts:
        impact_by_code[impact.airport_code] = impact

    departures_by_airport, arrivals_by_airport = _build_airport_flight_counts(flights)
    route_counts = _build_route_counts(flights)

    available_airports = []
    for airport_code in sorted(graph.airports()):
        coords = _normalized_airport_coordinates(airport_code)
        if coords is not None:
            available_airports.append(airport_code)

    if available_airports == []:
        fig.update_layout(
            title=title,
            annotations=[{
                'text': 'No airport coordinates were available for the map.',
                'xref': 'paper',
                'yref': 'paper',
                'x': 0.5,
                'y': 0.5,
                'showarrow': False
            }]
        )
        return fig

    max_route_count = max(route_counts.values()) if route_counts else 1
    hidden_routes = 0

    sorted_routes = sorted(route_counts.items(), key=lambda item: item[1])

    for route, count in sorted_routes:
        airport_1, airport_2 = route
        coords_1 = _normalized_airport_coordinates(airport_1)
        coords_2 = _normalized_airport_coordinates(airport_2)

        if coords_1 is None or coords_2 is None:
            continue

        if not _should_draw_route(coords_1, coords_2, hide_non_mainland_routes):
            hidden_routes += 1
            continue

        lat_1, lon_1 = coords_1
        lat_2, lon_2 = coords_2

        fig.add_trace(go.Scattergeo(
            lon=[lon_1, lon_2],
            lat=[lat_1, lat_2],
            mode='lines',
            line={'width': _route_line_width(count, max_route_count), 'color': f'rgba(90, 90, 90, {route_opacity})'},
            hoverinfo='none',
            showlegend=False
        ))

    airport_lats = []
    airport_lons = []
    marker_values = []
    hover_texts = []

    for airport_code in available_airports:
        coords = _normalized_airport_coordinates(airport_code)
        if coords is None:
            continue

        lat, lon = coords
        impact = impact_by_code.get(airport_code)

        if impact is None:
            criticality_score = 0.0
        else:
            criticality_score = impact.criticality_score

        departures = departures_by_airport.get(airport_code, 0)
        arrivals = arrivals_by_airport.get(airport_code, 0)
        degree = graph.degree(airport_code)

        airport_lats.append(lat)
        airport_lons.append(lon)
        marker_values.append(criticality_score)
        hover_texts.append(
            f"Airport: {format_airport(airport_code)}<br>"
            f"Criticality score: {criticality_score:.2f}<br>"
            f"Connected airports: {degree}<br>"
            f"Departures: {departures}<br>"
            f"Arrivals: {arrivals}"
        )

    marker_sizes = _scale_marker_sizes(marker_values)

    fig.add_trace(go.Scattergeo(
        lon=airport_lons,
        lat=airport_lats,
        mode='markers',
        hoverinfo='text',
        text=hover_texts,
        marker=dict(
            size=marker_sizes,
            color=marker_values,
            colorscale='Reds',
            showscale=True,
            colorbar={"title": 'Criticality Score'},
            line={"width": 0.7, "color": 'black'},
            opacity=0.88
        ),
        showlegend=False
    ))

    annotations = []
    if note_text is not None and hidden_routes > 0:
        annotations.append({
            'text': note_text,
            'xref': 'paper',
            'yref': 'paper',
            'x': 0.01,
            'y': 0.01,
            'xanchor': 'left',
            'yanchor': 'bottom',
            'showarrow': False,
            'font': {'size': 11, 'color': 'gray'}
        })

    fig.update_layout(
        title=title,
        geo=dict(
            scope=scope,
            projection_type=projection_type,
            showland=True,
            landcolor='rgb(243, 243, 243)',
            showcountries=True,
            countrycolor='rgb(180, 180, 180)',
            showsubunits=True,
            subunitcolor='rgb(200, 200, 200)',
            showlakes=True,
            lakecolor='rgb(255, 255, 255)'
        ),
        annotations=annotations,
        margin={"l": 20, "r": 20, "t": 60, "b": 20}
    )

    return fig


def make_north_america_airport_map_figure(graph: AirportGraph,
                                          flights: list[Flight],
                                          impacts: list[AirportImpactResult]) -> go.Figure:
    """Return a North America map showing all airport routes."""
    return _make_airport_map_figure(
        graph,
        flights,
        impacts,
        title='Airport Network Map (North America View)',
        scope='north america',
        projection_type='natural earth',
        hide_non_mainland_routes=False,
        route_opacity=0.40,
        note_text=None
    )


def make_airport_map_figure(graph: AirportGraph,
                            flights: list[Flight],
                            impacts: list[AirportImpactResult]) -> go.Figure:
    """Return a USA-focused map with non-mainland route lines hidden."""
    return _make_airport_map_figure(
        graph,
        flights,
        impacts,
        title='Airport Network Map (USA View)',
        scope='usa',
        projection_type='albers usa',
        hide_non_mainland_routes=True,
        route_opacity=0.40,
        note_text='Routes that include states/territories outside the mainland '
                  'United States (such as Alaska and Hawaii) are hidden to reduce distortion and clutter.')


def show_figures(figures: list[go.Figure]) -> None:
    """Display all figures in the given list."""
    for fig in figures:
        fig.show()


if __name__ == '__main__':
    import doctest
    doctest.testmod()

    import python_ta
    python_ta.check_all(config={
        'extra-imports': ['airport_graph', 'airport_info', 'models', 'plotly.graph_objects'],
        'allowed-io': [],
        'max-line-length': 120,
        'disable': ['C9103', 'R0913', 'R0914', 'R0915', 'R1735']
    })
