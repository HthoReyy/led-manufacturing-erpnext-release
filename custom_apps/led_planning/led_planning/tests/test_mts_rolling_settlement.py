"""Daily rolling settlement: real lineage, snapshot and zero-demand Preview.

All ERP reads are fixture-backed; no site is initialized and no writes occur.
"""
import copy
import json
import socket
import unittest
from contextlib import ExitStack, nullcontext
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

import frappe
from led_planning.adapters import mts, mts_lineage
from led_planning.engine.explosion import PlanningError
from led_planning.services.replenishment import base_identity
from led_planning.tests import test_mts09_lineage as lineage_fixtures


class RollingSettlementTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        import pymysql
        import MySQLdb
        def forbidden(*args, **kwargs):
            raise AssertionError('Unexpected database/network/write access')
        for owner, name in [(frappe,'init'), (frappe,'connect'), (frappe,'new_doc'),
                            (pymysql,'connect'), (MySQLdb,'connect'), (socket.socket,'connect')]:
            self.stack.enter_context(patch.object(owner,name,side_effect=forbidden))
        f = lineage_fixtures.CompletedLineageTests()
        f.setUp()
        self.f = f
        f.claim.action = 'Manufacture'
        f.line.update(ordered_qty=198,stock_qty=198,qty=198,schedule_date='2026-11-23')
        f.claim.update(covered_qty=198,requirement_date='2026-11-23',
                       demand_id='MTS:WH:FG:2026-11-23')
        f.source.result_json=json.dumps({'recommendations':[{'item':'FG','action':'Manufacture',
            'date':'2026-11-23','demand_id':f.claim.demand_id,'qty':198}]})
        f.wo.update(qty=198,produced_qty=198,docstatus=1,material_request='MR')
        f.doc.status = 'Ordered'
        self.claims = [f.claim]
        self.allocations = []
        self.orders = [f.wo]
        self.sle_qty = 198
        self.sle_name = 'SLE'
        self.missing_source = False
        self.forecast = [{'item_code':'FG','forecast_date':str(date(2026,11,17)+timedelta(days=i)),
                          'forecast_qty':14} for i in range(1,15)]
        self.fc = SimpleNamespace(name='FC',forecast_origin='2026-11-16',creation='X',modified='X',
                                  forecast_json=json.dumps(self.forecast))
        db = SimpleNamespace(table_exists=Mock(return_value=True),get_single_value=Mock(return_value=0),
                             sql=Mock(return_value=[]))
        self.stack.enter_context(patch.object(frappe,'db',db,create=True))
        self.stack.enter_context(patch.object(frappe,'get_doc',side_effect=self.doc))
        self.stack.enter_context(patch.object(frappe,'get_all',side_effect=self.rows))
        self.stack.enter_context(patch.object(frappe,'has_permission',return_value=True))
        self.stack.enter_context(patch.object(frappe,'only_for',return_value=None))
        self.roles = self.stack.enter_context(patch.object(frappe, 'get_roles', return_value=['System Manager']))
        self.stack.enter_context(patch.object(frappe.utils,'nowdate',return_value='2026-11-17'))
        self.stack.enter_context(patch.object(mts,'demands_from_version',return_value=([],{'name':'FC'})))
        self.stack.enter_context(patch.object(mts,'erp_snapshot',side_effect=self.base))
        self.stack.enter_context(patch.object(mts,'_sales_commitments',return_value=[]))

    def doc(self, doctype, name, **kwargs):
        if doctype == 'LED MRP Run' and self.missing_source:
            raise frappe.DoesNotExistError('missing source')
        return {'Material Request':self.f.doc,'LED Replenishment Claim':self.f.claim,
                'LED MRP Run':self.f.source,'LED Forecast Version':self.fc}[doctype]

    def rows(self, doctype, **kwargs):
        if doctype == 'LED Replenishment Claim':
            return [c.name for c in self.claims] if kwargs.get('pluck') else self.claims
        if doctype == 'LED MTS Allocation': return self.allocations
        if doctype == 'Work Order': return self.orders
        if doctype == 'Stock Entry': return [frappe._dict(name='SE',purpose='Manufacture',is_return=0)]
        if doctype == 'Stock Entry Detail':
            return [frappe._dict(name='DETAIL',item_code='FG',transfer_qty=self.f.wo.produced_qty,
                                s_warehouse=None,t_warehouse='WH')]
        if doctype == 'Stock Ledger Entry':
            return [frappe._dict(name=self.sle_name,item_code='FG',warehouse='WH',actual_qty=self.sle_qty)]
        raise AssertionError(doctype)

    def base(self, *args):
        return {'company':'C','warehouses':['WH'],'boms':{'FG':'BOM'},'policies':{'FG':{}},
                'reservation_snapshot':[],'exceptions':[],'supplies':[],
                'available_stock':{'FG':'198'},'bin_snapshot':[{'item':'FG','warehouse':'WH',
                    'actual':'198','sre_reserved':'0','bin_reserved_stock':'0'}]}

    def inputs(self):
        return {'warehouses':['WH'],'mts':{'forecast_version':'FC','fg_warehouse':'WH',
            'items':['FG'],'stale_policy':'drop_past_targets','default_policy':{
                'review_days':7,'lead_days':7,'safety_stock':{'type':'fixed','qty':0},'order_multiple':1}}}

    def live(self):
        return mts._live_claims('C','FG','WH','MTS:WH:FG:2026-11-24','2026-11-24')

    def test_daily_preview_settled_source_stock_counted_once_stable(self):
        before=copy.deepcopy((self.f.claim,self.f.doc,self.f.wo,self.f.source))
        first=mts.preview('C','2026-11-17',28,self.inputs())
        self.assertEqual(first,mts.preview('C','2026-11-17',28,self.inputs()))
        self.assertEqual(first['recommendation_count'],0)
        row=first['mts']['items'][0]
        self.assertEqual(row['status'],'Ready')
        self.assertEqual(float(row['eligible_on_hand']),198)
        self.assertEqual(float(row['submitted_request_coverage']),0)
        self.assertEqual(float(row['new_replenishment_qty']),0)
        self.assertEqual(before,(self.f.claim,self.f.doc,self.f.wo,self.f.source))

    def test_new_uncovered_demand_nets_only_current_inventory(self):
        for row in self.forecast: row['forecast_qty']=20
        self.fc.forecast_json=json.dumps(self.forecast)
        snap=mts.snapshot('C','2026-11-17',28,self.inputs())
        self.assertEqual(float(snap['mts']['items'][0]['new_replenishment_qty']),82)
        self.assertEqual(float(snap['demands'][0]['qty']),82)
        self.assertFalse(snap['supplies'])

    def test_approved_legacy_v1_and_v2_with_identical_rows_feed_the_same_mm_and_mts(self):
        from led_planning.adapters import forecast, material_planning
        from led_planning.engine.historical_dataset import digest
        from led_planning.engine.operational_forecast import ALGORITHM, generate_projection
        from led_planning.services import forecast_version as versions

        origin = date(2026, 11, 16)
        historical = [{"item_code": "FG", "demand_date": str(origin - timedelta(days=days)), "quantity": "14"}
                      for days in range(55, -1, -1)]
        output = generate_projection(historical, origin, "2026-12-31")
        rows = output["rows"]
        self.fc.forecast_json = json.dumps(rows)
        self.fc.company, self.fc.status, self.fc.method = "C", "Approved", "weekday_mean"
        self.fc.planning_horizon, self.fc.variant, self.fc.data_source = 45, "Raw", "certified demand"
        self.fc.dataset = "DATASET"
        self.fc.get = lambda key: getattr(self.fc, key, None)
        self.fc.check_permission = lambda permission: None

        mm_inputs = {"forecast_version": "FC", "warehouses": ["WH"], "material_planning": {
            "from_date": "2026-11-17", "to_date": "2026-11-30", "purchase_warehouse": "WH", "items": ["FG"],
        }}
        mm_frappe = SimpleNamespace(get_doc=self.doc, utils=frappe.utils, get_all=lambda *a, **k: [],
                                   get_meta=lambda *_: SimpleNamespace(get_field=lambda *_: None))

        def base_mm(*args):
            result = self.base()
            result["boms"]["FG"] = {"name": "BOM"}
            result["policies"]["FG"] = {"stock_uom": "Nos", "action": "Manufacture"}
            return result

        with (patch.object(mts, "demands_from_version", forecast.demands_from_version),
              patch.object(versions, "frappe", SimpleNamespace(local=SimpleNamespace(site="site-free"))),
              patch.object(versions, "keys", return_value=["test-only-key"]),
              patch.object(versions.historical_demand, "read",
                           return_value={"prefix_sha256": "prefix", "coverage_end": str(origin)}),
              patch.object(material_planning, "frappe", mm_frappe),
              patch.object(material_planning, "authorize_material_plan"),
              patch.object(material_planning, "material_erpnext_scope", side_effect=lambda *args: nullcontext()),
              patch.object(material_planning, "get_field_precision", return_value=2),
              patch.object(material_planning, "erp_snapshot", side_effect=base_mm),
              patch.object(material_planning, "_sales_commitments", return_value=[]),
              patch.object(material_planning, "scoped_purchase_requests", return_value=[]),
              patch.object(material_planning, "read_purchases", return_value=([], {}))):
            snapshots = []
            for algorithm in (None, "operational-forecast-v1", ALGORITHM):
                self.fc.legacy_seal = None
                self.fc.preview_id = "preview" if algorithm else None
                self.fc.provenance_json = None
                if algorithm:
                    self.fc.provenance_json = json.dumps({"schema": 1, "algorithm": algorithm,
                        "items": ["FG"], "prefix": "prefix", "output_digest": digest(rows)})
                    versions.seal_draft(self.fc)
                else:
                    self.fc.legacy_seal = versions.mac("legacy", versions.legacy_claim(self.fc), "test-only-key")
                before = (self.fc.forecast_json, self.fc.provenance_json, self.fc.legacy_seal)
                mm = material_planning.snapshot("C", "2026-11-17", mm_inputs)
                mts_result = mts.snapshot("C", "2026-11-17", 28, self.inputs())
                self.assertEqual(before, (self.fc.forecast_json, self.fc.provenance_json, self.fc.legacy_seal))
                self.assertEqual(len(mm["demands"]), 14)
                self.assertEqual(mts_result["mts"]["items"][0]["input"]["forecast"][-1]["date"], "2026-12-31")
                snapshots.append((mm["demands"], mts_result["mts"]["items"][0]["time_phased"]))
            self.assertTrue(all(snapshot == snapshots[0] for snapshot in snapshots))
            long_request = self.inputs()
            long_request["mts"]["default_policy"]["review_days"] = 60
            with self.assertRaisesRegex(PlanningError, "insufficient remaining forecast coverage"):
                mts.snapshot("C", "2026-11-17", 28, long_request)

    def as_planner(self):
        self.roles.return_value = ['LED Production Planner']
        self.stack.enter_context(patch.object(frappe, 'session', SimpleNamespace(user='planner'), create=True))
        self.stack.enter_context(patch.object(frappe.db, 'exists', return_value=True, create=True))
        self.stack.enter_context(patch.object(frappe.db, 'get_value', side_effect=lambda dt, *_a, **_kw:
            frappe._dict(company='C', is_group=0, disabled=0) if dt == 'Warehouse' else 'C', create=True))
        self.user_permissions = self.stack.enter_context(
            patch('led_planning.services.mts_access.get_user_permissions', return_value={}))
        self.f.claim.identity_key = 'a' * 64
        self.f.claim.base_key = base_identity('C', {'item': 'FG', 'action': 'Manufacture',
            'date': self.f.claim.requirement_date, 'demand_id': self.f.claim.demand_id}, 'WH')
        frappe.db.sql.side_effect = self.planner_rows

    def planner_rows(self, query, *_args, **_kwargs):
        if 'JOIN `tabLED MRP Run`' not in query:
            return [frappe._dict(name='MR', docstatus=1, material_request_type='Manufacture')]
        if self.missing_source:
            return []
        rec = json.loads(self.f.source.result_json)['recommendations'][0]
        review = json.loads(self.f.source.review_json).get('0', {})
        return [frappe._dict(item_code=rec['item'], action=rec['action'], required_date=rec['date'],
                            demand_id=rec['demand_id'], quantity=str(rec['qty']),
                            approval_status=review.get('status'), approved_request=review.get('draft'))]

    def test_planner_settlement_is_private_and_does_not_credit_supply(self):
        self.as_planner()
        before = copy.deepcopy((self.f.claim, self.f.doc, self.f.wo, self.f.source))
        snap = mts.snapshot('C', '2026-11-17', 28, self.inputs())
        preview = mts.preview('C', '2026-11-17', 28, self.inputs())
        self.assertEqual(preview['snapshot_digest'], mts._digest(snap))
        self.assertEqual(preview['mts']['lineage_summary']['settled_manufacturing_requests'], 1)
        self.assertEqual(snap['mts']['items'][0]['eligible_on_hand'], '198')
        self.assertEqual(snap['mts']['items'][0]['submitted_request_coverage'], '0')
        self.assertEqual(snap['available_stock']['FG'], '0')
        self.assertFalse(snap['supplies'])
        self.assertFalse(snap['demands'])
        for payload in (snap, preview, mts.plan_snapshot(snap)):
            for private in ('"SLE"', '"SE"', '"DETAIL"', '"WO"', '"ledger"'):
                self.assertNotIn(private, json.dumps(payload))
        self.assertEqual(before, (self.f.claim, self.f.doc, self.f.wo, self.f.source))
        self.assertFalse(any(call.args[0] == 'LED MRP Run' for call in frappe.get_doc.call_args_list))

    def test_planner_rejects_missing_claim_source_approval_ledger_and_active_allocation(self):
        self.as_planner()
        call = lambda: mts.preview('C', '2026-11-17', 28, self.inputs())
        for target, field, value in (
            (self, 'claims', []), (self, 'missing_source', True),
            (self.f.source, 'review_json', '{}'),
            (self, 'sle_qty', 1),
            (self, 'allocations', ['ALLOCATION']),
        ):
            with self.subTest(field=field), patch.object(target, field, value):
                with self.assertRaisesRegex(frappe.ValidationError, 'Needs Review'):
                    call()
        with patch.dict(self.f.claim, base_key='another obligation'):
            with self.assertRaisesRegex(frappe.ValidationError, 'Needs Review'):
                call()

    def test_planner_cannot_use_a_stock_entry_without_read_permission(self):
        self.as_planner()
        frappe.has_permission.side_effect = lambda dt, **_kw: dt != 'Stock Entry'
        with patch.object(frappe, 'throw', side_effect=lambda message, typ: (_ for _ in ()).throw(typ(message))):
            with self.assertRaisesRegex(frappe.PermissionError, 'not readable'):
                mts.preview('C', '2026-11-17', 28, self.inputs())

    def test_planner_stale_digest_rejected_if_private_evidence_changes(self):
        self.as_planner()
        inputs = self.inputs()
        initial = mts.preview('C', '2026-11-17', 28, inputs)
        self.sle_name = 'replacement-private-row'
        current = mts.preview('C', '2026-11-17', 28, inputs)
        self.assertEqual(initial['mts'], current['mts'])
        self.assertNotEqual(initial['snapshot_digest'], current['snapshot_digest'])
        with patch.object(frappe, 'throw', side_effect=lambda message: (_ for _ in ()).throw(
                frappe.ValidationError(message))):
            with self.assertRaisesRegex(frappe.ValidationError, 'changed since preview'):
                mts.create_mrp('C', '2026-11-17', 28, inputs, initial['snapshot_digest'])

    def test_planner_digest_binds_the_verified_approval(self):
        self.as_planner()
        inputs = self.inputs()
        initial = mts.preview('C', '2026-11-17', 28, inputs)
        result = json.loads(self.f.source.result_json)
        result['recommendations'][0]['qty'] = 200
        self.f.source.result_json = json.dumps(result)
        current = mts.preview('C', '2026-11-17', 28, inputs)
        self.assertEqual(initial['mts'], current['mts'])
        self.assertNotEqual(initial['snapshot_digest'], current['snapshot_digest'])

    def test_planner_with_user_permission_or_cross_company_warehouse_remains_denied(self):
        self.as_planner()

        def reject(message, exc):
            raise exc(message)

        with patch.object(frappe, 'throw', side_effect=reject):
            self.user_permissions.return_value = {'Warehouse': [{'doc': 'WH'}]}
            with self.assertRaisesRegex(frappe.PermissionError, 'User Permission restrictions'):
                mts.preview('C', '2026-11-17', 28, self.inputs())
            self.user_permissions.return_value = {}
            frappe.db.get_value.side_effect = lambda *_a, **_kw: frappe._dict(
                company='Another Company', is_group=0, disabled=0)
            with self.assertRaisesRegex(frappe.PermissionError, 'selected Company'):
                mts.preview('C', '2026-11-17', 28, self.inputs())

    def test_converted_but_open_or_partial_remains_blocked(self):
        for status,produced in [('Not Started',0),('In Process',10)]:
            self.f.wo.update(status=status,produced_qty=produced)
            with self.subTest(status=status),self.assertRaises(PlanningError):self.live()

    def test_unconverted_mr_remains_blocked(self):
        self.f.line.stock_qty=250
        self.f.claim.covered_qty=250
        recommendation=json.loads(self.f.source.result_json)
        recommendation['recommendations'][0]['qty']=250
        self.f.source.result_json=json.dumps(recommendation)
        with self.assertRaises(PlanningError):self.live()

    def test_missing_source_or_receipt_evidence_remains_blocked(self):
        self.missing_source=True
        with self.assertRaises(PlanningError):self.live()
        self.missing_source=False;self.sle_qty=19
        with self.assertRaises(PlanningError):self.live()

    def test_active_allocation_even_zero_is_unresolved(self):
        self.allocations=['ALLOCATION']
        with self.assertRaisesRegex(PlanningError,'active historical allocation'):self.live()

    def test_unknown_allocation_schema_fails_closed(self):
        frappe.db.table_exists.return_value=False
        with self.assertRaises(PlanningError):self.live()

    def test_cancelled_or_draft_linkage_remains_blocked(self):
        for status in (0,2):
            self.f.wo.docstatus=status
            with self.subTest(docstatus=status),self.assertRaises(PlanningError):self.live()

    def test_same_identity_preserves_original_path(self):
        rows,docs=mts._live_claims('C','FG','WH',self.f.claim.demand_id,'2026-11-23')
        self.assertEqual(rows[0]['qty'],'0')
        self.assertEqual(docs,{'MR'})
        self.assertEqual(rows[0]['lineage']['converted'],'198')

    def test_duplicate_active_claims_remain_blocked(self):
        self.claims.append(frappe._dict(self.f.claim,name='CL2'))
        with self.assertRaises(PlanningError):self.live()

    def test_one_settled_one_unresolved_does_not_skip_all(self):
        # Isolate loop behavior; native lineage is covered by the other tests.
        other=frappe._dict(self.f.claim,name='CL2',native_name='MR2')
        self.claims.append(other)
        def reconcile(c, **kwargs):
            if c.name=='CL2':raise PlanningError('unresolved')
            return {}
        with patch.object(mts_lineage,'reconcile_settled_claim',side_effect=reconcile):
            with self.assertRaisesRegex(PlanningError,'unresolved'):self.live()


if __name__=='__main__': unittest.main()
