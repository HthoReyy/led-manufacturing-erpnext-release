import unittest
from datetime import date
from decimal import Decimal
from led_planning.tools.run_mts_experiment import MTSSimulator


class MTSFulfillmentTests(unittest.TestCase):
    def simulator(self, mode):
        master={'boms':{'FG':{'output_qty':'1','components':[]}},'items':{'FG':{'category':'FG'}},
                'manufacturing':{},'capacities':{},'primary_workstation':'W'}
        return MTSSimulator(master,{'opening_inventory':{'FG':'2'}},date(2026,1,1),mode)

    def test_lost_sales_do_not_become_future_backlog(self):
        sim=self.simulator('lost_sales')
        sim._fulfill(date(2026,1,2),{'FG':10})
        self.assertEqual(sim.lost['FG'],Decimal(8)); self.assertEqual(sim.backlog['FG'],Decimal(0))
        sim.on_hand['FG']+=5; sim._fulfill(date(2026,1,3),{'FG':2})
        self.assertEqual(sim.on_hand['FG'],Decimal(3)); self.assertEqual(sim.immediate['FG'],Decimal(4))
        self.assertEqual(sim.lost['FG'],Decimal(8))

    def test_backorders_are_fulfilled_before_new_demand(self):
        sim=self.simulator('backorder')
        sim._fulfill(date(2026,1,2),{'FG':10})
        self.assertEqual(sim.backlog['FG'],Decimal(8))
        sim.on_hand['FG']+=5; sim._fulfill(date(2026,1,3),{'FG':2})
        self.assertEqual(sim.backlog['FG'],Decimal(5)); self.assertEqual(sim.immediate['FG'],Decimal(2))
        self.assertEqual(sim.backlog_unit_days,Decimal(13)); self.assertEqual(sim.lost['FG'],Decimal(0))

if __name__=='__main__': unittest.main()
