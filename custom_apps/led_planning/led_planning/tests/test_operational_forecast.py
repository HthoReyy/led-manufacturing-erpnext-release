import unittest
from datetime import date,timedelta
from types import SimpleNamespace
from unittest.mock import patch
import json
from led_planning.engine.operational_forecast import generate_projection
from led_planning.engine.synthetic_demand import generate
from led_planning.adapters import forecast as adapter

class OperationalForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[r for r in generate(start='2024-11-01',months=25)['rows'] if r['item_code']=='LED-DOWNLIGHT-9W']

    def test_march_coverage_no_future_information(self):
        a=generate_projection(self.rows,'2026-11-16','2027-03-31')
        b=generate_projection([dict(r,quantity='999999') if r['demand_date']>'2026-11-16' else r for r in self.rows],'2026-11-16','2027-03-31')
        self.assertEqual(a,b);self.assertEqual(len(a['rows']),135)
        self.assertEqual(a['rows'][-1]['forecast_date'],'2027-03-31')
        self.assertEqual(a['rows'][28]['projection_kind'],'recursive_weekday_mean')

    def test_ppc_provenance_coherence_and_constraints(self):
        a=generate_projection(self.rows,'2026-11-16','2026-12-14','ppc_wls')
        self.assertTrue(all(float(r['forecast_qty'])>=0 for r in a['rows']))
        d=a['metadata']['diagnostics']['LED-DOWNLIGHT-9W']
        self.assertAlmostEqual(sum(d['daily']),d['nodes'][0])
        self.assertLessEqual(d['protection_sum'],d['upper']+1e-6)
        self.assertGreaterEqual(d['protection_sum'],d['lower']-1e-6)
        self.assertTrue(a['metadata']['calibration'])

    def test_short_history_explicit_fallback(self):
        rows=[r for r in self.rows if '2026-11-01'<=r['demand_date']<='2026-11-16']
        a=generate_projection(rows,'2026-11-16','2026-12-14','ppc_wls')
        self.assertTrue(a['metadata']['diagnostics']['fallback'])

    def test_invalid_inputs(self):
        for rows,method in [([], 'weekday_mean'),(self.rows,'invalid')]:
            with self.assertRaises(ValueError):generate_projection(rows,'2026-11-16','2026-12-14',method)

    def test_stale_explicit_policy_and_future_rejection(self):
        rows=[{'item_code':'FG','forecast_origin':'2026-11-13','forecast_date':str(date(2026,11,14)+timedelta(days=n)), 'forecast_qty':'1','method':'weekday_mean','horizon':28} for n in range(28)]
        doc=SimpleNamespace(company='C',status='Approved',forecast_origin='2026-11-13',planning_horizon=28,
            forecast_json=json.dumps(rows),name='F',method='weekday_mean',variant='Raw',data_source='test',check_permission=lambda _:None)
        with patch.object(adapter.frappe,'get_doc',return_value=doc):
            with self.assertRaises(ValueError):adapter.demands_from_version('F','C','2026-11-16')
            demands,meta=adapter.demands_from_version('F','C','2026-11-16',stale_policy='drop_past_targets')
            self.assertEqual(meta['dropped_historical_targets'],2);self.assertEqual(len(demands),26)
            with self.assertRaises(ValueError):adapter.demands_from_version('F','C','2026-11-12',stale_policy='drop_past_targets')
