frappe.pages['demand-forecast-explorer'].on_page_load = async function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: __('Demand Forecast Explorer'), single_column: true});
    const filters = $('<div class="row mt-3">').appendTo(page.main);
    const output = $('<section aria-live="polite">').appendTo(page.main);
    const escape = value => frappe.utils.escape_html(String(value ?? ''));
    const number = value => value == null ? '—' : Number(value).toLocaleString(undefined, {maximumFractionDigits: 6});
    const field = (label, fieldname, fieldtype, options = {}) => frappe.ui.form.make_control({
        parent: $('<div class="col-md-4 col-sm-6">').appendTo(filters),
        df: {label: __(label), fieldname, fieldtype, ...options}, render_input: true,
    });
    let choices = [], request = 0, charts = [], applied;
    const company = field('Company', 'company', 'Link', {options: 'Company', reqd: 1});
    const version = field('Forecast Version', 'version', 'Link', {options: 'LED Forecast Version', reqd: 1});
    version.get_query = () => ({filters: {company: company.get_value(), status: 'Approved'}});
    const items = field('Finished Goods Items', 'items', 'MultiSelectList', {
        placeholder: __('All forecast items'), get_data: () => choices.map(i => ({
            value: i.item_code, label: escape(i.item_code), description: escape(i.item_name),
        })),
    });
    const from = field('From Date', 'from_date', 'Date', {reqd: 1});
    const to = field('To Date', 'to_date', 'Date', {reqd: 1});
    const granularity = field('Time Granularity', 'granularity', 'Select', {options: 'Daily\nWeekly\nMonthly'});
    await granularity.set_value('Monthly');

    function filterValues() {
        return {
            company: company.get_value(), version: version.get_value(), items: items.get_value(),
            from_date: from.get_value(), to_date: to.get_value(), granularity: granularity.get_value(),
        };
    }
    function clearOutput() {
        charts.forEach(chart => chart.destroy());
        charts = [];
        output.empty();
        applied = null;
    }
    async function load(reset = false) {
        const ticket = ++request;
        clearOutput();
        const args = filterValues();
        if (reset) {
            choices = [];
            items.set_value([]);
            from.set_input('');
            to.set_input('');
            delete args.items;
            delete args.from_date;
            delete args.to_date;
        } else if (!args.version || !args.from_date || !args.to_date) {
            output.text(__('Select a forecast version and both dates.'));
            return;
        }
        if (!args.company) return;
        const response = await frappe.call({
            method: 'led_planning.led_planning.page.demand_forecast_explorer.demand_forecast_explorer.report',
            args, freeze: true,
        });
        if (ticket !== request) return;
        const data = response.message;
        if (!data.version) {
            output.text(__('This company has no approved forecast version available.'));
            return;
        }
        version.set_input(data.version);
        from.set_input(data.from_date);
        to.set_input(data.to_date);
        choices = data.items;
        applied = JSON.stringify(filterValues());
        render(data);
    }

    function table(parent, headers, records) {
        const grid = $('<table class="table table-sm table-bordered">').appendTo(
            $('<div class="table-responsive">').appendTo(parent));
        const header = $('<tr>').appendTo($('<thead>').appendTo(grid));
        headers.forEach(label => $('<th scope="col">').text(__(label)).appendTo(header));
        const body = $('<tbody>').appendTo(grid);
        records.forEach(values => {
            const row = $('<tr>').appendTo(body);
            values.forEach(value => $('<td>').text(value ?? '—').appendTo(row));
        });
        return grid;
    }
    function drawCharts(data) {
        // Frappe Charts draws missing values at zero. Only share axes for identical observed periods and UOM.
        const groups = new Map();
        const byItem = new Map(data.summaries.map(s => [s.item_code, []]));
        data.rows.forEach(row => {
            if (row.forecast_qty !== null) byItem.get(row.item_code).push(row);
        });
        for (const [code, observed] of byItem) {
            if (!observed.length) continue;
            const labels = observed.map(row => row.period);
            const unit = observed[0].stock_uom;
            const key = JSON.stringify([unit, labels]);
            if (!groups.has(key)) groups.set(key, {unit, labels, datasets: []});
            groups.get(key).datasets.push({name: escape(code), values: observed.map(row => Number(row.forecast_qty))});
        }
        for (const {unit, labels, datasets} of groups.values()) {
            $('<h5>').text(__('Forecast Quantity ({0})', [unit])).appendTo(output);
            const container = $('<div class="mb-4">').appendTo(output);
            charts.push(new frappe.Chart(container[0], {
                type: 'bar', height: 260, data: {labels, datasets}, showLegend: 1,
                axisOptions: {xIsSeries: 1}, tooltipOptions: {formatTooltipY: value => number(value) + ' ' + escape(unit)},
            }));
        }
    }
    function render(data) {
        $('<h4>').text(data.version).appendTo(output);
        const metadata = $('<dl class="row mb-3">').appendTo(output);
        for (const [label, value] of [
            ['Forecast Method', data.method], ['Forecast Origin', data.origin], ['Version Status', data.status],
            ['Coverage Start', data.coverage_start], ['Coverage End', data.coverage_end], ['Forecast Items', data.items.length],
        ]) {
            const cell = $('<div class="col-md-4 col-6 mb-2">').appendTo(metadata);
            $('<dt class="text-muted small">').text(__(label)).appendTo(cell);
            $('<dd class="mb-0">').text(value).appendTo(cell);
        }
        $('<h5>').text(__('{0} selected items · {1} forecast days', [data.summaries.length, data.forecast_days])).appendTo(output);
        table(output, ['Item Code', 'Stock UOM', 'Total Forecast Demand', 'Covered Days', 'Average per Covered Day', 'Peak Period', 'Peak Quantity'],
            data.summaries.map(s => [s.item_code, s.stock_uom, number(s.total), s.covered_days, number(s.average), s.peak_period, number(s.peak_qty)]));
        drawCharts(data);
        $('<h5>').text(__('Forecast Data')).appendTo(output);
        const tools = $('<div class="d-flex align-items-center mb-2">').appendTo(output);
        const search = $('<input class="form-control input-xs mr-2" type="search">')
            .attr({placeholder: __('Filter table'), 'aria-label': __('Filter table')}).css('max-width', '22rem').appendTo(tools);
        const csv = $('<button class="btn btn-default btn-xs">').text(__('Export CSV')).appendTo(tools);
        const holder = $('<div>').appendTo(output);
        const pager = $('<div class="d-flex align-items-center mb-4">').appendTo(output);
        const prev = $('<button class="btn btn-default btn-xs">').text(__('Previous')).appendTo(pager);
        const count = $('<span class="mx-2">').appendTo(pager);
        const next = $('<button class="btn btn-default btn-xs">').text(__('Next')).appendTo(pager);
        const columns = [
            ['item_code', 'Item Code'], ['item_name', 'Item Name'], ['period', 'Period'],
            ['period_start', 'Period Start'], ['period_end', 'Period End'], ['forecast_qty', 'Forecast Quantity'],
            ['stock_uom', 'Stock UOM'], ['covered_days', 'Covered Days'], ['coverage_status', 'Coverage Status'],
        ];
        let offset = 0, sort = 'item_code', direction = 1, visible = [];
        const size = 50;
        function update() {
            const query = search.val().trim().toLowerCase();
            visible = data.rows.filter(row => columns.some(([key]) => String(row[key] ?? '').toLowerCase().includes(query)));
            visible.sort((a, b) => {
                let left = a[sort], right = b[sort];
                if (left === null || right === null) return Number(left === null) - Number(right === null);
                if (sort === 'forecast_qty' || sort === 'covered_days') return direction * (Number(left) - Number(right));
                return direction * String(left).localeCompare(String(right));
            });
            holder.empty();
            const grid = table(holder, columns.map(c => c[1]), visible.slice(offset, offset + size)
                .map(row => columns.map(([key]) => key === 'forecast_qty' ? number(row[key]) : row[key])));
            grid.find('th').each((idx, th) => {
                const [key, label] = columns[idx];
                $(th).empty().attr('aria-sort', sort === key ? (direction === 1 ? 'ascending' : 'descending') : 'none');
                $('<button class="btn btn-link btn-xs text-nowrap p-0">').text(__(label) + (sort === key ? (direction === 1 ? ' ↑' : ' ↓') : ''))
                    .appendTo(th).on('click', () => {
                        direction = sort === key ? -direction : 1;
                        sort = key;
                        offset = 0;
                        update();
                    });
            });
            prev.prop('disabled', offset === 0);
            next.prop('disabled', offset + size >= visible.length);
            count.text(visible.length ? __('{0}–{1} of {2}', [offset + 1, Math.min(offset + size, visible.length), visible.length]) : __('No matching rows'));
        }
        prev.on('click', () => { offset -= size; update(); });
        next.on('click', () => { offset += size; update(); });
        search.on('input', () => { offset = 0; update(); });
        csv.on('click', () => {
            if (JSON.stringify(filterValues()) !== applied) return frappe.msgprint(__('Apply your changed filters before exporting.'));
            const csvValue = value => {
                const text = String(value ?? '');
                return escape(/^[\s]*[=+@-]/.test(text) ? "'" + text : text);
            };
            frappe.tools.downloadify([columns.map(c => __(c[1])), ...visible.map(row => columns.map(([key]) => csvValue(row[key])))],
                null, [data.version, data.granularity, data.from_date, data.to_date].join('_'));
        });
        update();
    }
    company.df.change = () => { version.set_input(''); return load(true); };
    version.df.change = () => load(true);
    page.set_primary_action(__('Apply Filters'), () => load());
    const preferred = frappe.defaults.get_user_default('Company');
    const permitted = await frappe.db.get_list('Company', {fields: ['name'], limit: preferred ? 0 : 1});
    const initial = permitted.some(c => c.name === preferred) ? preferred : permitted[0]?.name;
    if (initial) await company.set_value(initial);
};
