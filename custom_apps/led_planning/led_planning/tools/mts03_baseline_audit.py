"""Audit the preserved MTS-01 baseline without altering its evidence."""
import csv
import json
from pathlib import Path
from unittest.mock import patch

from led_planning.engine.forecasting import validate_daily
from led_planning.tools import run_mts_experiment as mts
from led_planning.tools.mts03_replications import AuditedSimulator, EVIDENCE


def main():
    out = EVIDENCE / 'mts03_baseline_audit.json'
    if out.exists():
        raise SystemExit('Refusing to overwrite existing audit evidence')
    master = json.loads((mts.OLD / 'P08-RESUME-08/master_snapshot.json').read_text())
    paths = json.loads((mts.OLD / 'P08-RESUME-10/holdout/forecast_paths.json').read_text())
    with (mts.OLD / 'P08-RESUME-10/holdout/synthetic_led_daily.csv').open() as source:
        series = validate_daily(list(csv.DictReader(source)))
    with (EVIDENCE / 'experiment/metrics.csv').open() as source:
        expected = list(csv.DictReader(source))
    actual, audit = [], []
    with patch.object(mts, 'MTSSimulator', AuditedSimulator):
        for scenario in ('S1_normal', 'S4_capacity_bottleneck'):
            for policy in ('lost_sales', 'backorder'):
                for method in mts.METHODS:
                    row, _ = mts.run_one(master, series, paths, method, scenario, policy)
                    sim = AuditedSimulator.instances.pop()
                    actual.append({k: str(v) for k, v in row.items()})
                    audit.append({'scenario': scenario, 'policy': policy, 'method': method,
                                  'days': sim.audit_days, 'item_days': sim.audit_item_days,
                                  'reviews': sim.review_checks})
    assert actual == expected, 'Recomputed metrics differ from preserved baseline'
    result = {'status': 'PASS', 'metrics_match_preserved_csv': True, 'audit': audit,
              'trajectories': len(audit), 'days': sum(a['days'] for a in audit),
              'item_days': sum(a['item_days'] for a in audit)}
    out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'audit'}))


if __name__ == '__main__':
    main()
