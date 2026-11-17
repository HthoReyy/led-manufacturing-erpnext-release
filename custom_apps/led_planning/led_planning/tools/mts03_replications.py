"""Prespecified synthetic replications with daily physical stock mass balance."""
import hashlib
import json
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from led_planning.engine.forecasting import validate_daily
from led_planning.engine.synthetic_demand import generate
from led_planning.tools import run_mts_experiment as mts, run_r10_holdout as frozen

D = Decimal
TOL = D('0.0000001')
EVIDENCE = mts.ROOT / '09-mts-inventory-planning/evidence'


class AuditedSimulator(mts.MTSSimulator):
    instances = []

    def __init__(self, *args):
        super().__init__(*args)
        self.audit_days = self.audit_item_days = self.review_checks = 0
        self.__class__.instances.append(self)

    def physical(self):
        # Job-held components are physical stock until manufacturing starts.
        stock = defaultdict(D, self.on_hand)
        for job in self.jobs.values():
            for item, qty in job['component_ready'].items():
                stock[item] += qty
        for (item, _), qty in self.forecast_reservations.items():
            stock[item] += qty
        return stock

    @staticmethod
    def check_balance(opening, closing, movements, context):
        for item in set(opening) | set(closing) | set(movements):
            diff = closing.get(item, D(0)) - opening.get(item, D(0)) - movements.get(item, D(0))
            if abs(diff) > TOL:
                raise AssertionError(f'{context}: mass balance {item}: {diff}')

    def review(self, origin, predictions):
        before = self.physical()
        super().review(origin, predictions)
        self.check_balance(before, self.physical(), {}, f'review {origin}')
        self.review_checks += 1

    def advance(self, day, actual):
        before = self.physical()
        prior_received = {p['id'] for p in self.purchases if p['received']}
        prior_started = {j['id'] for j in self.jobs.values() if j['started']}
        prior_completed = {j['id'] for j in self.jobs.values() if j['status'] == 'Completed'}
        prior_backlog, prior_lost = dict(self.backlog), dict(self.lost)
        super().advance(day, actual)
        movements = defaultdict(D)
        for p in self.purchases:
            if p['received'] and p['id'] not in prior_received:
                movements[p['item']] += p['qty']
        for job in self.jobs.values():
            if job['started'] and job['id'] not in prior_started:
                for item, qty in job['components'].items():
                    movements[item] -= qty
            if job['status'] == 'Completed' and job['id'] not in prior_completed:
                movements[job['item']] += job['qty']
        for item, qty in self.daily_log[-1]['served'].items():
            movements[item] -= qty
            demand = D(str(actual[item])) + prior_backlog.get(item, D(0))
            accounted = qty + self.backlog[item] + self.lost[item] - prior_lost.get(item, D(0))
            if abs(demand - accounted) > TOL:
                raise AssertionError(f'{day}: demand balance {item}')
        after = self.physical()
        self.check_balance(before, after, movements, f'day {day}')
        self.audit_days += 1
        self.audit_item_days += len(set(before) | set(after) | set(movements))


def main(output):
    protocol_path = EVIDENCE / 'mts03_replication_protocol.json'
    protocol = json.loads(protocol_path.read_text())
    master = json.loads((mts.OLD / 'P08-RESUME-08/master_snapshot.json').read_text())
    metrics, audits = [], []
    with patch.object(mts, 'MTSSimulator', AuditedSimulator):
        for seed in protocol['seeds']:
            series = validate_daily(generate(seed=seed)['rows'])
            models = frozen._frozen_models(series)
            calibration = frozen._calibrate(series, models)
            paths = {m: {str(o): frozen._predictions(series, models, calibration, o, m)
                         for o in frozen.TEST_ORIGINS} for m in protocol['methods']}
            # Alter holdout actuals to ensure frozen parameters and predictions do not use them.
            changed = {item: {d: (q + D(1000) if d > frozen.TEST_ORIGINS[0] else q)
                              for d, q in values.items()} for item, values in series.items()}
            assert models == frozen._frozen_models(changed)
            assert calibration == frozen._calibrate(changed, models)
            for method in protocol['methods']:
                assert paths[method] == {str(o): frozen._predictions(changed, models, calibration, o, method)
                                         for o in frozen.TEST_ORIGINS}
            for scenario in protocol['scenarios']:
                for policy in protocol['fulfillment']:
                    for method in protocol['methods']:
                        row, _ = mts.run_one(master, series, paths, method, scenario, policy)
                        sim = AuditedSimulator.instances.pop()
                        metrics.append({'seed': seed, **row})
                        audits.append({'seed': seed, 'scenario': scenario, 'policy': policy, 'method': method,
                                       'days': sim.audit_days, 'item_days': sim.audit_item_days,
                                       'reviews': sim.review_checks})
    result = {'protocol_sha256': hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
              'metrics': metrics, 'audit': audits, 'metamorphic_no_test_leakage': True,
              'status': 'PASS mass balance and frozen forecast leakage checks'}
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'output': str(output), 'trajectories': len(metrics),
                      'days': sum(a['days'] for a in audits),
                      'item_days': sum(a['item_days'] for a in audits), 'status': result['status']}))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=EVIDENCE / 'mts03_replications.json')
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Refusing to overwrite existing replication evidence')
    main(args.output)
