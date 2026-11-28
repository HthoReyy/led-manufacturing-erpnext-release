frappe.pages['mts-inventory-planning'].on_page_load = async function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __('MTS Inventory Planning'), single_column: true});
    page.wrapper.addClass('led-planning-desk');
    const horizon = 28;
    const root = $('<div class="led-planning-ui mts-form">').appendTo(page.main);
    $('<p class="led-intro">').text(__('Decide how much finished stock to replenish for the next cycle.')).appendTo(root);
    const filters = section(root, 'Planning Filters');
    const filterGrid = $('<div class="led-fields">').appendTo(filters);
    const policy = section(root, 'Replenishment Policy');
    const policyGrid = $('<div class="led-fields">').appendTo(policy);
    const advanced = $('<details class="led-panel">').appendTo(root);
    $('<summary>').text(__('Advanced Details')).appendTo(advanced);
    const advancedGrid = $('<div class="led-fields">').appendTo(advanced);
    const actions = $('<div class="led-toolbar">').appendTo(root);
    const preview = $('<button type="button" class="btn btn-primary btn-sm mts-preview">').text(__('Calculate MTS')).appendTo(actions);
    const transfer = $('<button type="button" class="btn btn-default btn-sm mts-transfer" disabled>').text(__('Transfer to MRP')).appendTo(actions);
    const out = $('<section class="mts-results" aria-live="polite">').appendTo(root);
    const company = field(filterGrid, 'Company', 'company', 'Link', 'Company');
    const fg = field(filterGrid, 'Finished Goods Warehouse', 'fg_warehouse', 'Link', 'Warehouse');
    const version = field(filterGrid, 'Approved Forecast Version', 'forecast_version', 'Link', 'LED Forecast Version');
    const asof = field(filterGrid, 'Planning Date', 'as_of_date', 'Date');
    const warehouses = field(filterGrid, 'Planning Warehouses', 'warehouses', 'Data');
    const items = field(filterGrid, 'Finished Goods (blank for all)', 'items', 'Data', null, null, false);
    const reuse = field(filterGrid, 'Forecast Reuse Policy', 'reuse_policy', 'Select',
        'Require matching origin\nReuse Existing Forecast / Drop Past Targets', 'Require matching origin');
    const coverage = $('<p class="text-muted led-meta">').appendTo(filters);
    const review = field(policyGrid, 'Review Period (days)', 'review_days', 'Int', null, 7);
    const lead = field(policyGrid, 'Replenishment Lead Time (days)', 'lead_days', 'Int', null, 7);
    const safetyMode = field(policyGrid, 'Safety Stock Policy', 'safety_mode', 'Select', 'Fixed\nForecast Error', 'Fixed');
    const safety = field(policyGrid, 'Fixed Safety Stock per item', 'safety_stock', 'Float', null, 0);
    const periodInfo = $('<p class="text-muted led-meta">').appendTo(policy);
    const periodWarning = $('<p class="text-warning led-meta">').appendTo(policy);
    const errors = field(advancedGrid, 'Calibration Errors (comma separated)', 'calibration_errors', 'Data', null, null, false);
    const quantile = field(advancedGrid, 'Error Quantile (0 to 1)', 'error_quantile', 'Float', null, 0.9);
    const multiple = field(advancedGrid, 'Order Multiple', 'order_multiple', 'Float', null, 1);
    $('<p class="text-muted led-meta">').text(__('Stock is current. Enter multiple warehouses or items separated by commas. Review returns and ambiguous source documents before transferring a plan.')).appendTo(advanced);
    const format = value => value == null ? '—' : Number(value).toLocaleString(undefined, {maximumFractionDigits: 6});
    const dateAfter = (day, days) => frappe.datetime.add_days(day, days).slice(0, 10);
    let forecast = null, approvedInputs = null, approvedDigest = null, busy = false;

    page.add_inner_button(__('Generate Forecast'), () => frappe.new_doc('LED Forecast Version', {company: company.get_value()}));
    page.add_inner_button(__('Demand & Material Planning'), () => frappe.set_route('demand-forecast-explorer'));
    fg.get_query = () => ({filters: {company: company.get_value(), is_group: 0, disabled: 0}});
    version.get_query = () => ({filters: {company: company.get_value(), status: 'Approved'}});

    function field(parent, label, name, type, options, value, required = true) {
        const control = frappe.ui.form.make_control({parent: $('<div>').appendTo(parent),
            df: {label: __(label), fieldname: name, fieldtype: type, options: options || '', reqd: required},
            render_input: true});
        if (value !== undefined && value !== null) control.set_value(value);
        return control;
    }
    function section(parent, title) {
        const panel = $('<section class="led-panel">').appendTo(parent);
        $('<h3>').text(__(title)).appendTo(panel);
        return panel;
    }
    function state(message, warning = false) {
        out.empty();
        $('<p>').addClass(warning ? 'led-notice led-warning' : 'led-notice text-muted').text(__(message)).appendTo(out);
    }
    function stale() {
        if (approvedInputs) state('Planning filters changed. Calculate MTS again.');
        approvedInputs = approvedDigest = null;
        transfer.prop('disabled', true);
    }
    company.df.change = async () => {
        stale();
        const selected = company.get_value();
        version.set_input('');
        warehouses.set_input('');
        fg.set_input('');
        forecast = null;
        coverage.empty();
        if (!selected) return;
        try {
            const defaults = await frappe.xcall('led_planning.adapters.forecast_generation.planning_defaults', {company: selected});
            if (selected !== company.get_value()) return;
            await warehouses.set_value(defaults.warehouses.join(', '));
            await fg.set_value(defaults.fg_warehouse || '');
        } catch { state('Could not load planning warehouses for this company.', true); }
    };
    version.df.change = async () => {
        stale();
        forecast = null;
        coverage.empty();
        const name = version.get_value();
        if (!name) return;
        try {
            const doc = await frappe.db.get_doc('LED Forecast Version', name);
            if (name !== version.get_value()) return;
            const dates = JSON.parse(doc.forecast_json).map(row => row.forecast_date).sort();
            forecast = doc;
            coverage.text(__('Forecast origin {0} · Coverage {1} to {2}', [doc.forecast_origin, dates[0], dates.at(-1)]));
        } catch { state('Could not read the selected forecast version.', true); }
    };
    function updatePeriod() {
        stale();
        const date = asof.get_value(), r = review.get_value(), l = lead.get_value();
        const total = r + l;
        const details = [__('MRP horizon {0} days.', [horizon])];
        if (date && Number.isInteger(r) && Number.isInteger(l) && r > 0 && l >= 0 && total <= 366) {
            details.push(__('Protection period {0} days. Expected receipt {1}.', [total, dateAfter(date, l)]));
        }
        periodInfo.text(details.join(' '));
        periodWarning.text(total > horizon && total <= 366 && l <= horizon
            ? __('The forecast must cover the full protection period.') : '');
    }
    [asof, review, lead].forEach(control => { control.df.change = updatePeriod; });
    [fg, warehouses, items, reuse, safetyMode, safety, errors, quantile, multiple].forEach(control => { control.df.change = stale; });
    const split = value => (value || '').split(',').map(x => x.trim()).filter(Boolean);
    function payload() {
        const safetyStock = safetyMode.get_value() === 'Forecast Error'
            ? {type: 'forecast_error', errors: split(errors.get_value()), quantile: quantile.get_value()}
            : {type: 'fixed', qty: safety.get_value()};
        const config = {fg_warehouse: fg.get_value(), forecast_version: version.get_value(),
            stale_policy: reuse.get_value().startsWith('Reuse') ? 'drop_past_targets' : null,
            default_policy: {review_days: review.get_value(), lead_days: lead.get_value(), safety_stock: safetyStock,
                order_multiple: multiple.get_value()}};
        const selected = split(items.get_value());
        if (selected.length) config.items = selected;
        const data = {company: company.get_value(), as_of_date: asof.get_value(), horizon_days: horizon,
            inputs: {warehouses: split(warehouses.get_value()), mts: config}};
        if (!data.company || !data.as_of_date || !config.fg_warehouse || !config.forecast_version || !data.inputs.warehouses.length)
            throw new Error(__('Complete company, forecast, planning date and warehouses.'));
        const {review_days, lead_days} = config.default_policy;
        if (!Number.isInteger(review_days) || review_days < 1 || !Number.isInteger(lead_days) || lead_days < 0 || lead_days > horizon)
            throw new Error(__('Enter at least one review day and 0 to {0} replenishment lead days.', [horizon]));
        if (review_days + lead_days > 366) throw new Error(__('The protection period must be 366 days or less.'));
        if (forecast?.name === config.forecast_version && forecast.forecast_origin < data.as_of_date && !config.stale_policy)
            throw new Error(__('Select Reuse Existing Forecast / Drop Past Targets or choose a forecast with today’s origin.'));
        return data;
    }
    function table(parent, labels) {
        const host = $('<div class="led-table-scroll">').appendTo(parent);
        const table = $('<table class="table table-sm led-table">').appendTo(host);
        const header = $('<tr>').appendTo($('<thead>').appendTo(table));
        labels.forEach(([label, numeric]) => $('<th scope="col">').toggleClass('led-number', !!numeric).text(__(label)).appendTo(header));
        return $('<tbody>').appendTo(table);
    }
    function tr(body, values, numeric = []) {
        const row = $('<tr>').appendTo(body);
        values.forEach((value, i) => $('<td>').toggleClass('led-number', numeric.includes(i)).text(value ?? '—').appendTo(row));
        return row;
    }
    function show(data) {
        out.empty();
        const decisions = data.mts.items || [];
        const issues = section(out, 'Planning Exceptions');
        const evidence = [...(data.exceptions || []).map(x => [x.item, x.reason]),
            ...decisions.flatMap(x => (x.warnings || []).map(w => [x.item, w]))];
        if (decisions.some(x => x.status === 'Needs Review')) issues.addClass('led-warning');
        const warnings = $('<ul class="mb-0">').appendTo(issues);
        evidence.forEach(([item, warning]) => $('<li>').text([item, warning].filter(Boolean).join(' · ')).appendTo(warnings));
        if (!evidence.length) $('<li>').text(__('No exceptions for this preview.')).appendTo(warnings);

        const inventory = section(out, 'Inventory Decisions');
        const body = table(inventory, [
            ['Finished Item'], ['Protection Forecast', true], ['Available Stock', true], ['Incoming Supply', true],
            ['Target Inventory', true], ['Existing Coverage', true], ['New Qty', true], ['Expected Receipt'], ['Status'],
        ]);
        for (const x of decisions) {
            const row = tr(body, [x.item, format(x.forecast_demand), format(x.eligible_on_hand), format(x.scheduled_receipts),
                format(x.target_stock), format(x.existing_request_coverage), format(x.new_replenishment_qty),
                x.required_receipt_date, x.status === 'Ready' ? __('Decision Ready') : x.status], [1, 2, 3, 4, 5, 6]);
            row.children().eq(6).wrapInner('<strong>');
        }
        if (!decisions.length) $('<p class="text-muted">').text(__('No replenishment decisions in this preview.')).appendTo(inventory);

        const schedule = section(out, 'Replenishment Schedule');
        $('<p class="text-muted led-meta">').text(__('The replenishment policy sets expected receipt. Item lead times set MRP release dates.')).appendTo(schedule);
        const dates = table(schedule, [['Finished Item'], ['Production Release'], ['Expected Receipt'], ['Dated Replenishment', true]]);
        decisions.forEach(x => tr(dates, [x.item, x.production_release_date, x.required_receipt_date, format(x.dated_additional_qty)], [3]));

        const materials = section(out, 'Material Readiness');
        const readiness = table(materials, [['Finished Item'], ['Material Assessment'], ['Purchase Shortages', true],
            ['Covered by Requests', true], ['Overdue Releases', true], ['Late Supply Lines', true], ['Capacity']]);
        (data.material_readiness || []).forEach(x => {
            const status = !x.evaluated ? 'No new MRP demand' :
                (x.purchase_shortages || x.overdue_releases || x.late_supplies) ? 'Review shortages and dates' : 'No purchase shortages';
            tr(readiness, [x.item, __(status), x.purchase_shortages, x.covered_by_requests, x.overdue_releases,
                x.late_supplies, __('Not assessed')], [2, 3, 4, 5]);
        });
        const details = $('<details class="led-panel">').appendTo(out);
        $('<summary>').text(__('Advanced Details')).appendTo(details);
        $('<p>').text(__('{0} MRP requirements · {1} shortages · {2} recommendations',
            [data.requirement_count, data.shortage_count, data.recommendation_count])).appendTo(details);
        decisions.forEach(x => {
            const trace = $('<details>').appendTo(details);
            $('<summary>').text(x.item).appendTo(trace);
            $('<pre>').text(JSON.stringify(x, null, 2)).appendTo(trace);
        });
    }

    preview.on('click', async () => {
        if (busy) return;
        stale();
        let data;
        try { data = payload(); }
        catch (error) { state(error.message, true); return; }
        busy = true;
        preview.prop('disabled', true);
        state('Calculating inventory decisions…');
        const key = JSON.stringify(data);
        try {
            const response = await frappe.call({method: 'led_planning.adapters.mts.preview', args: data, freeze: true});
            if (JSON.stringify(payload()) !== key) { state('Planning filters changed. Calculate MTS again.'); return; }
            show(response.message);
            approvedInputs = key;
            approvedDigest = response.message.snapshot_digest;
            const blocked = response.message.mts.items.some(x => x.status === 'Needs Review') && !response.message.recommendation_count;
            transfer.prop('disabled', blocked);
        } catch { state('MTS could not be calculated. Review the message and planning filters.', true); }
        finally { busy = false; preview.prop('disabled', false); }
    });
    transfer.on('click', async () => {
        if (busy) return;
        let data;
        try { data = payload(); }
        catch (error) { state(error.message, true); stale(); return; }
        if (JSON.stringify(data) !== approvedInputs) { stale(); return; }
        busy = true;
        transfer.prop('disabled', true);
        preview.prop('disabled', true);
        try {
            const response = await frappe.call({method: 'led_planning.adapters.mts.create_mrp',
                args: {...data, snapshot_digest: approvedDigest}, freeze: true});
            approvedInputs = approvedDigest = null;
            $('<a class="btn btn-default btn-sm">').attr('href', '/app/led-mrp-run/' + encodeURIComponent(response.message.run))
                .text(__('Open MRP Run {0}', [response.message.run])).appendTo(actions);
        } catch {
            stale();
            state('Transfer was blocked. Recalculate MTS before retrying.', true);
        } finally { busy = false; preview.prop('disabled', false); }
    });

    state('Select an approved forecast and calculate your replenishment decisions.');
    await asof.set_value(frappe.datetime.get_today());
    updatePeriod();
    const preferred = frappe.defaults.get_user_default('Company');
    const allowed = await frappe.db.get_list('Company', {fields: ['name'], limit: preferred ? 0 : 1});
    const initial = allowed.some(row => row.name === preferred) ? preferred : allowed[0]?.name;
    if (initial) await company.set_value(initial);
};
