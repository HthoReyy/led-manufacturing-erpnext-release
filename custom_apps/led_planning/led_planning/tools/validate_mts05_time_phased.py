"""Independent exhaustive lot search for deterministic daily-balance fixtures."""
import json
import random
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
from led_planning.engine.mts_time_phased import calculate


def main():
    rng=random.Random(20261112);origin=date(2026,1,1); cases=5000
    for trial in range(cases):
        opening=rng.randrange(0,25);multiple=rng.randrange(1,7);safety=rng.randrange(0,8)
        demand=[rng.randrange(0,10) for _ in range(5)]
        firm=[rng.randrange(0,7) for _ in range(5)]
        planned=[rng.randrange(0,7) for _ in range(5)]
        due_offset=rng.randrange(1,5)
        inp={'as_of_date':str(origin),'protection_end':str(origin+timedelta(days=5)),
             'required_receipt_date':str(origin+timedelta(days=due_offset)),
             'eligible_on_hand':opening,'safety_stock':safety,'order_multiple':multiple,
             'forecasts':[{'date':str(origin+timedelta(days=i+1)),'origin':str(origin),'version':'A','qty':q} for i,q in enumerate(demand)],
             'firm_receipts':[{'source':f'WO-{i}','date':str(origin+timedelta(days=i+1)),'qty':q} for i,q in enumerate(firm)],
             'draft_coverage':[{'source':f'MR-{i}','date':str(origin+timedelta(days=i+1)),'qty':q} for i,q in enumerate(planned)]}
        result=calculate(inp)
        expected=0
        while True:
            balance=opening; feasible=True
            for day in range(1,6):
                balance+=firm[day-1]+planned[day-1]+(expected if day==due_offset else 0)
                balance-=demand[day-1]+(safety if day==5 else 0)
                if day>=due_offset and balance<0:feasible=False
            if feasible:break
            expected+=multiple
        assert Decimal(result['additional_qty'])==expected,(trial,inp,result,expected)
    out={'status':'PASS','seed':20261112,'cases':cases,'method':'independent exhaustive search for smallest lot satisfying each post-receipt daily bucket',
         'scope':'pure dated engine; not ERP integration or concurrent claims'}
    path=Path.home()/'led_planning_artifacts/mts05_time_phased_numeric.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():raise RuntimeError('Refusing to overwrite evidence')
    path.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))


if __name__=='__main__':main()
