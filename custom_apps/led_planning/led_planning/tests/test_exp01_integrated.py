import json
import unittest
from decimal import Decimal
from led_planning.engine.timed import plan
from led_planning.engine.capacity_schedule import compare
from led_planning.tools.exp01_integrated import OUT, inputs, evaluate, reproduce


class IntegratedExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.master=json.loads((OUT/'exp01_master_snapshot.json').read_text())
        cls.config=json.loads((OUT/'exp01_config.json').read_text())
        cls.paths,cls.actual=inputs()
        cls.rates={k:v['minutes_per_unit'] for k,v in cls.config['operations'].items()}
        cls.results=evaluate(cls.master,cls.paths,cls.actual,cls.rates)

    def test_reproduction_and_chronology(self):
        self.assertEqual(reproduce()['status'],'PASS')
        self.assertLessEqual(self.config['fit_end'],self.config['calibration_end'])
        self.assertLessEqual(self.config['calibration_end'],self.config['origin'])

    def test_independent_mts_bom_capacity_and_shortage(self):
        normal=self.results['S1_baseline'][0]; critical=self.results['S2_chip_shortage'][0]
        self.assertEqual(Decimal(normal['forecast_14d']['LED-DOWNLIGHT-12W']),172)
        self.assertEqual(Decimal(normal['fg_replenishment']['LED-DOWNLIGHT-12W']),172-40)
        self.assertEqual(Decimal(normal['gross_by_item']['DRIVER-ASSEMBLY-STANDARD']),132+156)
        self.assertEqual(Decimal(normal['gross_by_item']['RM-LED-CHIP-3030']),(132+156)*6)
        self.assertEqual(Decimal(normal['allocated_by_item']['RM-LED-CHIP-3030']),(132+156)*6)
        self.assertEqual(Decimal(critical['rm_shortages']['RM-LED-CHIP-3030']),1728)
        self.assertEqual(normal['schedule']['metrics']['total_hours'],(132+156)*6/60)
        self.assertEqual(critical['schedule']['metrics']['blocked_hours'],28.8)
        self.assertEqual(critical['schedule']['metrics']['scheduled_hours'],0)

    def test_shared_stock_is_allocated_once_across_fg(self):
        snapshot={'as_of_date':'2026-09-05','horizon_days':14,'boms':self.master['boms'],
          'available_stock':{'DRIVER-ASSEMBLY-STANDARD':100},'supplies':[],
          'policies':{i:{'action':'Manufacture' if bom else 'Purchase','lead_days':0} for i,bom in self.master['boms'].items()},
          'demands':[{'id':'A','item':'LED-DOWNLIGHT-12W','qty':132,'date':'2026-09-12'},
                     {'id':'B','item':'LED-DOWNLIGHT-9W','qty':156,'date':'2026-09-12'}]}
        rows=[r for r in plan(snapshot)['requirements'] if r['item']=='DRIVER-ASSEMBLY-STANDARD']
        self.assertEqual(sum(Decimal(r['allocated_qty']) for r in rows),100)
        self.assertEqual(sum(Decimal(r['net_qty']) for r in rows),188)

    def test_future_observation_changes_score_not_plan(self):
        altered=dict(self.actual); key=('LED-DOWNLIGHT-12W','2026-09-06');altered[key]+=1000
        result=evaluate(self.master,self.paths,altered,self.rates)
        for a,b in zip(self.results['S1_baseline'],result['S1_baseline']):
            self.assertEqual(a['fg_replenishment'],b['fg_replenishment'])
            self.assertNotEqual(a['mae'],b['mae'])

    def test_method_pair_and_scenario_isolation(self):
        for a,b in zip(self.results['S1_baseline'],self.results['S2_chip_shortage']):
            self.assertEqual(a['method'],b['method']);self.assertEqual(a['fg_replenishment'],b['fg_replenishment'])
            self.assertEqual(a['forecast_14d'],b['forecast_14d'])
            self.assertEqual(a['schedule']['metrics']['total_hours'],b['schedule']['metrics']['total_hours'])
            self.assertEqual(b['schedule']['metrics']['blocked_orders'],2)

    def test_independent_hypothetical_material_delay(self):
        jobs=[{'name':'LED-DOWNLIGHT-12W','qty':132,'hours':'13.2','due':'2026-09-12'},
              {'name':'LED-DOWNLIGHT-9W','qty':156,'hours':'15.6','due':'2026-09-12'}]
        ready={j['name']:'2026-09-14' for j in jobs}
        result=compare(jobs,'2026-09-05',8,ready_dates=ready)
        self.assertEqual([row['completion'] for row in result['rows']],['2026-09-15','2026-09-17'])
        self.assertEqual(result['rows'][0]['start'],'2026-09-14')
