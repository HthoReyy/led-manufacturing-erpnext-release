frappe.pages['mts-inventory-planning'].on_page_load = function(wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __('MTS Inventory Planning'), single_column: true});
    page.add_inner_button(__('Generate Forecast'),()=>frappe.new_doc('LED Forecast Version',{company:company.get_value()}));
    const box = $('<div class="mts-form"></div>').appendTo(page.main);
    const out = $('<div class="mts-results"></div>').appendTo(page.main);
    function field(label, name, type, opts, value, required = true) {
        const control = frappe.ui.form.make_control({parent: box, df: {label: __(label), fieldname: name, fieldtype: type, options: opts || '', reqd: required}, render_input: true});
        if (value !== undefined) control.set_value(value);
        return control;
    }
    const company = field('Company', 'company', 'Link', 'Company');
    const fg = field('Finished Goods Warehouse', 'fg_warehouse', 'Link', 'Warehouse');
    const version = field('Approved Forecast Version', 'forecast_version', 'Link', 'LED Forecast Version');
    const reusePolicy = field('Forecast Reuse Policy', 'reuse_policy', 'Select', 'Require matching origin\nReuse Existing Forecast / Drop Past Targets', 'Require matching origin');
    company.df.change = async () => {
        if (!company.get_value()) return;
        const r = await frappe.call({method:'led_planning.adapters.forecast_generation.planning_defaults',args:{company:company.get_value()}});
        warehouses.set_value(r.message.warehouses.join(', ')); fg.set_value(r.message.fg_warehouse);
        version.set_value('');
    };
    const coverage = $('<p class="text-muted"></p>').appendTo(box);
    version.df.change = async () => {
        if (!version.get_value()) return;
        const d = await frappe.db.get_doc('LED Forecast Version',version.get_value());
        const rows = JSON.parse(d.forecast_json); const dates = rows.map(r=>r.forecast_date).sort();
        const dropped = new Set(dates.filter(v=>v<asof.get_value())).size;
        coverage.text(`Origin: ${d.forecast_origin}; targets: ${dates[0]} to ${dates.at(-1)}; past days: ${dropped}. Protection coverage is checked by server on Preview.`);
    };
    version.get_query = () => ({filters:{company:company.get_value(),status:'Approved'}});
    const asof = field('Planning Date', 'as_of_date', 'Date', null, frappe.datetime.get_today());
    const warehouses = field('Planning Warehouses (comma separated)', 'warehouses', 'Data');
    const items = field('Finished Goods Items (comma separated; blank for all)', 'items', 'Data', null, undefined, false);
    const review = field('Review Period (days)', 'review_days', 'Int', null, 7);
    const lead = field('Replenishment Lead Time (days)', 'lead_days', 'Int', null, 7);
    const safetyMode = field('Safety Stock Policy', 'safety_mode', 'Select', 'Fixed\nForecast Error', 'Fixed');
    const safety = field('Fixed Safety Stock per item', 'safety_stock', 'Float', null, 0);
    const errors = field('Calibration Errors (comma separated, actual minus forecast)', 'calibration_errors', 'Data', null, undefined, false);
    const quantile = field('Error Quantile (0 to 1)', 'error_quantile', 'Float', null, 0.9);
    const multiple = field('Order Multiple', 'order_multiple', 'Float', null, 1);
    $('<p class="text-muted"></p>').text(__('Current stock snapshot only. Eligible Sales Orders, direct reservations and verified deliveries are counted by order line. Returns and ambiguous document lineage require review. Recommendations do not guarantee capacity or material feasibility.')).appendTo(box);
    const actions = $('<div class="mb-4"></div>').appendTo(box);
    const preview = $('<button class="btn btn-primary btn-sm mts-preview"></button>').text(__('Calculate MTS')).appendTo(actions);
    const transfer = $('<button class="btn btn-default btn-sm ml-2 mts-transfer" disabled></button>').text(__('Transfer to MRP')).appendTo(actions);
    function payload() {
        const errorValues = (errors.get_value() || '').split(',').map(x=>x.trim()).filter(Boolean);
        const stockPolicy = safetyMode.get_value() === 'Forecast Error'
            ? {type:'forecast_error', errors:errorValues, quantile:quantile.get_value()}
            : {type:'fixed', qty:safety.get_value()};
        const data = {company: company.get_value(), as_of_date: asof.get_value(), horizon_days: 28,
            inputs: {warehouses: (warehouses.get_value() || '').split(',').map(x=>x.trim()).filter(Boolean),
                mts: {fg_warehouse: fg.get_value(), forecast_version: version.get_value(), stale_policy:reusePolicy.get_value().startsWith('Reuse') ? 'drop_past_targets' : null, default_policy: {
                    review_days: review.get_value(), lead_days: lead.get_value(), safety_stock:stockPolicy, order_multiple: multiple.get_value()}}}};
        const selectedItems = (items.get_value() || '').split(',').map(x=>x.trim()).filter(Boolean);
        if (selectedItems.length) data.inputs.mts.items = selectedItems;
        if (!data.company || !data.as_of_date || !data.inputs.mts.fg_warehouse || !data.inputs.mts.forecast_version || !data.inputs.warehouses.length)
            throw new Error(__('Complete company, warehouse, forecast, date and planning warehouses.'));
        return data;
    }
    let approvedInputs = null, approvedDigest = null;
    box.on('input change', 'input, select', () => { approvedInputs = null; approvedDigest = null; transfer.prop('disabled', true); });
    function esc(v) { return frappe.utils.escape_html(String(v ?? '')); }
    function show(d) {
        coverage.text(JSON.stringify(d.mts.forecast_version));
        const rows=(d.mts.items || []).map(x=>`<tr><td>${esc(x.item)}</td><td>${esc(x.forecast_demand)}</td><td>${esc(x.eligible_on_hand)}</td><td>${esc(x.scheduled_receipts)}</td><td>${esc(x.committed_demand)}</td><td>${esc(x.safety_stock)}</td><td>${esc(x.target_stock)}</td><td>${esc(x.inventory_position)}</td><td>${esc(x.total_replenishment_obligation)}</td><td>${esc(x.draft_claim_coverage)}</td><td>${esc(x.submitted_request_coverage)}</td><td>${esc(x.unrounded_incremental_qty)}</td><td>${esc(x.new_replenishment_qty)}</td><td>${esc(x.status)}</td><td>${esc(x.dated_additional_qty)}</td><td>${esc(x.required_receipt_date)}</td><td>${esc(x.production_release_date)}</td><td>${esc(x.completed_manufacturing_qty)}</td><td>${esc(x.unallocated_planning_qty)}</td><td><details><summary>Trace</summary><pre>${esc(JSON.stringify(x,null,2))}</pre></details></td></tr>`).join('');
        const exceptions=(d.exceptions || []).map(x=>`<li>${esc(x.item)} ${esc(x.reason)}</li>`).join('');
        const warnings=(d.mts.items || []).flatMap(x=>(x.warnings || []).map(w=>`<li>${esc(x.item)}: ${esc(w)}${Number(x.excess_planning_coverage) > 0 && w.includes('coverage exceeds') ? ` (${esc(x.excess_planning_coverage)})` : ''}</li>`)).join('');
        out.html(`<h4>${__('Inventory decisions')}</h4><div class="table-responsive"><table class="table table-bordered mts-decisions"><thead><tr><th>Item</th><th>Protection forecast</th><th>Eligible stock</th><th>Receipts</th><th>Commitments</th><th>Safety stock</th><th>Target</th><th>Position</th><th>Total obligation</th><th>Draft coverage</th><th>Submitted request coverage</th><th>Unrounded delta</th><th>New qty</th><th>Status</th><th>Dated qty</th><th>Receipt</th><th>Release</th><th>Completed manufacturing</th><th>Unallocated planning coverage</th><th>Trace</th></tr></thead><tbody>${rows}</tbody></table></div><p>${__('MRP requirements')}: ${esc(d.requirement_count)}; ${__('shortages')}: ${esc(d.shortage_count)}; ${__('recommendations')}: ${esc(d.recommendation_count)}</p><ul>${exceptions}${warnings}</ul><p>${__('Review the decision, then transfer. Items marked Needs Review are excluded from MRP. The server recalculates with current data before saving the MRP Run.')}</p>`);
    }
    preview.on('click', async () => {
        transfer.prop('disabled', true); approvedInputs=null;
        try { const data=payload(); const r=await frappe.call({method:'led_planning.adapters.mts.preview', args:data, freeze:true});
            show(r.message); approvedInputs=JSON.stringify(data); approvedDigest=r.message.snapshot_digest; transfer.prop('disabled', false);
        } catch(e) { frappe.msgprint(__(e.message || 'Calculation failed; inspect the server message.')); }
    });
    transfer.on('click', async () => {
        try { const data=payload(); if (!approvedInputs || JSON.stringify(data)!==approvedInputs) throw new Error(__('Inputs changed; calculate again.'));
            const r=await frappe.call({method:'led_planning.adapters.mts.create_mrp', args:{...data, snapshot_digest:approvedDigest}, freeze:true});
            approvedInputs=null; transfer.prop('disabled',true);
            const link=$('<p class="mts-created"></p>').appendTo(out);
            $('<a></a>').attr('href','/app/led-mrp-run/'+encodeURIComponent(r.message.run)).text(__('Open MRP Run {0}',[r.message.run])).appendTo(link);
        } catch(e) { frappe.msgprint(__(e.message || 'Transfer failed; inspect the server message.')); }
    });
};
