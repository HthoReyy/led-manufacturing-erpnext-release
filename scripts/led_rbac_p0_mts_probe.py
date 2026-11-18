#!/usr/bin/env python3
"""Read-only MTS authorization probes for the E2E site.

Use after applying the P01 permissions and loading the installed release.
  ./env/bin/python "$LED_RELEASE/scripts/led_rbac_p0_mts_probe.py"
  ./env/bin/python "$LED_RELEASE/scripts/led_rbac_p0_mts_probe.py" --forecast <APPROVED_VERSION> \
      --fg-warehouse '<FG_WAREHOUSE>' --warehouses '<FG_WAREHOUSE>,<COMPONENT_WAREHOUSE>'

No business documents are created; database rollback on exit. Passing the
entry tests does not certify real MTS business flow or full row-level security.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path

BENCH=Path('/workspace/development/led-release03-bench2')
SITE='led-e2e-test.localhost'
PP='led.p0.planner@example.invalid'
DP='led.p0.demand@example.invalid'
COMPANY='LED Manufacturing Demo'


def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('--company',default=COMPANY)
    ap.add_argument('--forecast')
    ap.add_argument('--fg-warehouse')
    ap.add_argument('--warehouses', help='Comma-separated explicit leaf warehouses')
    ap.add_argument('--items',help='Optional comma-separated finished goods')
    ap.add_argument('--stale-policy', choices=['drop_past_targets'],
                    help='Explicitly exclude past forecast targets')
    ap.add_argument('--list',action='store_true',help='List readable approved forecasts and candidate warehouses')
    args=ap.parse_args()
    if Path.cwd().resolve() != BENCH:
        raise SystemExit(f'REFUSED: run from {BENCH}')
    if not (BENCH/'sites'/SITE/'site_config.json').is_file():
        raise SystemExit('REFUSED: E2E site missing')
    if bool(args.forecast) != bool(args.fg_warehouse and args.warehouses):
        raise SystemExit('For real preview, supply --forecast, --fg-warehouse and --warehouses together')
    import frappe
    os.chdir(BENCH/'sites')
    frappe.init(site=SITE,sites_path=str(BENCH/'sites'))
    frappe.connect()
    failures=[]
    try:
        from led_planning.adapters.mts import snapshot as mts_snapshot, preview
        from led_planning.adapters.erpnext import snapshot as erp_snapshot
        from led_planning.services.mts_access import ensure_mts_scope

        for email in (PP,DP):
            if not frappe.db.exists('User',email):
                raise RuntimeError('Missing UAT user: '+email)
        frappe.set_user(PP)
        try:
            mts_snapshot(args.company,frappe.utils.nowdate(),28,{})
            failures.append('PP invalid MTS unexpectedly succeeded')
        except frappe.PermissionError as exc:
            failures.append(f'PP role gate unexpectedly denied: {exc}')
        except Exception as exc:
            if 'MTS configuration is required' in str(exc):
                print('PASS | PP | passed role guard; stopped at configuration validation')
            else:
                failures.append(f'PP invalid MTS unexpected exception: {type(exc).__name__}: {exc}')

        frappe.set_user(DP)
        try:
            mts_snapshot(args.company,frappe.utils.nowdate(),28,{})
            failures.append('DP accessed MTS')
        except frappe.PermissionError:
            print('PASS | DP | MTS denied')
        except Exception as exc:
            failures.append(f'DP wrong denial: {type(exc).__name__}: {exc}')

        frappe.set_user(PP)
        try:
            erp_snapshot(args.company,frappe.utils.nowdate(),28,{'demands':[], 'warehouses':[]})
            failures.append('PP directly invoked unrestricted ERPNext snapshot')
        except frappe.PermissionError:
            print('PASS | PP | direct non-MTS ERPNext snapshot denied')
        except Exception as exc:
            failures.append(f'PP direct snapshot wrong denial: {type(exc).__name__}: {exc}')

        try:
            ensure_mts_scope(args.company,['__LED_NONEXISTENT_WAREHOUSE__'], '__LED_NONEXISTENT_WAREHOUSE__','__LED_NONEXISTENT_FORECAST__')
            failures.append('PP allowed invalid warehouse scope')
        except (frappe.PermissionError, frappe.DoesNotExistError):
            print('PASS | PP | invalid warehouse scope denied')
        except Exception as exc:
            failures.append(f'PP bad-warehouse wrong denial: {type(exc).__name__}: {exc}')

        print(f'AUTH CHECK: errors={len(failures)}')
        if args.list:
            try:
                forecasts=frappe.get_list('LED Forecast Version',
                    filters={'company':args.company,'status':'Approved'},
                    fields=['name','creation'],order_by='creation desc',limit_page_length=12)
                whs=frappe.get_list('Warehouse',
                    filters={'company':args.company,'is_group':0,'disabled':0},
                    fields=['name'],order_by='name',limit_page_length=50)
                print('APPROVED FORECAST CANDIDATES:', ', '.join(x.name for x in forecasts) or '(none)')
                print('LEAF WAREHOUSE CANDIDATES:', ', '.join(x.name for x in whs) or '(none)')
            except Exception as exc:
                failures.append(f'LIST candidates failed: {type(exc).__name__}: {exc}')
        if args.forecast:
            warehouses=[w.strip() for w in args.warehouses.split(',') if w.strip()]
            inputs={
                'warehouses':warehouses,
                'mts':{
                    'fg_warehouse':args.fg_warehouse,
                    'forecast_version':args.forecast,
                    'default_policy':{
                        'review_days':7,'lead_days':7,
                        'safety_stock':{'type':'fixed','qty':0},
                        'order_multiple':1,
                    },
                },
            }
            if args.stale_policy:
                inputs['mts']['stale_policy'] = args.stale_policy
            if args.items:
                inputs['mts']['items']=[x.strip() for x in args.items.split(',') if x.strip()]
            try:
                outcome=preview(args.company,frappe.utils.nowdate(),28,inputs)
                print('REAL PREVIEW PASS | digest='+outcome['snapshot_digest'][:16]+'...'
                      +f" | requirements={outcome['requirement_count']}"
                      +f" | recommendations={outcome['recommendation_count']}")
                for item in outcome['mts']['items']:
                    print(f"MTS ITEM | {item['item']} | status={item['status']} | new_qty={item.get('new_replenishment_qty')}")
            except Exception as exc:
                failures.append(f'REAL PREVIEW FAILED: {type(exc).__name__}: {exc}')
        else:
            print('REAL MTS PREVIEW NOT RUN: optional --forecast/--fg-warehouse/--warehouses not provided')
        if failures:
            for error in failures:
                print('FAIL |',error)
            raise RuntimeError(f'MTS UAT failed: {len(failures)} issue(s)')
        print('MTS ENTRY SECURITY PROBE PASS (read-only)')
        print('NOT COVERED: MRP write path, submitted MR / active Claim lineage, User Permission isolation, UI')
    finally:
        frappe.db.rollback()
        frappe.set_user('Administrator')
        frappe.destroy()

if __name__=='__main__':
    run()
