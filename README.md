# Airport Disruption and Flight Delay Analyzer

Python/Plotly project that models U.S. airport connectivity, ranks critical airports using graph algorithms, and simulates cascading flight delays.

This project uses real U.S. domestic flight data from the Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance dataset. It models airports as vertices, routes as edges, and aircraft schedules as ordered flight sequences to study how airport disruptions affect the broader flight network.

## Project Question

**Which airports cause the greatest network-wide impact when disrupted, and how do flight delays propagate across aircraft schedules?**

## Overview

Modern air travel operates as a highly connected network. A disruption at one airport can affect flights elsewhere because aircraft often operate several flights in sequence throughout the day. If one flight arrives late and there is not enough turnaround time before the aircraft’s next scheduled departure, the delay can carry forward into later flights.

This project studies that problem from two perspectives:

1. **Airport network connectivity**
   - Builds an airport graph where airports are vertices and routes are edges.
   - Removes airports one at a time to simulate severe disruptions.
   - Measures how much the network fragments after each removal.
   - Ranks airports using a computed criticality score.

2. **Delay propagation**
   - Groups flights by aircraft tail number.
   - Sorts each aircraft’s flights chronologically.
   - Applies a disruption scenario at a chosen airport and time window.
   - Propagates delays forward through later flights when scheduled turnaround time is not enough to absorb the delay.

The program also compares simulated delays against actual observed departure delays in the dataset and generates interactive Plotly visualizations.

## Features

- Cleans and filters real BTS flight data.
- Converts flight records into custom `Flight` objects.
- Builds a custom undirected airport connectivity graph.
- Computes connected components and largest connected component sizes.
- Ranks airports by network criticality.
- Simulates cascading delay propagation through aircraft rotations.
- Supports both default and custom disruption scenarios.
- Compares simulated delays with actual delay data.
- Creates interactive Plotly bar charts and geographic route maps.

## Repository Structure

```text
airport-disruption-delay-analyzer/
│
├── README.md
├── requirements.txt
├── main.py
│
├── airport_graph.py
├── airport_info.py
├── data_loader.py
├── delay_comparison.py
├── delay_simulation.py
├── models.py
├── preprocess_raw_data.py
├── utils.py
├── visualization.py
│
└── datasets.zip
```

## Dataset

The project uses the BTS Reporting Carrier On-Time Performance dataset for domestic U.S. flights.

The included `datasets.zip` file contains both:

- the original raw dataset used by the project, and
- the cleaned dataset used for analysis.

The program can use the cleaned dataset directly if it is available. If the cleaned dataset is not available, the program can generate it from the raw dataset as part of the main workflow.

The final analysis focuses on flights from **January 1 to January 5, 2025**. This keeps runtime manageable while still providing enough flights to build a meaningful airport network and simulate delay cascades.

The cleaned dataset keeps the columns needed for the graph analysis and delay simulation, including:

- flight date,
- carrier,
- aircraft tail number,
- flight number,
- origin airport,
- destination airport,
- scheduled departure time,
- scheduled arrival time,
- actual departure delay,
- actual arrival delay,
- cancellation and diversion indicators,
- late aircraft delay.

## Setup Instructions

### 1. Download the repository

Download this repository as a ZIP file from GitHub, or clone it using:

```bash
git clone https://github.com/TaimoorK700/airport-disruption-delay-analyzer.git
cd airport-disruption-delay-analyzer
```

### 2. Extract the dataset

Extract `datasets.zip`.

After extracting it, place the dataset files in the same folder as `main.py`.

The folder should look roughly like this:

```text
main.py
requirements.txt
airport_graph.py
airport_info.py
data_loader.py
delay_comparison.py
delay_simulation.py
models.py
preprocess_raw_data.py
utils.py
visualization.py
T_ON_TIME_REPORTING.csv
flights_clean.csv
```

The exact dataset filenames may depend on the extracted zip file, but the important point is that the dataset files should be at the same level as `main.py`, not inside a separate subfolder.

### 3. Install dependencies

This project requires Python 3.

Install the required external libraries with:

```bash
pip install -r requirements.txt
```

### 4. Run the program

Run:

```bash
python main.py
```

When the program runs, it will:

1. generate or load the cleaned dataset,
2. convert rows into `Flight` objects,
3. build the airport connectivity graph,
4. compute and display airport criticality rankings,
5. ask the user to choose a default or custom disruption scenario,
6. run the delay propagation simulation,
7. compare simulated delays to actual observed delays,
8. open interactive Plotly visualizations.

## Default Scenario

In the default mode, the program automatically selects the highest-ranked airport by criticality score and applies a predefined disruption scenario.

In testing, the default scenario selected Dallas/Fort Worth International Airport (DFW) and simulated a disruption from 14:00 to 18:00 with an initial delay of 60 minutes.

The default scenario produced:

- 199 directly delayed flights,
- 1,538 additional flights delayed through propagation,
- 120,248 total simulated delay minutes,
- a longest delay chain of 7 consecutive flights.

When compared against observed delays, the default scenario produced:

- 1,365 flights included in the comparison,
- mean absolute error of 107.7 minutes,
- median absolute error of 60.0 minutes,
- 8.0% of predictions within 15 minutes of the actual delay.

## Custom Scenario

The program also supports custom disruption scenarios.

The user can choose:

- airport code,
- disruption start time,
- disruption end time,
- initial delay in minutes,
- optional target date.

For example, a custom scenario at Hartsfield-Jackson Atlanta International Airport (ATL) from 08:00 to 12:00 with a 60-minute initial delay produced:

- 1,092 directly delayed flights,
- 1,856 additional propagated flights,
- 178,522 total simulated delay minutes,
- a longest delay chain of 7 consecutive flights.

In the comparison against observed delays, this scenario produced:

- 1,868 flights included in the comparison,
- mean absolute error of 81.9 minutes,
- median absolute error of 60.0 minutes,
- 15.5% of predictions within 15 minutes of the actual delay.

## Visualizations

The project uses Plotly to create interactive visualizations.

These include:

- a bar chart of airport criticality rankings,
- a North America route network map,
- a U.S.-focused route network map.

The maps show airports as markers and routes as lines. Users can hover over airports to inspect airport names, airport codes, and criticality information. The figures also support zooming and panning, which makes it easier to explore dense route networks.

## Main Files

### `main.py`

Coordinates the full project workflow from preprocessing to graph analysis, simulation, comparison, and visualization.

### `preprocess_raw_data.py`

Filters and cleans the raw BTS dataset. It removes unusable rows, standardizes values, and keeps the columns needed by the project.

### `data_loader.py`

Loads cleaned flight data and converts each row into a `Flight` object.

### `models.py`

Defines the core data classes used by the program, including flight records, disruption scenarios, simulation results, and airport impact results.

### `airport_graph.py`

Implements the custom airport graph. It builds the network, computes connected components, removes airports, and ranks airports by criticality.

### `delay_simulation.py`

Simulates how delays spread across aircraft schedules using tail numbers and turnaround buffers.

### `delay_comparison.py`

Compares simulated delays against actual observed departure delays and computes error statistics.

### `airport_info.py`

Stores airport names and geographic coordinates used for map visualizations.

### `visualization.py`

Creates Plotly charts and maps for airport criticality rankings and route network visualizations.

### `utils.py`

Contains helper functions used across the project.

## Technologies Used

- Python
- Plotly
- Custom graph data structures
- CSV data processing
- Schedule-based simulation

## Limitations

This project is best understood as an explanatory simulation rather than a precise real-world flight delay forecasting tool.

Some limitations include:

- The graph is undirected and unweighted.
- The dataset only covers a limited time period.
- The delay propagation model mainly follows aircraft rotations.
- The simulation does not model every real-world cause of delay, such as weather, air traffic control restrictions, crew scheduling, gate availability, maintenance, passenger connections, or airline rescheduling decisions.
- The criticality score focuses on graph fragmentation and does not fully capture traffic volume, passenger volume, route frequency, or operational importance.

For example, some major airports may not appear as highly critical under the current score if removing them does not dramatically split the graph into disconnected components. A more advanced version could combine connectivity loss with traffic volume, weighted degree, or betweenness-style measures.

## Future Improvements

Possible future improvements include:

- using a directed graph to better represent route direction,
- using a weighted graph where edges represent flight frequency or passenger volume,
- improving the airport criticality score,
- incorporating airport-specific congestion or weather effects,
- modelling crew and passenger connection constraints,
- using a larger dataset over a longer time period,
- improving the predictive accuracy of the delay simulation.

## Authors

- Taimoor Khawaja
- Muhammad Mohid Khan
- Rayaan Wasay Iftikhar

## Acknowledgements

This project uses data from the U.S. Bureau of Transportation Statistics Reporting Carrier On-Time Performance dataset and interactive visualization tools from Plotly.

## References

- Bureau of Transportation Statistics, Reporting Carrier On-Time Performance Dataset: https://www.transtats.bts.gov/
- Bureau of Transportation Statistics, Field Definitions: https://www.transtats.bts.gov/Fields.asp
- Federal Aviation Administration, Delay Propagation: https://aspm.faa.gov/aspmhelp/index/Delay_Propagation.html
- Plotly Python Documentation: https://plotly.com/python/
