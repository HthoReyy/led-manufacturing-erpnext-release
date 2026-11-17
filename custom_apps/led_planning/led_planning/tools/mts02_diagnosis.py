"""Exploratory single-factor checks on the preserved MTS-01 holdout; no posting."""
import copy
import csv
import json
from pathlib import Path
from unittest.mock import patch

from led_planning.engine.forecasting import validate_daily
from led_planning.engine.manufacturing_simulator import scenario_definitions
from led_planning.tools import run_mts_experiment as experiment


def main():
    old = experiment.OLD
    master = json.loads((old / 'P08-RESUME-08/master_snapshot.json').read_text())
    paths = json.loads((old / 'P08-RESUME-10/holdout/forecast_paths.json').read_text())
    with (old / 'P08-RESUME-10/holdout/synthetic_led_daily.csv').open() as source:
        series = validate_daily(list(csv.DictReader(source)))
    output = []
    # Single-factor exploratory contrasts, shared input paths and actual demand.
    for setting in ('baseline', 'fg_opening_100', 'chip_lead_7', 'driver_capacity_10pct'):
        current = copy.deepcopy(master)
        scenarios = scenario_definitions(current)
        scenario = copy.deepcopy(scenarios['S1_normal'])
        if setting == 'fg_opening_100':
            for item, info in current['items'].items():
                if info.get('category') == 'FG':
                    scenario['opening_inventory'][item] = '100'
        elif setting == 'chip_lead_7':
            current['items']['RM-LED-CHIP-3030']['lead_time_days'] = 7
        elif setting == 'driver_capacity_10pct':
            scenario = copy.deepcopy(scenarios['S4_capacity_bottleneck'])
        with patch.object(experiment, 'scenario_definitions', return_value={'sensitivity': scenario}):
            for method in ('wls', 'ppc_wls'):
                metrics, _ = experiment.run_one(current, series, paths, method, 'sensitivity', 'lost_sales')
                output.append({'setting': setting, **metrics})
    dest = Path.home() / 'led_planning_artifacts/mts02_exploratory_sensitivity.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({'status': 'exploratory', 'seed': 20261110,
        'note': 'Previously inspected holdout; no tuning or fresh-replication claim. One factor at a time.',
        'metrics': output}, indent=2) + '\n')
    print(json.dumps({'output': str(dest), 'trajectories': len(output)}))


if __name__ == '__main__':
    main()
