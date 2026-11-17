"""Plot the saved experiment CSV using the existing Pillow dependency."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from led_planning.tools.run_mts_experiment import OUT


def main():
    rows=[r for r in csv.DictReader((OUT/'metrics.csv').open()) if r['scenario']=='S1_normal' and r['policy']=='lost_sales']
    img=Image.new('RGB',(1500,920),'white'); draw=ImageDraw.Draw(img)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    title=ImageFont.truetype(font,27); label=ImageFont.truetype(font,18); small=ImageFont.truetype(font,15)
    draw.text((70,25),'MTS synthetic holdout — S1 / lost sales',fill='#172b42',font=title)
    draw.text((70,70),'35 daily observations; equal initial state and policy; modeled costs in arbitrary units',fill='#34495e',font=label)
    panels=[(120,125,610,720,'Immediate fill rate',lambda r:float(r['fill_rate_immediate'])*100,'%'),
            (820,125,1310,720,'Total modeled cost proxy',lambda r:float(r['total_cost_proxy']),' units')]
    for left,top,right,bottom,heading,get,suffix in panels:
        values=[get(r) for r in rows]; scale=max(values)*1.2 or 1
        draw.text((left,top-5),heading,fill='#172b42',font=label)
        axis_top=top+55; axis_bottom=bottom-40
        draw.line((left,axis_top,left,axis_bottom,right,axis_bottom),fill='#253d51',width=2)
        for tick in range(5):
            y=axis_bottom-(axis_bottom-axis_top)*tick/4; value=scale*tick/4
            draw.line((left,y,right,y),fill='#dfe6ed',width=1)
            draw.text((left-70,y-9),f'{value:.0f}',fill='#475c6a',font=small)
        width=(right-left)/len(rows)
        for i,(r,value) in enumerate(zip(rows,values)):
            x=left+i*width+10; bar_right=left+(i+1)*width-10
            y=axis_bottom-(axis_bottom-axis_top)*value/scale
            color='#d06b3c' if r['method']=='ppc_wls' else '#437da5'
            draw.rectangle((x,y,bar_right,axis_bottom),fill=color)
            draw.text((x,y-22),f'{value:.1f}' if suffix=='%' else f'{value:.0f}',fill='#253d51',font=small)
            text=r['method'].replace('independent_daily','indep.').replace('seasonal_naive','seasonal').replace('weekday_mean','weekday')
            tx=(x+bar_right-draw.textlength(text,font=small))/2
            draw.text((tx,axis_bottom+10),text,fill='#253d51',font=small)
    draw.text((70,845),'Synthetic non-posting model; figures are not a real factory service guarantee or financial cost.',fill='#34495e',font=label)
    img.save(OUT/'s1_lost_sales_comparison.png')
    print('Wrote',OUT/'s1_lost_sales_comparison.png')

if __name__=='__main__': main()
