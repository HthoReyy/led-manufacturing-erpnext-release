"""Independent brute-force order multiple check over deterministic fixtures."""
import json, random
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
from led_planning.engine.mts import calculate


def main():
    rng=random.Random(20261111); start=date(2026,1,1)
    for trial in range(5000):
        days=4; forecast=[rng.randrange(0,30) for _ in range(days)]
        onhand=rng.randrange(0,150); reserved=rng.randrange(0,onhand+1); confirmed=[rng.randrange(0,15) for _ in range(days)]
        linked=min(reserved,sum(confirmed),rng.randrange(0,25)); left=linked; commits=[]
        for i,qty in enumerate(confirmed):
            used=min(qty,left); left-=used
            commits.append({'source':f'SO-{i}','date':str(start+timedelta(days=i+1)),'qty':qty,'reserved_qty':used})
        pipeline=rng.randrange(0,50); safety=rng.randrange(0,30); multiple=rng.randrange(1,11); coverage=rng.randrange(0,80)
        inp={'as_of_date':str(start),'review_days':2,'lead_days':2,
             'forecast':[{'date':str(start+timedelta(days=i+1)),'qty':q} for i,q in enumerate(forecast)],
             'on_hand':onhand,'reserved':reserved,'commitments':commits,
             'receipts':[{'source':'W1','date':str(start+timedelta(days=10)),'qty':pipeline}],
             'safety_stock':{'type':'fixed','qty':safety},'order_multiple':multiple,
             'draft_claims':[{'source':'M1','qty':coverage}]}
        result=calculate(inp)
        residual=sum(max(0,f-c) for f,c in zip(forecast,confirmed))
        target=residual+safety
        position=onhand-reserved+pipeline-(sum(confirmed)-linked)
        required=max(0,target-position)
        expected=0
        while coverage+expected<required: expected+=multiple
        assert Decimal(result['new_replenishment_qty'])==expected,(trial,inp,result,expected)
        assert int(Decimal(result['new_replenishment_qty']))%multiple==0
    out={'status':'PASS','seed':20261111,'cases':5000,'reference':'independent exhaustive multiple search; random dated forecast, attributed demand, pipeline, claims and lot sizes'}
    path=Path.home()/'led_planning_artifacts/independent_numeric_validation.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out))

if __name__=='__main__': main()
