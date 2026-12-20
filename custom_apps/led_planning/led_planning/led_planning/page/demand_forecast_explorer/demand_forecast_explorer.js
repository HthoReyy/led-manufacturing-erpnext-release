frappe.pages['demand-forecast-explorer'].on_page_load = async function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __('Demand & Material Planning'), single_column: true});
    page.wrapper.addClass('led-planning-desk');
    const asset = frappe.require('/assets/led_planning/js/led_planning_ui.js');
    const report = 'led_planning.led_planning.page.demand_forecast_explorer.demand_forecast_explorer.report';
    const material = 'led_planning.adapters.material_planning.';
    const canPlan = frappe.session.user === 'Administrator' ||
        frappe.user.has_role(['System Manager', 'LED Production Planner', 'LED Production Manager']);
    const root = $('<div class="led-planning-ui led-experience">').appendTo(page.main);
    $('<p class="led-intro">').text(__('Review approved demand forecasts and prepare materials for the selected period.')).appendTo(root);
    const tabs = $('<div class="led-tabs" role="tablist">').attr('aria-label', __('Planning views')).appendTo(root);
    const forecastTab = button(tabs, 'Demand Forecast').attr({role: 'tab', 'aria-controls': 'led-forecast-panel'});
    const materialTab = button(tabs, 'Material Planning').attr({role: 'tab', 'aria-controls': 'led-material-panel'});
    const filterPanel = $('<details class="led-panel" open>').appendTo(root);
    $('<summary>').text(__('Planning Filters')).appendTo(filterPanel);
    const common = $('<div class="led-fields">').appendTo(filterPanel);
    const warehouseHint = $('<p class="text-muted mb-2">').text(
        __('Stock and incoming supply use today’s snapshot. Earlier open demand is included before the From Date filter.')
    ).appendTo(filterPanel);
    const filterActions = $('<div class="led-toolbar">').appendTo(filterPanel);
    const apply = button(filterActions, 'Apply Filters');
    const forecastOut = $('<section id="led-forecast-panel" role="tabpanel" aria-live="polite">').appendTo(root);
    const materialOut = $('<section id="led-material-panel" role="tabpanel" aria-live="polite">').appendTo(root);
    const esc = value => frappe.utils.escape_html(String(value ?? ''));
    const format = value => value == null ? '—' : Number(value).toLocaleString(undefined, {maximumFractionDigits: 6});

    let options = [], eligibleWarehouses = [], active = canPlan ? 'material' : 'forecast', settingControls = false;
    let forecastTicket = 0, materialTicket = 0, contextTicket = 0, forecastApplied, materialApplied, busy = false;
    let plan = null, saved = null, access = null, releaseState = null;
    let materialSearch = '';
    let linked = null;  // Scope handed over by another page, until it is applied or refused.
    const selected = new Set();
    let forecastCharts = [], materialChart = null;
    const company = field(common, 'Company', 'company', 'Link', {options: 'Company', reqd: 1});
    const version = field(common, 'Approved Forecast Version', 'version', 'Link', {options: 'LED Forecast Version', reqd: 1});
    version.get_query = () => ({filters: {company: company.get_value() || '', status: 'Approved'}});
    const items = field(common, 'Finished Goods', 'items', 'MultiSelectList', {
        placeholder: __('All forecast items'), get_data: query => choices(options, query),
    });
    const from = field(common, 'From Date', 'from_date', 'Date', {reqd: 1});
    const to = field(common, 'To Date', 'to_date', 'Date', {reqd: 1});
    const granularity = field(common, 'Time Granularity', 'granularity', 'Select', {options: 'Daily\nWeekly\nMonthly'});
    const planningDate = field(common, 'Planning Date', 'planning_date', 'Date', {read_only: 1});
    const warehouses = field(common, 'Planning Warehouses', 'warehouses', 'MultiSelectList', {
        reqd: 1, get_data: query => choices(eligibleWarehouses, query),
    });
    const receiving = field(common, 'Purchase Warehouse', 'purchase_warehouse', 'Link', {options: 'Warehouse', reqd: 1});
    receiving.get_query = () => ({filters: {company: company.get_value() || '', name: ['in', warehouses.get_value() || []],
        disabled: 0, is_group: 0}});
    const dueSoon = field(common, 'Due Soon Within (days)', 'due_soon_days', 'Int');
    await granularity.set_value('Monthly');
    await planningDate.set_value(frappe.datetime.get_today());
    await dueSoon.set_value(7);

    function button(parent, label, classes = 'btn btn-default btn-sm') {
        return $('<button type="button">').addClass(classes).text(__(label)).appendTo(parent);
    }
    function field(parent, label, name, fieldtype, properties = {}) {
        return frappe.ui.form.make_control({
            parent: $('<div>').appendTo(parent),
            df: {label: __(label), fieldname: name, fieldtype, ...properties}, render_input: true,
        });
    }
    function choices(list, query) {
        const term = String(query || '').toLowerCase();
        return list.filter(x => [x.value, x.description].some(v => v.toLowerCase().includes(term)))
            .map(x => ({value: x.value, label: esc(x.value), description: esc(x.description)}));
    }
    function commonValues() {
        return {company: company.get_value(), version: version.get_value(), items: [...items.get_value()].sort(),
            from_date: from.get_value(), to_date: to.get_value()};
    }
    function forecastValues() {
        return {...commonValues(), granularity: granularity.get_value()};
    }
    function materialValues() {
        const shared = commonValues();
        return {company: shared.company, planning_date: planningDate.get_value(), inputs: {
            forecast_version: shared.version, warehouses: [...warehouses.get_value()].sort(),
            material_planning: {items: shared.items, from_date: shared.from_date, to_date: shared.to_date,
                purchase_warehouse: receiving.get_value(), due_soon_days: dueSoon.get_value()},
        }};
    }
    function showState(target, message, warning = false) {
        target.empty();
        $('<p>').addClass(warning ? 'led-notice led-warning' : 'led-notice text-muted').text(__(message)).appendTo(target);
    }
    function resetForecast() {
        forecastCharts.forEach(chart => chart.destroy());
        forecastCharts = [];
        forecastApplied = null;
    }
    function resetMaterials(message) {
        materialTicket++;
        if (materialChart) materialChart.destroy();
        materialChart = null;
        materialApplied = null;
        plan = saved = access = releaseState = null;
        materialSearch = '';
        selected.clear();
        showState(materialOut, message || (canPlan
            ? 'Select planning filters and calculate material requirements.'
            : 'Material Planning requires a production planning role.'));
    }
    function setTab(tab) {
        active = tab;
        const demand = tab === 'forecast';
        forecastTab.attr('aria-selected', String(demand));
        materialTab.attr('aria-selected', String(!demand));
        [granularity.$wrapper.parent(), filterActions, forecastOut].forEach(el => el.toggle(demand));
        [planningDate, warehouses, receiving, dueSoon].forEach(control => control.$wrapper.parent().toggle(!demand && canPlan));
        warehouseHint.toggle(!demand && canPlan);
        materialOut.toggle(!demand);
        page.clear_primary_action();
        if (demand) page.set_primary_action(__('Plan Materials'), () => setTab('material'));
        else if (canPlan) page.set_primary_action(__('Calculate Material Plan'), loadMaterials);
    }
    function markMaterialChanged() {
        if (!settingControls && (plan || materialApplied || busy)) resetMaterials('Filters changed. Calculate Material Plan again.');
    }
    function markSharedChanged() {
        if (settingControls) return;
        if (forecastApplied) {
            resetForecast();
            showState(forecastOut, 'Filters changed. Apply Filters to update the forecast.');
        }
        markMaterialChanged();
    }
    [from, to].forEach(control => { control.df.change = markSharedChanged; });
    [receiving, dueSoon].forEach(control => { control.df.change = markMaterialChanged; });
    const controlsReady = asset.then(() => {
        window.ledPlanningUI.safeMultiSelect(items, markSharedChanged);
        window.ledPlanningUI.safeMultiSelect(warehouses, markMaterialChanged);
    });
    granularity.df.change = () => {
        if (!settingControls) {
            resetForecast();
            showState(forecastOut, 'Select Apply Filters to update the time granularity.');
        }
    };

    async function loadForecast(reset = false, showResults = true) {
        const ticket = ++forecastTicket;
        resetForecast();
        const args = forecastValues();
        if (!args.company || (!reset && (!args.version || !args.from_date || !args.to_date))) {
            showState(forecastOut, 'Select a company, forecast version and date range.');
            return;
        }
        if (reset) {
            options = [];
            settingControls = true;
            try {
                await items.set_value([]);
                from.set_input('');
                to.set_input('');
            } finally { settingControls = false; }
            delete args.items;
            delete args.from_date;
            delete args.to_date;
        }
        showState(forecastOut, 'Loading forecast…');
        apply.prop('disabled', true);
        try {
            const response = await frappe.call({method: report, args});
            if (ticket !== forecastTicket) return;
            const current = forecastValues();
            if (current.company !== args.company || current.version !== args.version ||
                    current.granularity !== args.granularity || (!reset && JSON.stringify(current) !== JSON.stringify(args))) {
                showState(forecastOut, 'Filters changed. Apply Filters to update the forecast.');
                return;
            }
            const data = response.message;
            if (!data.version) return showState(forecastOut, 'This company has no readable approved forecast version.');
            options = data.items.map(i => ({value: i.item_code, description: i.item_name || ''}));
            version.set_input(data.version);
            from.set_input(data.from_date);
            to.set_input(data.to_date);
            if (showResults && active === 'forecast') {
                forecastApplied = JSON.stringify(forecastValues());
                renderForecast(data);
            } else showState(forecastOut, 'Apply filters to view the selected forecast.');
            return data;
        } catch {
            if (ticket === forecastTicket) showState(forecastOut, 'The forecast could not be loaded. Check the date range and access.', true);
        } finally { apply.prop('disabled', false); }
    }

    async function loadWarehouses(name) {
        if (!canPlan || !name) return;
        const rows = await frappe.xcall('frappe.client.get_list', {doctype: 'Warehouse',
            fields: ['name', 'warehouse_name'], filters: {company: name, is_group: 0, disabled: 0}, limit_page_length: 0,
        }, 'GET');
        if (name !== company.get_value()) return;
        eligibleWarehouses = rows.map(row => ({value: row.name, description: row.warehouse_name || ''}));
        const defaults = await frappe.xcall('led_planning.adapters.forecast_generation.planning_defaults', {company: name});
        if (name !== company.get_value()) return;
        await warehouses.set_value(defaults.warehouses.filter(wh => rows.some(row => row.name === wh)));
        const stores = rows.find(row => row.warehouse_name === 'Stores' && warehouses.get_value().includes(row.name));
        receiving.set_input(stores?.name || warehouses.get_value()[0] || '');
    }

    company.df.change = async () => {
        version.set_input('');
        receiving.set_input('');
        await warehouses.set_value([]);
        eligibleWarehouses = [];
        resetMaterials();
        await loadForecast(true);
        try { await loadWarehouses(company.get_value()); }
        catch { showState(materialOut, 'Planning warehouses could not be loaded. Check warehouse access.', true); }
    };
    version.df.change = () => {
        resetMaterials();
        return loadForecast(true);
    };

    function panel(parent, heading) {
        const block = $('<section class="led-panel">').appendTo(parent);
        $('<h3>').text(__(heading)).appendTo(block);
        return block;
    }
    function cards(parent, values) {
        const grid = $('<div class="led-kpis">').appendTo(parent);
        values.forEach(([label, value]) => {
            const card = $('<div class="led-kpi">').appendTo(grid);
            $('<div class="text-muted">').text(__(label)).appendTo(card);
            $('<strong>').text(value ?? '—').appendTo(card);
        });
    }
    function draw(parent, type, labels, datasets, unit, height = 240) {
        if (!labels.length) return null;
        const chart = $('<div class="led-chart">').appendTo(parent);
        return new frappe.Chart(chart[0], {type, height, data: {labels, datasets}, animate: 0, disableEntryAnimation: 1,
            colors: ['#4b7da9', '#258477', '#b07143', '#7964a3', '#447b97'],
            showLegend: 1, axisOptions: {xIsSeries: 1},
            tooltipOptions: {formatTooltipY: value => format(value) + ' ' + esc(unit)}});
    }
    function table(parent, headers) {
        const scroll = $('<div class="led-table-scroll">').appendTo(parent);
        const grid = $('<table class="table table-sm led-table">').appendTo(scroll);
        const headings = $('<tr>').appendTo($('<thead>').appendTo(grid));
        headers.forEach(([label, numeric]) => $('<th scope="col">').toggleClass('led-number', !!numeric).text(__(label)).appendTo(headings));
        return $('<tbody>').appendTo(grid);
    }
    function cells(row, values, numeric = []) {
        values.forEach((value, i) => $('<td>').toggleClass('led-number', numeric.includes(i)).text(value ?? '—').appendTo(row));
    }
    function exportCsv(header, rows, name) {
        const safe = value => {
            const text = String(value ?? '');
            return /^\s*[=+@-]/.test(text) ? "'" + text : text;
        };
        frappe.tools.downloadify([header, ...rows.map(row => row.map(safe))], null, name);
    }
    function paged(parent, label, rowsForDisplay, render) {
        let offset = 0;
        const results = $('<div>').appendTo(parent);
        const bar = $('<div class="led-toolbar">').appendTo(parent);
        const previous = button(bar, 'Previous');
        const count = $('<span class="text-muted">').appendTo(bar);
        const next = button(bar, 'Next');
        const size = 40;
        function refresh(reset = false) {
            if (reset) offset = 0;
            const all = rowsForDisplay();
            results.empty();
            if (all.length) render(results, all.slice(offset, offset + size));
            else $('<p class="text-muted">').text(__(label)).appendTo(results);
            previous.prop('disabled', offset === 0);
            next.prop('disabled', offset + size >= all.length);
            count.text(all.length ? __('{0}–{1} of {2}', [offset + 1, Math.min(offset + size, all.length), all.length]) : __('0 rows'));
        }
        previous.on('click', () => { offset -= size; refresh(); });
        next.on('click', () => { offset += size; refresh(); });
        refresh();
        return refresh;
    }
    function renderForecast(data) {
        forecastOut.empty();
        const overview = panel(forecastOut, 'Forecast Overview');
        $('<p class="text-muted led-meta">').text(__('{0} · {1} · {2} · Origin {3} · Coverage {4} to {5}',
            [data.version, data.status, data.method, data.origin, data.coverage_start, data.coverage_end])).appendTo(overview);
        for (const s of data.summaries) {
            if (data.summaries.length > 1) $('<h4>').text(s.item_code).appendTo(overview);
            cards(overview, [
                ['Total Forecast Demand', format(s.total) + ' ' + s.stock_uom],
                ['Average Daily Demand', format(s.average) + ' ' + s.stock_uom],
                ['Peak Period', s.peak_period], ['Peak Quantity', format(s.peak_qty) + ' ' + s.stock_uom],
            ]);
        }
        const forecastChart = panel(forecastOut, 'Demand Forecast');
        const series = new Map(data.summaries.map(s => [s.item_code, []]));
        data.rows.filter(r => r.forecast_qty !== null).forEach(r => series.get(r.item_code).push(r));
        const groups = new Map();
        for (const [item, records] of series) {
            if (!records.length) continue;
            const labels = records.map(r => r.period);
            const unit = records[0].stock_uom;
            const key = JSON.stringify([labels, unit]);
            if (!groups.has(key)) groups.set(key, {labels, unit, datasets: []});
            groups.get(key).datasets.push({name: esc(item), values: records.map(r => Number(r.forecast_qty))});
        }
        if (!groups.size) $('<p class="text-muted">').text(__('No forecast targets in this range.')).appendTo(forecastChart);
        for (const {labels, unit, datasets} of groups.values()) forecastCharts.push(draw(forecastChart, 'bar', labels, datasets, unit));

        const details = $('<details class="led-panel" open>').appendTo(forecastOut);
        $('<summary>').text(__('Forecast Details')).appendTo(details);
        const toolbar = $('<div class="led-toolbar">').appendTo(details);
        const search = $('<input type="search" class="form-control input-sm">')
            .attr({placeholder: __('Filter forecast rows'), 'aria-label': __('Filter forecast rows')}).appendTo(toolbar);
        const columns = [
            ['item_code', 'Item'], ['period', 'Period'], ['period_start', 'Period Start'], ['period_end', 'Period End'],
            ['forecast_qty', 'Forecast Quantity'], ['stock_uom', 'UOM'], ['covered_days', 'Covered Days'], ['coverage_status', 'Coverage'],
        ];
        let sortIndex = 0, ascending = true;
        const filtered = () => data.rows.filter(row => columns.some(([key]) =>
            String(row[key] ?? '').toLowerCase().includes(String(search.val()).toLowerCase())))
            .sort((a, b) => {
                const key = columns[sortIndex][0];
                const delta = ['forecast_qty', 'covered_days'].includes(key)
                    ? Number(a[key]) - Number(b[key]) : String(a[key] ?? '').localeCompare(String(b[key] ?? ''));
                return ascending ? delta : -delta;
            });
        button(toolbar, 'Export CSV').on('click', () => {
            if (forecastApplied !== JSON.stringify(forecastValues())) return frappe.msgprint(__('Apply the changed filters before exporting.'));
            exportCsv(columns.map(c => __(c[1])), filtered().map(row => columns.map(([key]) => row[key])),
                [data.version, data.granularity, data.from_date, data.to_date].join('_'));
        });
        const refresh = paged(details, 'No matching forecast rows.', filtered, (host, rows) => {
            const body = table(host, columns.map(([key, label]) => [label, ['forecast_qty', 'covered_days'].includes(key)]));
            body.prev().find('th').each((i, th) => {
                $(th).empty().attr('aria-sort', sortIndex === i ? (ascending ? 'ascending' : 'descending') : 'none');
                button($(th), columns[i][1], 'btn btn-link btn-xs p-0').on('click', () => {
                    ascending = sortIndex === i ? !ascending : true;
                    sortIndex = i;
                    refresh(true);
                });
            });
            rows.forEach(row => cells($('<tr>').appendTo(body), columns.map(([key]) =>
                key === 'forecast_qty' ? format(row[key]) : row[key]), [4, 6]));
        });
        search.on('input', () => refresh(true));
    }

    async function loadMaterials() {
        if (busy || !canPlan) return;
        if (linked) return showState(materialOut, 'The linked planning scope is still loading. Calculate again when it is shown.', true);
        const args = materialValues();
        const config = args.inputs.material_planning;
        resetMaterials('Calculating material requirements…');
        if (!args.company || !args.inputs.forecast_version || !config.from_date || !config.to_date
                || !config.purchase_warehouse || !args.inputs.warehouses.length) {
            showState(materialOut, 'Select an approved forecast, dates, planning warehouses and a purchase warehouse.', true);
            return;
        }
        busy = true;
        page.btn_primary.prop('disabled', true);
        const key = JSON.stringify(args);
        const request = materialTicket;
        try {
            const data = await frappe.xcall(material + 'preview', args);
            if (request !== materialTicket) return;
            if (key !== JSON.stringify(materialValues())) {
                resetMaterials('Filters changed during calculation. Calculate Material Plan again.');
                return;
            }
            materialApplied = key;
            plan = data;
            renderMaterials();
        } catch {
            if (request === materialTicket) showState(materialOut, 'The material plan could not be calculated. Review the message and planning filters.', true);
        } finally {
            busy = false;
            page.btn_primary.prop('disabled', false);
        }
    }

    function renderMaterials() {
        if (materialChart) materialChart.destroy();
        materialOut.empty();
        const eligible = new Set(plan.rows.filter(row => row.actionable && !row.draft).map(row => row.index));
        for (const index of selected) {
            if (!eligible.has(index)) selected.delete(index);
        }
        const summary = plan.summary;
        const runScope = materialValues();
        $('<p class="led-meta">').text(__('{0} · Snapshot as of {1} · {2}',
            [saved ? __('Saved material plan') : __('Material plan preview'), runScope.planning_date,
                runScope.inputs.warehouses.join(', ')])).appendTo(materialOut);
        cards(materialOut, [
            ['Materials Required', summary.materials_required],
            ['Materials Requiring Purchase', summary.materials_requiring_purchase],
            ['Overdue Releases', summary.overdue_releases],
            [__('Due Within {0} Days', [plan.filters.due_soon_days]), summary.due_within],
            ['Planning Exceptions', summary.exception_count],
        ]);
        if (summary.overdue_releases) $('<p class="led-notice led-warning">').text(
            __('{0} outstanding purchase releases are overdue. Review their required dates before creating a request.', [summary.overdue_releases])
        ).appendTo(materialOut);
        if (plan.exceptions.length) {
            const issues = $('<details class="led-panel led-warning" open>').appendTo(materialOut);
            $('<summary>').text(__('Planning Exceptions ({0})', [plan.exceptions.length])).appendTo(issues);
            const list = $('<ul>').appendTo(issues);
            plan.exceptions.forEach(row => $('<li>').text([row.item, row.reason].filter(Boolean).join(' · ')).appendTo(list));
        }
        const schedule = $('<details class="led-panel">').appendTo(materialOut);
        $('<summary>').text(__('Purchase release chart')).appendTo(schedule);
        const scheduleTools = $('<div class="led-toolbar">').appendTo(schedule);
        $('<span class="text-muted">').text(__('Outstanding recommendation lines')).appendTo(scheduleTools);
        const grain = select(scheduleTools, 'Release schedule interval', ['Weekly', 'Daily']);
        const chartHost = $('<div>').appendTo(schedule);
        const tablePanel = panel(materialOut, 'Purchase Recommendations');
        const toolbar = $('<div class="led-toolbar">').appendTo(tablePanel);
        const filterLabel = $('<label>').text(__('Filter material item')).appendTo(toolbar);
        const query = $('<input type="search" class="form-control input-sm">').val(materialSearch).appendTo(filterLabel);
        const states = select(toolbar, 'Status', ['', 'Overdue', 'Due Today', 'Due Soon', 'Future', 'Supply covered', 'Request covered', 'Needs Review']);
        const required = dateFilter(toolbar, 'Required Date');
        const release = dateFilter(toolbar, 'Release Date');
        const period = select(toolbar, 'Release period', ['']);
        const outstanding = $('<input type="checkbox">').appendTo($('<label class="led-inline">').appendTo(toolbar));
        outstanding.parent().append(document.createTextNode(__('Outstanding Purchase Only')));
        const filtered = () => plan.rows.filter(row =>
            row.item.toLowerCase().includes(String(query.val()).trim().toLowerCase()) &&
            (!states.val() || row.status === states.val()) && (!required.val() || row.required_date === required.val()) &&
            (!release.val() || row.release_date === release.val()) && (!outstanding.is(':checked') || Number(row.outstanding_qty) > 0) &&
            (!period.val() || period.val() === (grain.val() === 'Weekly' ? row.release_week : row.release_date)));
        const columns = [['Item'], ['Gross Requirement', true], ['Eligible Supply', true], ['Request Coverage', true],
            ['Outstanding Purchase', true], ['UOM'], ['Required Date'], ['Release Date'], ['Status'], ['Action']];
        button(toolbar, 'Export CSV').on('click', () => {
            if (!isCurrent()) return;
            exportCsv([...columns.slice(0, -1).map(c => __(c[0])), __('Net Requirement'), __('Finished Item')],
                filtered().map(row => [row.item, row.gross_qty, row.allocated_qty, requestCoverage(row), row.outstanding_qty,
                    row.uom, row.required_date, row.release_date, row.status, row.net_qty, row.finished_item]),
                version.get_value() + '_material_plan');
        });
        const refresh = paged(tablePanel, 'No purchase requirements match these filters.', filtered, (host, rows) => {
            const body = table(host, [['Select'], ...columns]);
            body.parent().addClass('led-purchase-table');
            rows.forEach(row => {
                const tr = $('<tr>').appendTo(body);
                const cell = $('<td>').appendTo(tr);
                if (row.actionable && !row.draft) $('<input type="checkbox">').attr('aria-label',
                    __('Select {0} {1} for {2}', [row.item, format(row.outstanding_qty), row.required_date])).prop('checked', selected.has(row.index)).appendTo(cell)
                    .on('change', function () {
                        if (this.checked && selected.size >= 50) {
                            this.checked = false;
                            frappe.msgprint(__('Select up to 50 recommendations at a time.'));
                        } else if (this.checked) selected.add(row.index);
                        else selected.delete(row.index);
                        updateActions();
                    });
                cells(tr, [row.item, format(row.gross_qty), format(row.allocated_qty), format(requestCoverage(row)),
                    format(row.outstanding_qty), row.uom, row.required_date, row.release_date], [1, 2, 3, 4]);
                const label = row.draft ? __('Request linked') : row.status;
                $('<span class="led-status">').toggleClass('led-warning', ['Overdue', 'Needs Review'].includes(row.status))
                    .text(label + (row.review && row.review !== 'Pending' ? ' · ' + row.review : '')).appendTo($('<td>').appendTo(tr));
                const detailRow = $('<tr hidden>').appendTo(body);
                const detailHost = $('<td>').attr('colspan', columns.length + 1).appendTo(detailRow);
                const toggle = button($('<td>').appendTo(tr), 'Details').attr('aria-expanded', 'false');
                toggle.on('click', () => {
                    const opening = detailRow.prop('hidden');
                    detailRow.prop('hidden', !opening);
                    toggle.attr('aria-expanded', String(opening));
                    if (opening && !detailHost.children().length) detail(row, detailHost);
                });
            });
        });
        query.on('input', () => { materialSearch = String(query.val()); refresh(true); });
        [states, required, release, period, outstanding].forEach(el => el.on('input change', () => refresh(true)));
        function scheduleChart() {
            if (materialChart) materialChart.destroy();
            chartHost.empty();
            if (summary !== plan?.summary) return;
            const rows = summary.schedule[grain.val()] || [];
            period.empty();
            option(period, '', 'All release periods');
            rows.forEach(r => option(period, r.period, r.period));
            materialChart = schedule.prop('open') ? draw(chartHost, 'bar', rows.map(r => r.period),
                [{name: __('Purchase recommendations'), values: rows.map(r => r.recommendations)}], __('lines'), 190) : null;
            if (schedule.prop('open') && !materialChart) $('<p class="text-muted">').text(__('No outstanding purchase releases.')).appendTo(chartHost);
            refresh(true);
        }
        grain.on('change', scheduleChart);
        schedule.on('toggle', scheduleChart);
        scheduleChart();

        const actions = $('<div class="led-toolbar led-selected">').appendTo(tablePanel);
        const count = $('<strong>').appendTo(actions);
        const save = button(actions, saved ? 'View MRP Run' : 'Save Material Plan').toggle(Boolean(saved || plan.can_save));
        const review = button(actions, 'Review Purchase Recommendations').toggle(Boolean(saved));
        const create = button(actions, 'Create Purchase Request', 'btn btn-primary btn-sm').toggle(Boolean(access?.can_create));
        button(actions, 'Plan Suppliers & Payments').toggle(Boolean(saved))
            .on('click', () => frappe.set_route('procurement-payment-planning', saved));
        const note = $('<span class="text-muted">').appendTo(actions);
        function updateActions() {
            count.text(__('{0} selected', [selected.size]));
            const rows = plan.rows.filter(row => selected.has(row.index));
            review.prop('disabled', busy || (access?.can_review && !selected.size));
            const allowed = window.ledPlanningUI.release(releaseState, saved);
            create.prop('disabled', busy || !selected.size || allowed.revision == null || rows.some(row => row.review !== 'Approved'));
            note.text(allowed.note);
        }
        updateActions();
        save.on('click', () => {
            if (saved) return frappe.set_route('Form', 'LED MRP Run', saved);
            withPlanAction(save, async () => {
                const response = await frappe.call({method: material + 'save',
                    args: {...materialValues(), snapshot_digest: plan.snapshot_digest}, freeze: true});
                if (!isCurrent()) return;
                saved = response.message.run;
                await updateSaved();
                frappe.show_alert({message: __('Material plan saved'), indicator: 'green'});
            });
        });
        review.on('click', () => {
            if (!access?.can_review) return frappe.set_route('Form', 'LED MRP Run', saved);
            const indexes = [...selected];
            frappe.prompt([{fieldname: 'decision', fieldtype: 'Select', label: __('Decision'),
                options: 'Approved\nRejected\nPending', default: 'Approved', reqd: 1}], values => {
                withPlanAction(review, async () => {
                    await documentAction('review_material_purchases', {indexes, decision: values.decision});
                    await updateSaved();
                });
            }, __('Review Purchase Recommendations'), __('Save Decision'));
        });
        create.on('click', () => withPlanAction(create, async () => {
            const request = materialTicket;
            const drafts = await documentAction('create_material_purchase_requests', {indexes: [...selected]});
            if (request !== materialTicket) return;
            await updateSaved();
            if (request !== materialTicket) return;
            if (drafts.length === 1) frappe.set_route('Form', 'Material Request', drafts[0].name);
            else frappe.show_alert({message: __('{0} purchase drafts available in the MRP Run.', [drafts.length]), indicator: 'green'});
        }));
        const assumptions = $('<details class="led-panel">').appendTo(materialOut);
        $('<summary>').text(__('Assumptions and Limits')).appendTo(assumptions);
        const list = $('<ul>').appendTo(assumptions);
        plan.assumptions.forEach(text => $('<li>').text(__(text)).appendTo(list));
    }
    function select(parent, label, options) {
        const wrap = $('<label>').text(__(label)).appendTo(parent);
        const el = $('<select class="form-control input-sm">').appendTo(wrap);
        options.forEach(value => option(el, value, value || 'All statuses'));
        return el;
    }
    function option(select, value, label) {
        $('<option>').val(value).text(__(label)).appendTo(select);
    }
    function dateFilter(parent, label) {
        const wrap = $('<label class="led-inline">').text(__(label)).appendTo(parent);
        return $('<input type="date" class="form-control input-sm">').attr('aria-label', __(label)).appendTo(wrap);
    }
    function requestCoverage(row) {
        return row.requests.reduce((sum, request) => sum + Number(request.qty), 0);
    }
    function detail(row, parent) {
        const body = $('<div>').appendTo(parent);
        $('<h3>').text(__('Purchase recommendation · {0}', [row.item])).appendTo(body);
        const facts = [
            ['Purchase Lead Time', __('{0} days', [row.lead_days])], ['On-hand Allocation', format(row.on_hand) + ' ' + row.uom],
            ['Incoming Supply Allocation', format(row.incoming_qty) + ' ' + row.uom],
            ['Outstanding Purchase', format(row.outstanding_qty) + ' ' + row.uom],
            ['Finished Item', row.finished_item + ' · ' + row.demand_date], ['Demand Source', row.demand_source],
        ];
        facts.forEach(([label, value]) => $('<p>').text(__(label) + ' · ' + value).appendTo(body));
        if (row.draft) $('<a>').attr('href', '/app/material-request/' + encodeURIComponent(row.draft)).text(row.draft).appendTo(body);
        const sources = panel(body, 'Source Documents and Request Coverage');
        const list = $('<ul>').appendTo(sources);
        const allocations = row.incoming.concat(row.requirements.flatMap(r => r.late_supply || []));
        allocations.forEach(a => {
            const [type, name] = a.source.split(':');
            const route = {'Purchase Order': 'purchase-order', 'Work Order': 'work-order'}[type];
            sourceLine(list, name || a.source, route, [a.qty + ' ' + row.uom, a.date]);
        });
        row.requests.concat(row.later_requests).forEach(a =>
            sourceLine(list, a.name, 'material-request', [a.status, a.qty + ' ' + row.uom, a.warehouse, a.date]));
        if (!list.children().length) $('<li>').text(__('No related supply or request documents.')).appendTo(list);
        row.warnings.forEach(warning => $('<p class="led-notice led-warning">').text(__(warning)).appendTo(body));
        const reqs = panel(body, 'Requirement Rows and Pegging');
        const detailTable = table(reqs, [['BOM'], ['Required'], ['Gross', true], ['Allocated', true], ['Net', true]]);
        row.requirements.forEach(r => cells($('<tr>').appendTo(detailTable),
            [r.bom, r.date, format(r.gross_qty), format(r.allocated_qty), format(r.net_qty)], [2, 3, 4]));
    }
    function sourceLine(list, name, route, parts) {
        const li = $('<li>').appendTo(list);
        if (route) $('<a>').attr('href', '/app/' + route + '/' + encodeURIComponent(name)).text(name).appendTo(li);
        else li.text(name);
        li.append(document.createTextNode(' · ' + parts.join(' · ')));
    }
    function isCurrent() {
        if (materialApplied === JSON.stringify(materialValues()) && plan) return true;
        resetMaterials('Filters changed. Calculate Material Plan again.');
        return false;
    }
    async function withPlanAction(button, action) {
        if (busy || !isCurrent()) return;
        busy = true;
        button.prop('disabled', true);
        const request = materialTicket;
        try { await action(); }
        catch {
            if (request === materialTicket) resetMaterials('The action was blocked. Review the server message and calculate the material plan again.');
        } finally {
            busy = false;
            button.prop('disabled', false);
            if (request === materialTicket && plan && saved) renderMaterials();
        }
    }
    async function updateSaved() {
        const [response, state] = await Promise.all([
            frappe.call({method: material + 'saved_rows', type: 'GET', args: {name: saved}}),
            frappe.xcall('led_planning.api.get_release_status', {company: materialValues().company}, 'GET').catch(() => null),
        ]);
        if (!isCurrent()) return;
        access = response.message;
        releaseState = state;
        plan.rows = access.rows;
    }
    async function documentAction(method, args) {
        // A review or request of the plan in operational release belongs to its revision.
        const {revision} = window.ledPlanningUI.release(releaseState, saved);
        if (revision != null) args.expected_release_revision = revision;
        const response = await frappe.call({method: 'run_doc_method', freeze: true,
            args: {dt: 'LED MRP Run', dn: saved, method, args: JSON.stringify(args)}});
        return response.message;
    }

    forecastTab.on('click', () => setTab('forecast'));
    materialTab.on('click', () => setTab('material'));
    apply.on('click', () => loadForecast());
    resetMaterials();
    setTab(active);
    const initialLoad = (async () => {
        try {
            await controlsReady;
            if (claimLink()) return;
            const preferred = frappe.defaults.get_user_default('Company');
            const companies = await frappe.xcall('frappe.client.get_list', {doctype: 'Company',
                fields: ['name'], filters: preferred ? {name: preferred} : {}, limit_page_length: 1}, 'GET');
            if (companies[0] && !company.get_value()) await company.set_value(companies[0].name);
            else if (!companies.length) showState(forecastOut, 'Select an available company to begin.');
        } catch { showState(forecastOut, 'No company is available for your account.', true); }
    })();

    function claimLink() {
        const context = frappe.get_route()[0] === 'demand-forecast-explorer' &&
            window.ledPlanningUI?.take('demand-forecast-explorer');
        if (context?.company || context?.forecast_version) linked = context;
        return linked;
    }
    async function refuseLink(target, message) {
        // Never leave another Version selected in place of the linked one.
        options = [];
        settingControls = true;
        try {
            version.set_input('');
            from.set_input('');
            to.set_input('');
            await items.set_value([]);
        } finally { settingControls = false; }
        resetForecast();
        resetMaterials();
        showState(target, message, true);
    }

    async function applyLinkedScope() {
        const request = ++contextTicket;
        claimLink();
        await initialLoad;
        if (request !== contextTicket || frappe.get_route()[0] !== 'demand-forecast-explorer') return;
        const context = claimLink();
        const wantMaterials = canPlan && context?.mode !== 'forecast';
        if (canPlan) setTab(wantMaterials ? 'material' : 'forecast');
        if (!context) return;
        const target = wantMaterials ? materialOut : forecastOut;
        const unavailable = context.forecast_version
            ? __('Forecast Version {0} could not be opened for planning. It may be unavailable to you or no longer Approved. Select an Approved Forecast Version to continue.', [context.forecast_version])
            : 'The linked planning scope is unavailable. Select a company and an Approved Forecast Version.';
        let evidence = null;
        resetMaterials('Loading linked planning scope…');
        try {
            const companies = context.company ? await frappe.xcall('frappe.client.get_list', {doctype: 'Company',
                fields: ['name'], filters: {name: context.company}, limit_page_length: 1}, 'GET') : [];
            if (request !== contextTicket) return;
            if (!companies.length) return await refuseLink(target, unavailable);
            company.set_input(companies[0].name);
            version.set_input(context.forecast_version || '');
            evidence = await loadForecast(true, false);
            if (request !== contextTicket || company.get_value() !== context.company) return;
            // The planner selected another Version while this one was loading.
            if (context.forecast_version && version.get_value() !== context.forecast_version) return;
            if (!evidence) {
                await refuseLink(target, unavailable);
                // Keep the page usable for the planner's own selection.
                if (canPlan) await loadWarehouses(context.company).catch(() => {});
                return;
            }
            if (canPlan) await loadWarehouses(context.company);
            if (request !== contextTicket || company.get_value() !== context.company || version.get_value() !== evidence.version) return;
            let scopeChanged = false;
            settingControls = true;
            try {
                const available = new Set(options.map(item => item.value));
                if (Array.isArray(context.items)) {
                    const retained = context.items.filter(name => available.has(name));
                    scopeChanged = retained.length !== context.items.length;
                    await items.set_value(retained);
                }
                const fromDate = context.from_date || context.date_from;
                const toDate = context.to_date || context.date_to;
                const isDate = value => typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value);
                if (isDate(fromDate) && isDate(toDate) && fromDate <= toDate && fromDate >= evidence.coverage_start && toDate <= evidence.coverage_end) {
                    from.set_input(fromDate);
                    to.set_input(toDate);
                } else if (fromDate || toDate) scopeChanged = true;
                if (canPlan && Array.isArray(context.warehouses) && context.warehouses.length) {
                    const accessible = new Set(eligibleWarehouses.map(row => row.value));
                    const retained = context.warehouses.filter(name => accessible.has(name));
                    scopeChanged ||= retained.length !== context.warehouses.length;
                    await warehouses.set_value(retained);
                    if (!warehouses.get_value().includes(receiving.get_value())) {
                        receiving.set_input(warehouses.get_value()[0] || '');
                    }
                }
                if (canPlan && context.purchase_warehouse) {
                    if (warehouses.get_value().includes(context.purchase_warehouse)) receiving.set_input(context.purchase_warehouse);
                    else scopeChanged = true;
                }
            } finally { settingControls = false; }
            const warning = 'Some linked items, dates or warehouses are unavailable. Review the scope before proceeding.';
            if (wantMaterials) resetMaterials(scopeChanged ? warning : 'Review the available planning scope and calculate Material Plan.');
            else {
                resetForecast();
                showState(forecastOut, scopeChanged ? warning : 'Review the forecast scope and apply filters.', scopeChanged);
            }
        } catch {
            if (request !== contextTicket) return;
            if (!evidence) await refuseLink(target, unavailable);
            else showState(target, 'Some linked planning filters could not be loaded. Review the scope before proceeding.', true);
        } finally {
            // Leaving the page keeps the link, so the same Version resumes on return.
            if (request === contextTicket) linked = null;
        }
    }
    wrapper.showMaterials = applyLinkedScope;
    applyLinkedScope();
    $(wrapper).on('hide.ledMaterials', () => {
        contextTicket++;
        forecastTicket++;
        resetForecast();
        resetMaterials();
        showState(forecastOut, 'Apply filters to view the selected forecast.');
    });
};

frappe.pages['demand-forecast-explorer'].on_page_show = function (wrapper) {
    wrapper.showMaterials?.();
};
