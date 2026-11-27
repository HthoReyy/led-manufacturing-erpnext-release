frappe.pages['mts-inventory-planning'].on_page_load = function(wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __('MTS Inventory Planning'), single_column: true});
    const horizonDays = 28;
    page.add_inner_button(__('Generate Forecast'),()=>frappe.new_doc('LED Forecast Version',{company:company.get_value()}));
    page.add_inner_button(__('Demand Forecast Explorer'), () => frappe.set_route('demand-forecast-explorer'));
    const box = $('<div class="mts-form"></div>').appendTo(page.main);
    $('<p class="text-muted"></p>').text(__('Plan short-term finished goods replenishment with materials prepared for the cycle. Use Demand Forecast Explorer for longer-term demand.')).appendTo(box);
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
    let forecast = null;
    version.df.change = async () => {
        forecast = null;
        coverage.empty();
        const name = version.get_value();
        if (!name) return;
        const doc = await frappe.db.get_doc('LED Forecast Version', name);
        if (name !== version.get_value()) return;
        const rows = JSON.parse(doc.forecast_json);
        const dates = rows.map(row => row.forecast_date).sort();
        const byItem = new Map();
        for (const {item_code, forecast_date} of rows) {
            if (!byItem.has(item_code)) byItem.set(item_code, new Set());
            byItem.get(item_code).add(forecast_date);
        }
        forecast = {doc, byItem};
        coverage.text(__('Forecast origin {0}. Forecast coverage {1} to {2}.', [doc.forecast_origin, dates[0], dates.at(-1)]));
    };
    version.get_query = () => ({filters:{company:company.get_value(),status:'Approved'}});
    const asof = field('Planning Date', 'as_of_date', 'Date', null, frappe.datetime.get_today());
    const warehouses = field('Planning Warehouses (comma separated)', 'warehouses', 'Data');
    const items = field('Finished Goods Items (comma separated; blank for all)', 'items', 'Data', null, undefined, false);
    const review = field('Review Period (days)', 'review_days', 'Int', null, 7);
    const lead = field('Replenishment Lead Time (days)', 'lead_days', 'Int', null, 7);
    const periodInfo = $('<p class="mts-period-info"></p>').appendTo(box);
    const periodWarning = $('<p class="text-warning"></p>').appendTo(box);
    const dateAfter = (day, days) => frappe.datetime.add_days(day, days).slice(0, 10);
    function updatePeriod() {
        const day = asof.get_value(), r = review.get_value(), l = lead.get_value();
        const total = r + l;
        const details = [__('Planning horizon {0} days.', [horizonDays])];
        if (day && Number.isInteger(r) && Number.isInteger(l) && r > 0 && l >= 0 && total <= 366) {
            details.push(__('Protection period {0} + {1} = {2} days.', [r, l, total]));
            details.push(__('Forecast demand period {0} to {1}. Required receipt date {2}.',
                [dateAfter(day, 1), dateAfter(day, total), dateAfter(day, l)]));
        }
        periodInfo.text(details.join(' '));
        periodWarning.text(total > horizonDays && total <= 366 && l <= horizonDays
            ? __('Forecast protection extends beyond the {0}-day MRP horizon. Preview requires forecast data throughout the protection period.', [horizonDays])
            : '');
    }
    asof.df.change = review.df.change = lead.df.change = updatePeriod;
    updatePeriod();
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
        const data = {company: company.get_value(), as_of_date: asof.get_value(), horizon_days: horizonDays,
            inputs: {warehouses: (warehouses.get_value() || '').split(',').map(x=>x.trim()).filter(Boolean),
                mts: {fg_warehouse: fg.get_value(), forecast_version: version.get_value(), stale_policy:reusePolicy.get_value().startsWith('Reuse') ? 'drop_past_targets' : null, default_policy: {
                    review_days: review.get_value(), lead_days: lead.get_value(), safety_stock:stockPolicy, order_multiple: multiple.get_value()}}}};
        const selectedItems = (items.get_value() || '').split(',').map(x=>x.trim()).filter(Boolean);
        if (selectedItems.length) data.inputs.mts.items = selectedItems;
        if (!data.company || !data.as_of_date || !data.inputs.mts.fg_warehouse || !data.inputs.mts.forecast_version || !data.inputs.warehouses.length)
            throw new Error(__('Complete company, warehouse, forecast, date and planning warehouses.'));
        const {review_days, lead_days} = data.inputs.mts.default_policy;
        if (!Number.isInteger(review_days) || review_days < 1)
            throw new Error(__('Enter a review period of at least one whole day.'));
        if (!Number.isInteger(lead_days) || lead_days < 0 || lead_days > horizonDays)
            throw new Error(__('Enter a replenishment lead time from 0 to {0} whole days so the required receipt falls within the MRP horizon.', [horizonDays]));
        const protection = review_days + lead_days;
        if (protection > 366) throw new Error(__('The combined review period and lead time must be 366 days or less.'));
        if (forecast && forecast.doc.name === data.inputs.mts.forecast_version) {
            const origin = forecast.doc.forecast_origin;
            if (origin > data.as_of_date) throw new Error(__('Choose a forecast with an origin on or before the planning date.'));
            if (origin < data.as_of_date && !data.inputs.mts.stale_policy)
                throw new Error(__('This forecast was issued before the planning date. Select Reuse Existing Forecast / Drop Past Targets or choose a matching forecast.'));
            const codes = selectedItems.length ? selectedItems : [...forecast.byItem.keys()].filter(code =>
                [...forecast.byItem.get(code)].some(day => day >= data.as_of_date));
            for (let offset = 1; offset <= protection; offset++) {
                const day = dateAfter(data.as_of_date, offset);
                const missing = codes.find(code => !forecast.byItem.get(code)?.has(day));
                if (missing) throw new Error(__('Forecast coverage is missing for {0} on {1} within the protection period.', [missing, day]));
            }
        }
        return data;
    }
    let approvedInputs = null, approvedDigest = null;
    box.on('input change', 'input, select', () => { approvedInputs = null; approvedDigest = null; transfer.prop('disabled', true); });
    function esc(v) { return frappe.utils.escape_html(String(v ?? '')); }
    function show(d) {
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
