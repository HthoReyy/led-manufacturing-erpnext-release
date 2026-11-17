import unittest
from led_planning.engine.capacity_schedule import compare


class CapacityScheduleTests(unittest.TestCase):
    def setUp(self):
        self.jobs=[{'name':'A','qty':72,'hours':12,'due':'2026-11-12'},
                   {'name':'B','qty':48,'hours':8,'due':'2026-11-13'}]

    def test_baseline_load_and_finite_capacity(self):
        r=compare(self.jobs,'2026-11-11',8)
        self.assertEqual(r['metrics']['initial_load_pct'],250)
        self.assertEqual(r['metrics']['initial_overload_hours'],12)
        self.assertEqual([x['completion'] for x in r['rows']],['2026-11-12','2026-11-13'])
        self.assertEqual([x['planned_hours'] for x in r['daily']],[8,8,4])
        self.assertEqual(compare(self.jobs,'2026-11-11',8),r)

    def test_priority_is_a_tradeoff_not_extra_capacity(self):
        r=compare(self.jobs,'2026-11-11',8,priority='B')
        self.assertEqual([(x['name'],x['completion']) for x in r['rows']], [('B','2026-11-11'),('A','2026-11-13')])
        self.assertEqual(r['metrics']['delayed_orders'],1)
        self.assertEqual(r['metrics']['total_hours'],20)

    def test_split_conserves_quantity_and_time(self):
        r=compare(self.jobs,'2026-11-11',8,split_order='A',split_qty=36)
        self.assertEqual([(x['work_order'],x['qty'],x['hours']) for x in r['batches']],
                         [('A',36,6),('B',48,8),('A',36,6)])
        self.assertEqual(r['rows'][0]['first_batch_completion'],'2026-11-11')
        self.assertEqual(r['rows'][0]['completion'],'2026-11-13')
        self.assertTrue(all(x['planned_hours']<=x['available_hours'] for x in r['daily']))

    def test_committed_capacity_is_reserved(self):
        r=compare(self.jobs,'2026-11-11',8,committed={'2026-11-11':3})
        self.assertEqual(r['daily'][0]['planned_hours'],5)
        self.assertEqual(r['metrics']['initial_overload_hours'],15)
        with self.assertRaises(ValueError): compare(self.jobs,'2026-11-11',8,committed={'2026-11-11':9})

    def test_reject_invalid_splits_and_capacity(self):
        for size in (0,73,1.5):
            with self.assertRaises(ValueError): compare(self.jobs,'2026-11-11',8,split_order='A',split_qty=size)
        with self.assertRaises(ValueError): compare(self.jobs,'2026-11-11',0)
        with self.assertRaises(ValueError): compare(self.jobs,'2026-11-11',8,priority='C')

    def test_undated_orders_keep_capacity_and_have_no_lateness(self):
        jobs=[{'name':'WO04','qty':120,'hours':12,'due':None},
              {'name':'WO05','qty':80,'hours':8,'due':None}]
        r=compare(jobs,'2026-11-17',8)
        self.assertEqual([x['completion'] for x in r['rows']],['2026-11-18','2026-11-19'])
        self.assertTrue(all(x['due'] is None and x['lateness_days'] is None for x in r['rows']))
        self.assertEqual(r['metrics']['total_hours'],20)
        self.assertEqual(r['metrics']['undated_orders'],2)
        self.assertEqual(r['metrics']['lateness_evaluated_orders'],0)
        for key in ('delayed_orders','on_time_orders','total_lateness_days'):
            self.assertIsNone(r['metrics'][key])
        self.assertEqual(compare(list(reversed(jobs)),'2026-11-17',8),r)

    def test_undated_priority_and_split_preserve_hours_and_quantity(self):
        jobs=[{'name':'A','qty':120,'hours':12}, {'name':'B','qty':80,'hours':8,'due':None}]
        priority=compare(jobs,'2026-11-17',8,priority='B')
        self.assertEqual(priority['rows'][0]['name'],'B')
        self.assertEqual(priority['rows'][0]['completion'],'2026-11-17')
        split=compare(jobs,'2026-11-17',8,split_order='A',split_qty=60)
        self.assertEqual([(b['work_order'],b['qty'],b['hours']) for b in split['batches']],
                         [('A',60,6),('B',80,8),('A',60,6)])
        self.assertEqual(split['rows'][0]['first_batch_completion'],'2026-11-17')
        self.assertEqual(split['rows'][0]['completion'],'2026-11-19')
        self.assertTrue(all(d['planned_hours']<=8 for d in split['daily']))

    def test_mixed_due_dates_sort_dated_first_and_measure_only_dated_orders(self):
        jobs=[{'name':'A','qty':1,'hours':8,'due':None},
              {'name':'B','qty':1,'hours':8,'due':'2026-11-17'}]
        r=compare(jobs,'2026-11-17',8)
        self.assertEqual([x['name'] for x in r['rows']],['B','A'])
        self.assertEqual(r['metrics']['on_time_orders'],1)
        self.assertEqual(r['metrics']['lateness_evaluated_orders'],1)
        priority=compare(jobs,'2026-11-17',8,priority='A')
        self.assertEqual(priority['metrics']['delayed_orders'],1)
        self.assertEqual(priority['rows'][1]['lateness_days'],1)

    def test_missing_due_does_not_bypass_invalid_nonempty_date(self):
        for value in ('invalid','None',False):
            with self.assertRaises(ValueError):compare([{**self.jobs[0],'due':value}],'2026-11-11',8)

    def test_undated_blocked_work_has_no_lateness_or_schedule(self):
        jobs=[{**j,'due':None} for j in self.jobs]
        r=compare(jobs,'2026-11-11',8,ready_dates={'A':None,'B':None})
        self.assertEqual(r['metrics']['blocked_orders'],2)
        self.assertEqual(r['metrics']['scheduled_hours'],0)
        self.assertTrue(all(row['completion'] is None for row in r['rows']))
        self.assertIsNone(r['metrics']['total_lateness_days'])
