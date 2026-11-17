"""Emit small deterministic PPC-WLS numerical-validation evidence as JSON."""
import json
from pathlib import Path

from led_planning.engine.reconciliation import aggregate, ppc_wls, reconcile


def main(output):
    baseline, variances = [10.0] * 28, [1.0] * 35
    fixtures = []
    for total, active_bound in ((0.0, "lower"), (500.0, "upper")):
        y_hat = aggregate(baseline); y_hat[0] = total
        unconstrained = reconcile(y_hat, variances)["daily"]
        result = ppc_wls(y_hat, variances, baseline, delta=.05)
        fixtures.append({"total_node": total, "unconstrained_protection_sum": sum(unconstrained[:14]),
                         "expected_active_bound": active_bound, "result": result})
    deltas = {str(delta): ppc_wls(aggregate(baseline), variances, baseline, delta=delta)
              for delta in (0, .025, .05, .10)}
    fallback = ppc_wls(aggregate(baseline), variances, baseline, max_iter=0)
    payload = {"R": 7, "L": 7, "P": 14, "baseline_daily": baseline, "variances": variances,
               "fixtures": fixtures, "delta_grid": deltas,
               "fallback_status": fallback["solver_status"],
               "independent_reference": "tests/test_ppc_numerical_validation.py uses separate Gauss-Jordan/KKT solver"}
    Path(output).write_text(json.dumps(payload, indent=2))
    print(json.dumps({"output": output, "fixtures": len(fixtures)}, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument("output")
    main(parser.parse_args().output)
