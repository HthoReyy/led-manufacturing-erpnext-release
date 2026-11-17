frappe.ui.form.on('LED Forecast Version', {
    refresh(frm) {
        const advanced=['forecast_json','reconciliation_json','calibration_json','model_config_reference'];
        advanced.forEach(f=>frm.toggle_display(f,false));
        frm.add_custom_button(__('Show Audit Details'),()=>advanced.forEach(f=>frm.toggle_display(f,true)));
        if (frappe.user_roles.some(r=>['System Manager','Manufacturing Manager'].includes(r))) {
            frm.add_custom_button(__('Generate Forecast'),()=>generateForecast(frm));
            if (!frm.is_new() && frm.doc.status==='Draft') frm.add_custom_button(__('Approve'),async()=>{
                await frm.set_value('status','Approved'); await frm.save();
            });
        }
        if (frm.doc.forecast_json) {
            const rows=JSON.parse(frm.doc.forecast_json);const dates=rows.map(r=>r.forecast_date).sort();
            frm.dashboard.set_headline_alert(`${frappe.utils.escape_html(frm.doc.name)}: ${dates[0]} → ${dates.at(-1)}, ${rows.length} rows; ${frappe.utils.escape_html(frm.doc.method)}. Inspect Reconciliation Details for limited-mode/fallback provenance.`);
        }
    }
});
function generateForecast(frm) {
    const dialog=new frappe.ui.Dialog({title:__('Generate Forecast — explicit synthetic test data'),fields:[
        {fieldname:'company',label:'Company',fieldtype:'Link',options:'Company',default:frm.doc.company,reqd:1},
        {fieldname:'items',label:'Items (comma separated)',fieldtype:'Data',default:'LED-DOWNLIGHT-9W,LED-DOWNLIGHT-12W',reqd:1},
        {fieldname:'origin',label:'Forecast origin',fieldtype:'Date',default:frappe.datetime.get_today(),reqd:1},
        {fieldname:'coverage_end',label:'Coverage end date',fieldtype:'Date',default:'2027-03-31',reqd:1},
        {fieldname:'method',label:'Method',fieldtype:'Select',options:'weekday_mean\nppc_wls\nwls\nols\nseasonal_naive'},
        {fieldname:'data_source',label:'Data source',fieldtype:'Select',options:'Synthetic LED'},
        {fieldname:'delta',label:'PPC width (fixed; limited mode)',fieldtype:'Select',options:'0.05\n0\n0.025\n0.10'},
        {fieldname:'review_days',label:'Review days',fieldtype:'Int',default:7},
        {fieldname:'lead_days',label:'Lead days',fieldtype:'Int',default:7},
        {fieldname:'reuse',label:'Reuse identical stored version',fieldtype:'Check',default:1},
        {fieldname:'preview',fieldtype:'HTML'}
    ],primary_action_label:__('Preview Results'),primary_action:async()=>{
        const args=dialog.get_values();args.items=JSON.stringify(args.items.split(',').map(x=>x.trim()).filter(Boolean));
        const r=await frappe.call({method:'led_planning.adapters.forecast_generation.generate_version',args,freeze:true});
        dialog.fields_dict.preview.$wrapper.html('<pre>'+frappe.utils.escape_html(JSON.stringify({metadata:r.message.metadata,rows:r.message.rows.slice(0,10)},null,2))+'</pre>');
        dialog.set_secondary_action(async()=>{
            const saved=await frappe.call({method:'led_planning.adapters.forecast_generation.generate_version',args:{...args,save:1},freeze:true});
            dialog.hide();frappe.set_route('Form','LED Forecast Version',saved.message.version);
        });dialog.set_secondary_action_label(__('Save as Forecast Version'));
    }});dialog.show();
}
