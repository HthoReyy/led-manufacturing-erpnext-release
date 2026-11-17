import json
import unittest
from datetime import date, timedelta
from led_planning.tools.exp02_confirmation import OUT, SEEDS, ORIGINS, check_manifest, summarize


class ConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=check_manifest()
        cls.summary=json.loads((OUT/'summary.json').read_text())
        cls.rows=json.loads((OUT/'per_origin.json').read_text())
        cls.audit=json.loads((OUT/'independent_audit.json').read_text())

    def test_frozen_counts_and_non_overlapping_windows(self):
        self.assertEqual(len(self.rows),120)
        self.assertEqual(len(SEEDS),5)
        days=[date.fromisoformat(x) for x in ORIGINS]
        self.assertTrue(all((b-a).days>=14 for a,b in zip(days,days[1:])))
        self.assertEqual(self.audit['checks']['leakage_mutations'],20)

    def test_summary_reproduces_without_modifying_evidence(self):
        calculated,rows=summarize(persist=False)
        self.assertEqual(calculated,self.summary)
        self.assertEqual(rows,self.rows)

    def test_material_and_common_operating_conditions(self):
        for seed in SEEDS:
            for origin in ORIGINS:
                for method in self.manifest['methods']:
                    a=next(r for r in self.rows if (r['seed'],r['origin'],r['method'],r['scenario'])==(seed,origin,method,'S1_baseline'))
                    b=next(r for r in self.rows if (r['seed'],r['origin'],r['method'],r['scenario'])==(seed,origin,method,'S2_chip_shortage'))
                    self.assertEqual(a['fg'],b['fg']);self.assertEqual(a['metrics']['total_hours'],b['metrics']['total_hours'])
                    self.assertEqual(b['chip_shortage'],b['chip_gross'])
                    self.assertEqual(a['chip_shortage'],0)

    def test_audit_bom_stock_and_forecasts(self):
        self.assertEqual(self.audit['status'],'PASS')
        self.assertEqual(self.audit['checks']['mts_rounding'],180)
        self.assertGreater(self.audit['checks']['bom_rows'],3000)
        self.assertEqual(self.audit['rounding_interpretation']['wls_vs_ppc_wls']['same_decision'],20)
