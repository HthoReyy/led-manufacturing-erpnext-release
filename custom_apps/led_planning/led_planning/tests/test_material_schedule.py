import unittest
from led_planning.engine.capacity_schedule import compare, material_readiness


class MaterialSchedulingTests(unittest.TestCase):
    def setUp(self):
        self.jobs=[{'name':'A','qty':2,'hours':4,'due':'2026-11-12','materials':[{'item':'X','warehouse':'W','required':2}]},
                   {'name':'B','qty':2,'hours':4,'due':'2026-11-13','materials':[{'item':'X','warehouse':'W','required':2}]}]
    def test_shared_stock_is_allocated_once(self):
        result=material_readiness(self.jobs,{('X','W'):2},'2026-11-11')
        self.assertEqual([x['status'] for x in result['orders']],['Ready','Shortage'])
        self.assertEqual(result['orders'][1]['materials'][0]['shortage_now'],'2')
        schedule=compare(self.jobs,'2026-11-11',8,ready_dates=result['ready_dates'])
        self.assertEqual(schedule['metrics']['blocked_orders'],1)
        self.assertEqual(schedule['metrics']['blocked_hours'],4)
        self.assertEqual(schedule['metrics']['period_utilization_pct'],50)
    def test_priority_changes_owner_of_shared_stock(self):
        r=material_readiness(self.jobs,{('X','W'):2},'2026-11-11',priority='B')
        self.assertEqual(r['orders'][0]['work_order'],'B');self.assertEqual(r['orders'][0]['status'],'Ready')
        self.assertIsNone(r['ready_dates']['A'])
    def test_hypothetical_date_delays_without_creating_stock(self):
        r=material_readiness(self.jobs,{('X','W'):0},'2026-11-11',hypothetical_date='2026-11-13')
        self.assertEqual([o['status'] for o in r['orders']],['Awaiting Receipt','Awaiting Receipt'])
        self.assertEqual(r['hypothetical_additions'][0]['qty'],'4')
        s=compare(self.jobs,'2026-11-11',8,ready_dates=r['ready_dates'])
        self.assertEqual(s['rows'][0]['start'],'2026-11-13')
        self.assertEqual(s['metrics']['delayed_orders'],1)
        self.assertEqual(s['metrics']['period_utilization_pct'],100/3)
    def test_waiting_priority_does_not_block_ready_order(self):
        s=compare(self.jobs,'2026-11-11',8,priority='A',ready_dates={'A':'2026-11-13','B':'2026-11-11'})
        self.assertEqual(s['batches'][0]['work_order'],'B')
        self.assertEqual(s['rows'][0]['start'],'2026-11-13')
    def test_invalid_date_and_ambiguous_owner_fail_closed(self):
        with self.assertRaises(ValueError): material_readiness(self.jobs,{},'2026-11-11',hypothetical_date='2026-11-10')
        jobs=[{**self.jobs[0],'materials':[{'item':'X','warehouse':None,'required':2}]}]
        self.assertEqual(material_readiness(jobs,{},'2026-11-11')['orders'][0]['status'],'Needs Review')
    def test_split_and_ready_date_conserve_quantity(self):
        r=compare(self.jobs,'2026-11-11',8,split_order='A',split_qty=1,ready_dates={'A':'2026-11-12','B':'2026-11-12'})
        self.assertEqual(sum(b['qty'] for b in r['batches'] if b['work_order']=='A'),2)
        self.assertTrue(all(x['planned_hours']<=8 for x in r['daily']))

    def test_undated_stock_allocation_matches_capacity_queue(self):
        jobs=[{**j,'due':None} for j in reversed(self.jobs)]
        r=material_readiness(jobs,{('X','W'):2},'2026-11-11')
        self.assertEqual([o['work_order'] for o in r['orders']],['A','B'])
        self.assertEqual(r['ready_dates'],{'A':'2026-11-11','B':None})
        schedule=compare(jobs,'2026-11-11',8,ready_dates=r['ready_dates'])
        self.assertEqual(schedule['metrics']['blocked_orders'],1)
        self.assertIsNone(schedule['metrics']['delayed_orders'])

    def test_mixed_due_dates_assign_stock_to_dated_work_first(self):
        jobs=[{**self.jobs[0],'due':None},self.jobs[1]]
        r=material_readiness(jobs,{('X','W'):2},'2026-11-11')
        self.assertEqual([o['work_order'] for o in r['orders']],['B','A'])
        self.assertEqual(r['ready_dates']['B'],'2026-11-11')
