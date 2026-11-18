#!/usr/bin/env python3
"""LED Enterprise P0: targeted role-permission and read-only API smoke.

Site locked to led-e2e-test.localhost. Two explicit modes:
 --setup : creates nine dedicated system users, with one LED business role each;
           sends no welcome email. Does not modify existing users.
 --check : tests representative native/custom DocType flags and read-only API
           access using those users. Does not create or submit business docs.

Important: this is a server-side smoke test, NOT browser E2E, write-path UAT,
or proof of cross-company/warehouse isolation. Do not run on production.
"""
from __future__ import annotations
import argparse
import os
import sys
from pathlib import Path

BENCH = Path('/workspace/development/led-release03-bench2')
SITE = 'led-e2e-test.localhost'
USERS = {
    'SA': ('LED Sales Officer', 'led.p0.sales@example.invalid'),
    'DP': ('LED Demand Planner', 'led.p0.demand@example.invalid'),
    'PP': ('LED Production Planner', 'led.p0.planner@example.invalid'),
    'PM': ('LED Production Manager', 'led.p0.production.manager@example.invalid'),
    'PO': ('LED Purchasing Officer', 'led.p0.purchasing@example.invalid'),
    'WH': ('LED Warehouse Officer', 'led.p0.warehouse@example.invalid'),
    'SF': ('LED Shop Floor Operator', 'led.p0.shopfloor@example.invalid'),
    'MD': ('LED Master Data Manager', 'led.p0.masterdata@example.invalid'),
    'AU': ('LED Auditor', 'led.p0.auditor@example.invalid'),
}
ALLOWED_EXTRA_DIRECT_ROLES = {'Desk User', 'All'}
COMPANY = 'LED Manufacturing Demo'

# Expected DocType-level permission flags from approved TO-BE v1.0.
# Every test is an individual role (not a combined multi-role account).
FLAGS = [
    ('SA', 'Sales Order', 'submit', True),
    ('SA', 'Work Order', 'create', False),
    ('DP', 'LED Forecast Version', 'create', True),
    ('DP', 'LED MRP Run', 'write', False),
    ('DP', 'Production Plan', 'submit', False),
    ('PP', 'Production Plan', 'create', True),
    ('PP', 'Production Plan', 'submit', True),
    ('PP', 'Material Request', 'create', True),
    ('PP', 'LED MRP Run', 'write', True),
    ('PP', 'Work Order', 'create', False),
    ('PP', 'LED Replenishment Claim', 'create', False),
    ('PM', 'Work Order', 'submit', True),
    ('PM', 'LED MRP Run', 'write', True),
    ('PM', 'Material Request', 'create', False),
    ('PM', 'Purchase Order', 'submit', False),
    ('PO', 'Request for Quotation', 'submit', True),
    ('PO', 'Purchase Order', 'submit', True),
    ('PO', 'Purchase Receipt', 'submit', False),
    ('WH', 'Purchase Receipt', 'submit', True),
    ('WH', 'Stock Entry', 'submit', True),
    ('WH', 'Purchase Order', 'submit', False),
    ('SF', 'Job Card', 'submit', True),
    ('SF', 'Stock Entry', 'submit', False),
    ('SF', 'LED Production Scenario', 'write', False),
    ('MD', 'BOM', 'submit', True),
    ('MD', 'Workstation', 'write', True),
    ('MD', 'Sales Order', 'submit', False),
    ('AU', 'LED MRP Run', 'read', True),
    ('AU', 'LED MRP Run', 'write', False),
    ('AU', 'Work Order', 'submit', False),
]


def initialize():
    if Path.cwd().resolve() != BENCH:
        raise SystemExit(f'REFUSED: run from {BENCH}')
    if not (BENCH / 'sites' / SITE / 'site_config.json').is_file():
        raise SystemExit('REFUSED: wrong or missing site')
    import frappe
    # Frappe log paths are relative to sites/ when run without Bench CLI.
    os.chdir(BENCH / 'sites')
    frappe.init(site=SITE, sites_path=str(BENCH / 'sites'))
    frappe.connect()
    if frappe.local.site != SITE or 'led_planning' not in frappe.get_installed_apps():
        raise SystemExit('REFUSED: wrong site/app')
    frappe.set_user('Administrator')
    return frappe


def direct_roles(frappe, user):
    return {x.role for x in frappe.get_doc('User', user).roles}


def ensure_user(frappe, code, role, email):
    if not frappe.db.exists('Role', role):
        raise RuntimeError(f'Missing role: {role}')
    if frappe.db.exists('User', email):
        doc = frappe.get_doc('User', email)
        assigned = {x.role for x in doc.roles}
        if role not in assigned or (assigned - {role} - ALLOWED_EXTRA_DIRECT_ROLES):
            raise RuntimeError(f'Existing {email} has unexpected roles {sorted(assigned)}; REFUSED')
        if doc.user_type != 'System User' or not doc.enabled:
            raise RuntimeError(f'Existing {email} not an enabled System User; REFUSED')
        print(f'EXISTS  {code:2} {email} | roles={sorted(assigned)}')
        return False
    doc = frappe.get_doc({
        'doctype': 'User', 'email': email, 'first_name': f'LED P0 {code}',
        'user_type': 'System User', 'enabled': 1, 'send_welcome_email': 0,
    })
    doc.append('roles', {'role': role})
    doc.insert(ignore_permissions=True)
    assigned = {x.role for x in frappe.get_doc('User', email).roles}
    if role not in assigned or (assigned - {role} - ALLOWED_EXTRA_DIRECT_ROLES):
        raise RuntimeError(f'{email} got unexpected roles {sorted(assigned)}; rolling back')
    print(f'CREATED {code:2} {email} | roles={sorted(assigned)}')
    return True


def setup(frappe):
    created = 0
    try:
        for code, (role, email) in USERS.items():
            created += ensure_user(frappe, code, role, email)
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise
    frappe.clear_cache()
    print(f'SETUP PASS: newly-created={created}; test users={len(USERS)}; no business documents modified')


def check(frappe):
    errors = []
    count = 0
    frappe.set_user('Administrator')
    for code, (role, email) in USERS.items():
        if not frappe.db.exists('User', email):
            raise RuntimeError(f'Missing test user {email}: run --setup first')
        actual = direct_roles(frappe, email)
        if role not in actual or (actual - {role} - ALLOWED_EXTRA_DIRECT_ROLES):
            raise RuntimeError(f'Unexpected roles on {email}: {sorted(actual)}')
    for code, dt, action, expected in FLAGS:
        role, email = USERS[code]
        frappe.set_user(email)
        try:
            actual = bool(frappe.has_permission(dt, ptype=action))
            correct = actual == expected
            count += 1
            print(f'{"PASS" if correct else "FAIL"} | {code} | {dt} | {action} | actual={actual} expected={expected}')
            if not correct:
                errors.append(f'{code} {dt} {action}: expected {expected}, got {actual}')
        except Exception as exc:
            errors.append(f'{code} {dt} {action}: {type(exc).__name__}: {exc}')
            print(f'FAIL | {code} | {dt} | {action} | {type(exc).__name__}: {exc}')
    frappe.set_user('Administrator')
    print(f'DOCPERM SMOKE: {count} checks; errors={len(errors)}')

    # Entry-point smoke. Date range ensures no WO/Job Card is returned.
    # Success proves route/Company access, NOT actual data-heavy flows.
    from led_planning.adapters.execution import production_control, capacity_by_day, compare_capacity
    from led_planning.adapters.forecast_generation import generate_version
    from led_planning.adapters.mts import snapshot as mts_snapshot

    def call(code, name, expect, fn):
        nonlocal count
        role, email = USERS[code]
        frappe.set_user(email)
        result = 'UNKNOWN'
        reason = ''
        try:
            fn()
            result = 'ALLOW'
        except frappe.PermissionError as exc:
            result = 'DENY'
            reason = (str(exc).splitlines() or [type(exc).__name__])[0][:115]
        except Exception as exc:
            # For the two validation probes, any business-validation error is
            # a successful trip past the role guard, but it is not a full UAT.
            message = str(exc)
            if expect.startswith('VALIDATION:') and expect.partition(':')[2] in message:
                result = expect
            else:
                result = 'ERROR'
            reason = f'{type(exc).__name__}: {(message.splitlines() or [type(exc).__name__])[0][:115]}'
        correct = result == expect
        count += 1
        print(f'{"PASS" if correct else "FAIL"} | {code} | API {name} | {result} expected={expect}' + (f' | {reason}' if reason else ''))
        if not correct:
            errors.append(f'{code} API {name}: expected {expect}, got {result}; {reason}')

    try:
        future = {'from_date': '2099-01-01', 'to_date': '2099-01-02'}
        for code in ('PP', 'PM', 'SF'):
            call(code, 'production_control (empty future window)', 'ALLOW', lambda: production_control(COMPANY, **future))
            call(code, 'capacity_by_day (empty future window)', 'ALLOW', lambda: capacity_by_day(COMPANY, **future))
        call('DP', 'production_control denied', 'DENY', lambda: production_control(COMPANY, **future))
        call('SF', 'compare_capacity denied', 'DENY', lambda: compare_capacity(COMPANY, '__RBAC_TEST__', '2026-11-18', []))
        call('PM', 'compare_capacity reaches validation', 'VALIDATION:Select 1–100 distinct Work Orders', lambda: compare_capacity(COMPANY, '__RBAC_TEST__', '2026-11-18', []))
        call('PP', 'compare_capacity reaches validation', 'VALIDATION:Select 1–100 distinct Work Orders', lambda: compare_capacity(COMPANY, '__RBAC_TEST__', '2026-11-18', []))
        call('DP', 'forecast generate reaches unsupported-source validation', 'VALIDATION:Only explicit Synthetic LED dataset is supported here', lambda: generate_version(COMPANY, [], '2026-11-18', '2026-12-15', data_source='__RBAC_DENY_WRITE__', save=False))
        call('PP', 'forecast generate denied', 'DENY', lambda: generate_version(COMPANY, [], '2026-11-18', '2026-12-15', data_source='__RBAC_DENY_WRITE__', save=False))
        call('DP', 'MTS denied', 'DENY', lambda: mts_snapshot(COMPANY, '2026-11-18', 1, {}))
        call('PP', 'MTS guard reaches configuration validation', 'VALIDATION:MTS configuration is required', lambda: mts_snapshot(COMPANY, '2026-11-18', 1, {}))
    finally:
        frappe.set_user('Administrator')
        # No business docs should have been written by any of the API probes.
        frappe.db.rollback()
    print(f'API ENTRY SMOKE: {count - len(FLAGS)} checks; errors total={len(errors)}')
    if errors:
        print('REQUIRES REVIEW:')
        for e in errors:
            print(' -', e)
        raise RuntimeError(f'UAT smoke failed: {len(errors)} check(s)')
    print('UAT SMOKE PASS: representative DocType flags and read-only API entry points')
    print('NOT COVERED: write-path MR creation, real WO/JobCard data, site UI, per-company/per-warehouse isolation, MTS for Planner')


def main():
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--setup', action='store_true')
    g.add_argument('--check', action='store_true')
    args = parser.parse_args()
    frappe = initialize()
    try:
        print(f'SITE={frappe.local.site} | DB={frappe.conf.db_name} | mode={"SETUP" if args.setup else "CHECK"}')
        if args.setup:
            setup(frappe)
        else:
            check(frappe)
    finally:
        frappe.set_user('Administrator')
        frappe.destroy()


if __name__ == '__main__':
    main()
