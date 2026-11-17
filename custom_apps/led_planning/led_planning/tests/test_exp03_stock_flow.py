import json
import unittest
from decimal import Decimal
from led_planning.tools.exp03_stock_flow import OUT, trajectory, check, build, summarize


class StockFlowTests(unittest.TestCase):
    def test_known_four_day_example(self):
        r=trajectory('FG','2026-01-01',[4,4,4,3],[4,4,4,1],initial=5,lead=3,review=1)
        self.assertEqual([x['receipt'] for x in r['daily']],['0','0','0','10','0'])
        self.assertEqual([x['ending'] for x in r['daily']],['5','1','0','6','5'])
        self.assertEqual(Decimal(r['metrics']['lost']),3)
        self.assertEqual(Decimal(r['metrics']['total_cost']),Decimal('18.2'))
    def test_blocked_order_never_arrives(self):
        r=trajectory('FG','2026-01-01',[4,4,4,3],[4,4,4,1],initial=5,lead=3,review=1,blocked=True)
        self.assertEqual(Decimal(r['metrics']['receipt_qty']),0)
        self.assertEqual(Decimal(r['metrics']['outstanding']),10)
        self.assertEqual(Decimal(r['metrics']['lost']),8)
    def test_forecast_horizon_validation(self):
        with self.assertRaises(ValueError): trajectory('FG','2026-01-01',[4],[4],initial=5,lead=3,review=1)
        with self.assertRaises(ValueError): trajectory('FG','2026-01-01',[4,4,4,-1],[4,4,4,1],initial=5,lead=3,review=1)
    def test_replay_and_aggregate_without_database(self):
        self.assertEqual(check()['episodes'],120)
        episodes=build()
        self.assertEqual(episodes,json.loads((OUT/'raw_episodes.json').read_text()))
        self.assertEqual(summarize(episodes),json.loads((OUT/'summary.json').read_text()))
        self.assertEqual(json.loads((OUT/'independent_audit.json').read_text())['checks']['daily_flow_rows'],5040)
