frappe.pages['mts-inventory-planning'].on_page_load = async function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __('MTS Inventory Planning'), single_column: true});
    page.wrapper.addClass('led-planning-desk');
    const asset = frappe.require('/assets/led_planning/js/led_planning_ui.js');
    const report = 'led_planning.led_planning.page.demand_forecast_explorer.demand_forecast_explorer.report';
    const horizon = 28;
    const root = $('<div class="led-planning-ui led-experience mts-form">').appendTo(page.main);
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
    let runLink;
    const transfer = $('<button type="button" class="btn btn-default btn-sm mts-transfer" disabled>').text(__('Transfer to MRP')).appendTo(actions);
    const out = $('<section class="mts-results" aria-live="polite">').appendTo(root);
    const company = field(filterGrid, 'Company', 'company', 'Link', 'Company');
    const fg = field(filterGrid, 'Finished Goods Warehouse', 'fg_warehouse', 'Link', 'Warehouse');
    const version = field(filterGrid, 'Approved Forecast Version', 'forecast_version', 'Link', 'LED Forecast Version');
    const asof = field(filterGrid, 'Planning Date', 'as_of_date', 'Date');
    const warehouses = field(filterGrid, 'Planning Warehouses', 'warehouses', 'MultiSelectList', null, null, true, {
        get_data: async query => {
            if (!company.get_value()) return [];
            try {
                const rows = await matchingWarehouses(company.get_value(), {name: ['like', '%' + query + '%']});
                return rows.map(row => option(row.name, row.warehouse_name));
            } catch { return []; }
        }
    });
    const items = field(filterGrid, 'Finished items (blank for all)', 'items', 'MultiSelectList', null, null, false, {
        get_data: query => (forecast?.items || []).filter(row =>
            [row.item_code, row.item_name].some(value => (value || '').toLowerCase().includes(query.toLowerCase())))
            .map(row => option(row.item_code, row.item_name))
    });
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
    $('<p class="text-muted led-meta">').text(__('Review returns and ambiguous source documents before transferring a plan. Stock and incoming supply use the planning snapshot.')).appendTo(advanced);
    const format = value => value == null ? '—' : Number(value).toLocaleString(undefined, {maximumFractionDigits: 6});
    const dateAfter = (day, days) => frappe.datetime.add_days(day, days).slice(0, 10);
    let forecast = null, approvedInputs = null, approvedDigest = null, busy = false;
    let previewRevision = 0, scopeRevision = 0, contextRevision = 0;
    let linked = null;  // Scope handed over by another page, until it is applied or refused.

    if (frappe.user.has_role(['LED Demand Planner', 'Manufacturing Manager', 'System Manager'])) {
        page.add_inner_button(__('Generate Forecast'), async () => {
            await asset;
            const explicit = items.get_value();
            const covered = (forecast?.items || []).map(item => item.item_code);
            const selected = explicit.length ? explicit : covered.length <= 3 ? covered : [];
            window.ledPlanningUI.go('generate-forecast', {
                company: company.get_value(), items: selected, method: forecast?.method
            });
        });
    }
    page.add_inner_button(__('MM Planning'), async () => {
        await asset;
        window.ledPlanningUI.go('demand-forecast-explorer', {
            company: company.get_value(), forecast_version: version.get_value(),
            items: items.get_value(), warehouses: warehouses.get_value(), mode: 'material'
        });
    });
    function getList(doctype, args) {
        return frappe.xcall('frappe.client.get_list', {doctype, ...args}, 'GET');
    }
    function matchingWarehouses(companyName, filters, limit = 30) {
        return getList('Warehouse', {fields: ['name', 'warehouse_name'], limit_page_length: limit,
            filters: {...filters, company: companyName, is_group: 0, disabled: 0}});
    }
    function option(value, description) {
        return {value, label: frappe.utils.escape_html(value), description: frappe.utils.escape_html(description || '')};
    }
    fg.get_query = () => ({filters: {company: company.get_value(), is_group: 0, disabled: 0}});
    version.get_query = () => ({filters: {company: company.get_value(), status: 'Approved'}});

    function field(parent, label, name, type, options, value, required = true, extra = {}) {
        const control = frappe.ui.form.make_control({parent: $('<div>').appendTo(parent),
            df: {label: __(label), fieldname: name, fieldtype: type, options: options || '', reqd: required, ...extra},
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
        previewRevision++;
        if (approvedInputs || busy) state('Planning filters changed. Calculate MTS again.');
        approvedInputs = approvedDigest = null;
        runLink?.remove();
        runLink = null;
        transfer.prop('disabled', true);
    }
    async function loadCompany() {
        stale();
        const request = ++scopeRevision;
        const selected = company.get_value();
        version.set_input('');
        await warehouses.set_value([]);
        await items.set_value([]);
        fg.set_input('');
        forecast = null;
        coverage.empty();
        if (!selected) return;
        try {
            const defaults = await frappe.xcall('led_planning.adapters.forecast_generation.planning_defaults', {company: selected});
            if (request !== scopeRevision || selected !== company.get_value()) return;
            await warehouses.set_value(defaults.warehouses);
            await fg.set_value(defaults.fg_warehouse || '');
        } catch {
            if (request === scopeRevision) state('Could not load planning warehouses for this company.', true);
        }
    }
    async function loadVersion() {
        stale();
        const request = ++scopeRevision;
        forecast = null;
        coverage.empty();
        await items.set_value([]);
        const name = version.get_value();
        const selected = company.get_value();
        if (!name || !selected) return;
        try {
            const data = await frappe.xcall(report, {company: selected, version: name, granularity: 'Monthly'}, 'GET');
            if (request !== scopeRevision || name !== version.get_value() || selected !== company.get_value()) return;
            forecast = data;
            coverage.text(__('Forecast origin {0} · Coverage {1} to {2}', [data.origin, data.coverage_start, data.coverage_end]));
        } catch {
            if (request === scopeRevision) {
                version.set_input('');
                state('Could not read the selected approved forecast version.', true);
            }
        }
    }
    company.df.change = loadCompany;
    version.df.change = loadVersion;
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
        const selected = [...items.get_value()];
        if (selected.length) config.items = selected;
        const data = {company: company.get_value(), as_of_date: asof.get_value(), horizon_days: horizon,
            inputs: {warehouses: [...warehouses.get_value()], mts: config}};
        if (!data.company || !data.as_of_date || !config.fg_warehouse || !config.forecast_version || !data.inputs.warehouses.length)
            throw new Error(__('Complete company, forecast, planning date and warehouses.'));
        const {review_days, lead_days} = config.default_policy;
        if (!Number.isInteger(review_days) || review_days < 1 || !Number.isInteger(lead_days) || lead_days < 0 || lead_days > horizon)
            throw new Error(__('Enter at least one review day and 0 to {0} replenishment lead days.', [horizon]));
        if (review_days + lead_days > 366) throw new Error(__('The protection period must be 366 days or less.'));
        if (forecast?.version === config.forecast_version && forecast.origin < data.as_of_date && !config.stale_policy)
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
    function paged(host, labels, records, render) {
        const body = table(host, labels);
        const nav = $('<div>').appendTo(host);
        function paint(pageNumber) {
            body.empty();
            nav.empty();
            const first = (pageNumber - 1) * 25;
            records.slice(first, first + 25).forEach(entry => render(body, entry));
            window.ledPlanningUI.pager(nav, pageNumber, 25, records.length, paint);
        }
        paint(1);
    }
    function show(data) {
        out.empty();
        const decisions = data.mts.items || [];
        const unit = new Map((forecast?.items || []).map(item => [item.item_code, item.stock_uom]));
        const inventory = section(out, 'Inventory Decisions');
        $('<p class="led-meta text-muted">').text(__('As of {0} · Finished goods warehouse {1}',
            [asof.get_value(), fg.get_value()])).appendTo(inventory);
        paged(inventory, [
            ['Finished Item'], ['Stock UOM'], ['Protection Forecast', true], ['Available Stock', true], ['Incoming Supply', true],
            ['Target Inventory', true], ['Request Coverage', true], ['Proposed New Qty', true], ['Expected Receipt'], ['Status'],
        ], decisions, (body, x) => {
            const row = tr(body, [x.item, unit.get(x.item) || __('Unavailable'), format(x.forecast_demand),
                format(x.eligible_on_hand), format(x.scheduled_receipts), format(x.target_stock),
                format(x.existing_request_coverage), format(x.new_replenishment_qty),
                x.required_receipt_date, x.status === 'Ready' ? __('Decision Ready') : __(x.status)], [2, 3, 4, 5, 6, 7]);
            row.children().eq(7).wrapInner('<strong>');
            row.children().last().wrapInner('<span class="led-status">');
        });
        if (!decisions.length) $('<p class="text-muted">').text(__('No replenishment decisions in this preview.')).appendTo(inventory);

        const schedule = section(out, 'Replenishment Schedule');
        $('<p class="text-muted led-meta">').text(__('The replenishment policy sets expected receipt. Item lead times set MRP release dates.')).appendTo(schedule);
        paged(schedule, [['Finished Item'], ['Production Release'], ['Expected Receipt'], ['Dated Replenishment', true], ['Stock UOM']],
            decisions, (body, x) => tr(body, [x.item, x.production_release_date, x.required_receipt_date,
                format(x.dated_additional_qty), unit.get(x.item) || __('Unavailable')], [3]));
        if (!decisions.length) $('<p class="text-muted">').text(__('No replenishment dates for this preview.')).appendTo(schedule);

        const materials = section(out, 'Material Readiness');
        const reviewRows = data.material_readiness || [];
        paged(materials, [['Finished Item'], ['Material Assessment'], ['Purchase Shortages', true],
            ['Covered by Requests', true], ['Overdue Releases', true], ['Late Supply Lines', true], ['Capacity']], reviewRows, (body, x) => {
            const status = !x.evaluated ? 'No new MRP demand' :
                (x.purchase_shortages || x.overdue_releases || x.late_supplies) ? 'Review shortages and dates' : 'No purchase shortages';
            tr(body, [x.item, __(status), x.purchase_shortages, x.covered_by_requests, x.overdue_releases,
                x.late_supplies, __('Not assessed')], [2, 3, 4, 5]);
        });
        if (!reviewRows.length) $('<p class="text-muted">').text(__('No material readiness rows for this preview.')).appendTo(materials);
        const evidence = [...(data.exceptions || []).map(x => [x.item, x.reason]),
            ...decisions.flatMap(x => (x.warnings || []).map(w => [x.item, w]))];
        const details = $('<details class="led-panel">').prop('open', evidence.length > 0).appendTo(out);
        $('<summary>').text(__('Planning exceptions and source notes')).appendTo(details);
        $('<p>').text(__('{0} MRP requirements · {1} shortages · {2} recommendations',
            [data.requirement_count, data.shortage_count, data.recommendation_count])).appendTo(details);
        if (evidence.length) {
            const warnings = $('<ul class="mb-0">').appendTo(details);
            evidence.forEach(([item, warning]) => $('<li>').text([item, warning].filter(Boolean).join(' · ')).appendTo(warnings));
        } else $('<p class="text-muted">').text(__('No exceptions for this preview.')).appendTo(details);
    }

    preview.on('click', async () => {
        if (busy) return;
        await controlsReady;
        if (busy || frappe.get_route()[0] !== 'mts-inventory-planning') return;
        stale();
        if (linked) return state('The linked planning scope is still loading. Calculate again when it is shown.', true);
        let data;
        try { data = payload(); }
        catch (error) { state(error.message, true); return; }
        busy = true;
        preview.prop('disabled', true);
        state('Calculating inventory decisions…');
        const key = JSON.stringify(data);
        const request = previewRevision;
        try {
            const response = await frappe.call({method: 'led_planning.adapters.mts.preview', args: data, freeze: true});
            if (request !== previewRevision || JSON.stringify(payload()) !== key) return;
            show(response.message);
            approvedInputs = key;
            approvedDigest = response.message.snapshot_digest;
            const blocked = response.message.mts.items.some(x => x.status === 'Needs Review') && !response.message.recommendation_count;
            transfer.prop('disabled', blocked);
        } catch {
            if (request === previewRevision) state('MTS could not be calculated. Review the message and planning filters.', true);
        }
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
        const request = previewRevision;
        try {
            const response = await frappe.call({method: 'led_planning.adapters.mts.create_mrp',
                args: {...data, snapshot_digest: approvedDigest}, freeze: true});
            if (request !== previewRevision) return;
            approvedInputs = approvedDigest = null;
            runLink?.remove();
            runLink = $('<button class="btn btn-default btn-sm" type="button">').text(__('Open MRP Run')).appendTo(actions)
                .on('click', () => frappe.set_route('Form', 'LED MRP Run', response.message.run));
        } catch {
            if (request === previewRevision) {
                stale();
                state('Transfer was blocked. Recalculate MTS before retrying.', true);
            }
        } finally { busy = false; preview.prop('disabled', false); }
    });

    const controlsReady = asset.then(() => {
        window.ledPlanningUI.safeMultiSelect(items, stale);
        window.ledPlanningUI.safeMultiSelect(warehouses, stale);
    });

    function claimLink() {
        const scope = frappe.get_route()[0] === 'mts-inventory-planning' &&
            window.ledPlanningUI?.take('mts-inventory-planning');
        if (scope?.company || scope?.forecast_version) linked = scope;
        return linked;
    }
    async function refuseLink(scope) {
        // Never leave another Version selected in place of the linked one.
        stale();
        ++scopeRevision;
        forecast = null;
        coverage.empty();
        version.set_input('');
        await items.set_value([]);
        state(scope.forecast_version
            ? __('Forecast Version {0} could not be opened for planning. It may be unavailable to you or no longer Approved. Select an Approved Forecast Version to continue.', [scope.forecast_version])
            : 'The linked planning scope is unavailable. Select a company and an Approved Forecast Version.', true);
    }
    async function applyLinkedScope() {
        const request = ++contextRevision;
        claimLink();
        let scope = null;
        try {
            await initial;
            if (request !== contextRevision || frappe.get_route()[0] !== 'mts-inventory-planning') return;
            scope = claimLink();
            if (!scope) return;
            const companies = scope.company
                ? await getList('Company', {filters: {name: scope.company}, fields: ['name'], limit_page_length: 1}) : [];
            if (request !== contextRevision) return;
            if (!companies.length) return await refuseLink(scope);
            company.set_input(companies[0].name);
            await loadCompany();
            if (request !== contextRevision || company.get_value() !== companies[0].name) return;
            const selectedWarehouses = Array.isArray(scope.warehouses) ? scope.warehouses : [];
            const requested = [...new Set([...selectedWarehouses, scope.fg_warehouse].filter(Boolean))];
            const matching = requested.length ? await matchingWarehouses(scope.company, {name: ['in', requested]}, requested.length) : [];
            if (request !== contextRevision || company.get_value() !== companies[0].name) return;
            const readable = new Set(matching.map(row => row.name));
            if (selectedWarehouses.length) await warehouses.set_value(selectedWarehouses.filter(name => readable.has(name)));
            if (readable.has(scope.fg_warehouse)) await fg.set_value(scope.fg_warehouse);
            let itemScopeChanged = false;
            if (scope.forecast_version) {
                version.set_input(scope.forecast_version);
                await loadVersion();
                if (request !== contextRevision) return;
                // The planner selected another Version while this one was loading.
                if (version.get_value() && version.get_value() !== scope.forecast_version) return;
                if (!forecast) return await refuseLink(scope);
                const available = new Set((forecast?.items || []).map(row => row.item_code));
                if (Array.isArray(scope.items)) {
                    const retained = scope.items.filter(name => available.has(name));
                    itemScopeChanged = retained.length !== scope.items.length;
                    await items.set_value(retained);
                }
            }
            if (itemScopeChanged || matching.length !== requested.length) {
                state('Some linked items or warehouses are unavailable. Review the planning scope.', true);
            }
        } catch {
            if (request !== contextRevision) return;
            if (scope && !forecast) await refuseLink(scope);
            else state('Some linked planning filters could not be loaded. Review the planning scope.', true);
        } finally {
            // Leaving the page keeps the link, so the same Version resumes on return.
            if (request === contextRevision) linked = null;
        }
    }
    // The Page may still be initializing when Desk emits its first show event.
    const initial = (async () => {
        state('Select an approved forecast and calculate your replenishment decisions.');
        await asof.set_value(frappe.datetime.get_today());
        updatePeriod();
        try {
            await controlsReady;
            if (claimLink()) return;
            const preferred = frappe.defaults.get_user_default('Company');
            const companies = await getList('Company', {fields: ['name'], filters: preferred ? {name: preferred} : {},
                limit_page_length: 1});
            if (!company.get_value() && companies[0]) await company.set_value(companies[0].name);
        } catch {
            state('A company could not be selected. Choose a company to begin.', true);
        }
    })();
    wrapper.showMtsPlanning = applyLinkedScope;
    $(wrapper).on('hide.ledMts', () => { ++scopeRevision; ++contextRevision; stale(); });
};

frappe.pages['mts-inventory-planning'].on_page_show = function (wrapper) {
    wrapper.showMtsPlanning?.();
};
