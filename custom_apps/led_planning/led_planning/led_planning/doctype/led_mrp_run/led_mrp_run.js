frappe.ui.form.on("LED MRP Run", {
    mode(frm) { setup_input_buttons(frm); },
    refresh(frm) {
        frm.$wrapper.addClass("led-experience");
        setup_input_buttons(frm);
        const invalid = mrp_evidence_invalid(frm.doc);
        // This is a stored quarantine flag, not a validation error message.
        // Showing its negative label when unchecked looked like a failed run.
        frm.set_df_property('is_invalid', 'label', __('Evidence invalidated'));
        frm.toggle_display('is_invalid', invalid);
        if (invalid) {
            let reason = '';
            try { reason = JSON.parse(frm.doc.review_json || '{}')._invalidation?.reason || ''; } catch (_) {}
            frm.set_intro(__('This run has been invalidated and cannot create documents.') +
                (reason ? ' ' + frappe.utils.escape_html(reason) : ''), 'red');
        } else {
            let result;
            try { result = JSON.parse(frm.doc.result_json || '{}'); } catch (_) {}
            const noReplenishment = frm.doc.status === 'Calculated' && result?.mts?.items?.length &&
                result.mts.items.every(item => item.status === 'Ready' && Number(item.new_replenishment_qty) === 0) &&
                Array.isArray(result.recommendations) && result.recommendations.length === 0;
            frm.set_intro(noReplenishment ? __('No replenishment required for the saved planning snapshot.') : null, 'green');
        }
        if (!frm.is_new() && frm.doc.status === "Draft" && frm.has_perm("write")) {
            frm.add_custom_button(__("Calculate"), () => {
                if (frm.is_dirty()) {
                    frappe.msgprint(__("Save your changes before calculating."));
                    return;
                }
                frm.call("execute_planning").then(() => frm.reload_doc());
            });
        }
        if (!frm.is_new() && frm.doc.status === "Calculated" && frm.has_perm("read")) {
            refresh_release_status(frm);
        }
        ["input_json", "as_of_date", "mode", "company", "horizon_days"].forEach(field => {
            frm.set_df_property(field, "read_only", frm.doc.status === "Calculated");
        });
        render_planning_results(frm);
    },
});

function mrp_evidence_invalid(doc) {
    return Boolean(Number(doc.is_invalid)) || String(doc.title || '').toUpperCase().startsWith('INVALID');
}

function mrp_workflow_permissions(frm, stale) {
    const canWork = frm.has_perm('write') && !mrp_evidence_invalid(frm.doc) && frm.doc.mode === 'ERPNext' && !stale;
    const canReview = canWork && (frappe.session.user === 'Administrator' ||
        frappe.user.has_role(['Manufacturing Manager', 'System Manager', 'LED Production Manager']));
    const canUseDraft = canWork && (canReview || frappe.user.has_role('LED Production Planner'));
    return {canReview, canUseDraft, canCreate: canUseDraft && Boolean(frm._led_release?.active_run === frm.doc.name)
        && frm._led_release?.available !== false && frappe.model.can_create('Material Request')};
}

function mrp_line_actions(permissions, review, outstanding) {
    return {
        review: permissions.canReview && !review.draft,
        draft: permissions.canUseDraft && review.status === 'Approved' &&
            Boolean(review.draft || (permissions.canCreate && Number(outstanding) > 0)),
    };
}

function setup_input_buttons(frm) {
        ["Add demand", "Add warehouse", "Set item policy", "Select forecast version", "Select production plan"].forEach(label => frm.remove_custom_button(__(label), __("Inputs")));
        if (frm.doc.status !== "Calculated" && frm.doc.mode === "ERPNext" && frm.has_perm("write")) {
            frm.add_custom_button(__("Add demand"), () => {
                frappe.prompt([
                    {fieldname: "id", fieldtype: "Data", label: __("Independent demand ID"), reqd: 1},
                    {fieldname: "item", fieldtype: "Link", options: "Item", label: __("Finished item"), reqd: 1},
                    {fieldname: "bom", fieldtype: "Link", options: "BOM", label: __("Selected BOM (optional)")},
                    {fieldname: "qty", fieldtype: "Float", label: __("Quantity"), reqd: 1},
                    {fieldname: "date", fieldtype: "Date", label: __("Required date"), reqd: 1},
                    {fieldname: "priority", fieldtype: "Int", label: __("Priority (lower first)"), default: 0},
                ], values => edit_inputs(frm, data => {
                    if (values.bom) {
                        if (data.bom_overrides[values.item] && data.bom_overrides[values.item] !== values.bom) {
                            frappe.throw(__("This run supports one selected BOM per demand item."));
                        }
                        data.bom_overrides[values.item] = values.bom;
                        delete values.bom;
                    }
                    data.demands.push(values);
                }), __("Add independent demand"));
            }, __("Inputs"));
            frm.add_custom_button(__("Add warehouse"), () => {
                frappe.prompt([{fieldname: "warehouse", fieldtype: "Link", options: "Warehouse", label: __("Warehouse"), reqd: 1}],
                    values => edit_inputs(frm, data => { if (!data.warehouses.includes(values.warehouse)) data.warehouses.push(values.warehouse); }), __("Add warehouse"));
            }, __("Inputs"));
            frm.add_custom_button(__("Set item policy"), () => {
                frappe.prompt([{fieldname: "item", fieldtype: "Link", options: "Item", label: __("Item"), reqd: 1},
                    {fieldname: "action", fieldtype: "Select", options: "Purchase\nManufacture", label: __("Policy"), reqd: 1}],
                    values => edit_inputs(frm, data => { data.policy_overrides[values.item] = values.action; }), __("Set explicit policy"));
            }, __("Inputs"));
            frm.add_custom_button(__("Select forecast version"), () => {
                frappe.prompt([{fieldname: "forecast_version", fieldtype: "Link", options: "LED Forecast Version", label: __("Approved forecast version"), reqd: 1}],
                    values => edit_inputs(frm, data => { data.forecast_version = values.forecast_version; data.demands = []; }), __("Select forecast version"));
            }, __("Inputs"));
        }
        if (frm.doc.status !== "Calculated" && frm.doc.mode === "Linked Plan" && frm.has_perm("write")) {
            frm.add_custom_button(__("Select production plan"), () => {
                frappe.prompt([{fieldname: "production_plan", fieldtype: "Link", options: "Production Plan", label: __("Production Plan"), reqd: 1}],
                    values => edit_inputs(frm, data => { data.production_plan = values.production_plan; }), __("Select production plan"));
            }, __("Inputs"));
            frm.add_custom_button(__("Add warehouse"), () => {
                frappe.prompt([{fieldname: "warehouse", fieldtype: "Link", options: "Warehouse", label: __("Warehouse"), reqd: 1}],
                    values => edit_inputs(frm, data => { if (!data.warehouses.includes(values.warehouse)) data.warehouses.push(values.warehouse); }), __("Add warehouse"));
            }, __("Inputs"));
        }
}

function edit_inputs(frm, update) {
    let data;
    try { data = frm.doc.input_json ? JSON.parse(frm.doc.input_json) : {}; }
    catch (e) { frappe.msgprint(__("Correct the input JSON before using the input buttons.")); return; }
    data.demands = data.demands || [];
    data.warehouses = data.warehouses || [];
    data.policy_overrides = data.policy_overrides || {};
    data.bom_overrides = data.bom_overrides || {};
    update(data);
    frm.set_value("input_json", JSON.stringify(data, null, 2));
}

function render_planning_results(frm) {
    const target = frm.fields_dict.results_view.$wrapper.empty();
    const runName = frm.doc.name;
    const company = frm.doc.company;
    if (!frm.doc.result_json) {
        $('<p class="text-muted">').text(__('Save a draft and select Calculate to see results.')).appendTo(target);
        return;
    }
    let result, snapshot, reviews;
    try {
        result = JSON.parse(frm.doc.result_json);
        snapshot = JSON.parse(frm.doc.snapshot_json || '{}');
        reviews = JSON.parse(frm.doc.review_json || '{}');
    } catch {
        target.text(__('Could not read the saved planning results.'));
        return;
    }
    const root = $('<div class="led-planning-ui">').appendTo(target);
    const requirements = result.requirements || [];
    const recommendations = result.recommendations || [];
    const exceptions = result.exceptions || [];
    const mm = snapshot.purpose === 'Forecast Material Planning';
    const purpose = mm ? snapshot.purpose : (result.mts ? 'MTS Replenishment Planning' :
        (frm.doc.mode === 'ERPNext' ? 'Independent Demand' : frm.doc.mode));
    const header = $('<section class="led-panel">').appendTo(root);
    $('<h3>').text(__(purpose)).appendTo(header);
    const facts = $('<dl class="row mb-0">').appendTo(header);
    for (const [label, value] of [['Company', company], ['Run status', frm.doc.status],
        ['Plan as of', frm.doc.as_of_date], ['Created at', frm.doc.creation],
        ['Planning warehouses', Array.isArray(snapshot.warehouses) ? snapshot.warehouses.join(', ') : null], ['Horizon (days)', frm.doc.horizon_days]]) {
        const cell = $('<div class="col-6 col-lg-4 mb-2">').appendTo(facts);
        $('<dt class="text-muted small">').text(__(label)).appendTo(cell);
        $('<dd class="mb-0">').text(value || __('Unavailable')).appendTo(cell);
    }
    if (snapshot.forecast_version?.name) {
        const line = $('<p class="led-meta">').text(__('Forecast Version') + ' · ').appendTo(header);
        link('led-forecast-version', snapshot.forecast_version.name).appendTo(line);
    }
    if (result.summary?.plan) {
        const line = $('<p class="led-meta">').text(__('Production Plan') + ' · ').appendTo(header);
        link('production-plan', result.summary.plan).appendTo(line);
        line.append(document.createTextNode(' · ' + __('Remaining Qty {0}', [result.summary.remaining_qty])));
    }
    if (mm && snapshot.material_planning?.purchase_warehouse) $('<p class="text-muted led-meta">')
        .text(__('Purchase warehouse · {0}. Manufacturing rows show the BOM requirements.',
            [snapshot.material_planning.purchase_warehouse])).appendTo(header);

    const counters = $('<div class="led-kpis">').appendTo(root);
    const indexed = recommendations.map((rec, index) => ({rec, index}));
    const purchase = indexed.filter(({rec}) => rec.action === 'Purchase');
    const manufacture = indexed.filter(({rec}) => rec.action === 'Manufacture');
    [[__('Requirements'), requirements.length], [__('Purchase Recommendations'), purchase.length],
        [__('Manufacture Recommendations'), manufacture.length], [__('Exceptions'), exceptions.length]]
        .forEach(([label, count]) => {
            const card = $('<div class="led-kpi">').appendTo(counters);
            $('<div class="text-muted">').text(label).appendTo(card);
            $('<strong>').text(count).appendTo(card);
        });

    const issues = section('Planning Exceptions', exceptions.length > 0);
    if (exceptions.length) issues.addClass('led-warning');
    const list = $('<ul class="mb-0">').appendTo(issues);
    exceptions.forEach(e => $('<li>').text([e.item, e.reason].filter(Boolean).join(' · ')).appendTo(list));
    if (!exceptions.length) $('<li>').text(__('No planning exceptions.')).appendTo(list);

    const stale = mm && frm.doc.as_of_date !== frappe.datetime.get_today();
    if (stale) $('<p class="led-notice led-warning">').text(
        __('This material plan uses an earlier stock snapshot. Calculate a new plan before issuing purchase requests.')
    ).appendTo(root);
    const permissions = mrp_workflow_permissions(frm, stale);
    const {canReview, canCreate} = permissions;
    // The table is drawn again when the release status arrives; rows ticked before that would be lost.
    const selectable = mm && frm._led_release !== undefined && (canReview || canCreate);
    let busy = false;

    const purchases = section('Purchase Recommendations', true);
    const selected = new Set();
    const toolbar = $('<div class="led-toolbar">').appendTo(purchases);
    const q = search(toolbar, 'Filter purchase recommendations');
    const selectBar = $('<div class="led-toolbar">').appendTo(purchases).toggle(selectable);
    const count = $('<strong>').appendTo(selectBar);
    const approve = button(selectBar, 'Approve Selected').toggle(canReview);
    const reject = button(selectBar, 'Reject Selected').toggle(canReview);
    const draft = button(selectBar, 'Create Purchase Request', 'btn-primary').toggle(canCreate);
    function syncActions() {
        count.text(__('{0} selected', [selected.size]));
        approve.add(reject).prop('disabled', busy || !selected.size || [...selected].some(i => reviews[i]?.draft));
        draft.prop('disabled', busy || !selected.size || [...selected].some(i => reviews[i]?.status !== 'Approved'));
    }
    syncActions();
    approve.on('click', () => runAction('review_material_purchases', {indexes: [...selected], decision: 'Approved'}));
    reject.on('click', () => runAction('review_material_purchases', {indexes: [...selected], decision: 'Rejected'}));
    draft.on('click', () => runAction('create_material_purchase_requests', {indexes: [...selected]}));
    const filterPurchase = () => purchase.filter(({rec}) => rec.item.toLowerCase().includes(String(q.val()).toLowerCase()));
    const updatePurchases = paged(purchases, filterPurchase, (host, rows) => renderRecommendations(host, rows, true));
    q.on('input', () => updatePurchases(true));

    if (company && frm.doc.status === 'Calculated') {
        render_run_material_requests(frm, runName, company, root, table, td);
    }

    const manufacturing = section('Manufacture Recommendations');
    if (mm) $('<p class="text-muted">').text(__('These rows support BOM pegging for the forecast.')).appendTo(manufacturing);
    manufacturing.one('toggle', () => paged(manufacturing, () => manufacture, (host, rows) => renderRecommendations(host, rows, false)));

    const traceSection = section('Requirements and Pegging');
    traceSection.one('toggle', () => {
        const toolbar = $('<div class="led-toolbar">').appendTo(traceSection);
        const query = search(toolbar, 'Filter item, demand or date');
        const onlyShort = $('<input type="checkbox">').appendTo($('<label class="led-inline">').appendTo(toolbar));
        onlyShort.parent().append(document.createTextNode(__('Shortages only')));
        const path = $('<p class="text-muted">').appendTo(traceSection);
        const byId = new Map(requirements.map(r => [String(r.id), r]));
        const roots = new Map((snapshot.demands || []).map(r => [r.id, r]));
        const refresh = paged(traceSection, () => requirements.filter(r => {
            const text = [r.item, r.date, r.demand_id, roots.get(r.demand_id)?.source].join(' ').toLowerCase();
            return text.includes(String(query.val()).toLowerCase()) && (!onlyShort.is(':checked') || Number(r.net_qty) > 0);
        }), (host, rows) => {
            const body = table(host, ['Trace', 'Demand source', 'Item', 'BOM', 'Required', 'Stock UOM', 'Gross', 'Allocated', 'Net', 'Supply', 'Release']);
            rows.forEach(r => {
                const tr = $('<tr>').appendTo(body);
                const ident = td(tr);
                button(ident, 'Trace').on('click', () => {
                    let current = r;
                    const chain = [];
                    while (current) {
                        chain.unshift(current.item);
                        current = current.parent_id ? byId.get(String(current.parent_id)) : null;
                    }
                    path.text(__('Demand path') + ' · ' + chain.join(' → '));
                });
                const source = roots.get(r.demand_id);
                td(tr, source?.source ? [source.source, source.date].filter(Boolean).join(' · ') : __('Unavailable'));
                link('item', r.item).appendTo(td(tr));
                link('bom', r.bom).appendTo(td(tr));
                td(tr, r.date);
                td(tr, stockUnit(r.item));
                td(tr, qty(r.gross_qty), true);
                td(tr, qty(r.allocated_qty ?? r.stock_allocated), true);
                td(tr, qty(r.net_qty), true);
                const supply = td(tr);
                (r.allocations || []).forEach(a => {
                    const parts = a.source.split(':');
                    const line = $('<div>').appendTo(supply);
                    link(parts[0] === 'Purchase Order' ? 'purchase-order' : parts[0] === 'Work Order' ? 'work-order' : null,
                        parts[1] || a.source).appendTo(line);
                    line.append(document.createTextNode(' · ' + qty(a.qty) + ' · ' + a.date));
                });
                const flags = [r.past_due ? __('Past due') : '', r.late_release ? __('Release overdue') : '',
                    r.late_supply?.length ? __('Later supply exists') : ''].filter(Boolean);
                td(tr, [r.release_date, ...flags].filter(Boolean).join(' · '));
            });
        });
        query.add(onlyShort).on('input change', () => refresh(true));
    });

    const assumptions = section('Assumptions and Limits');
    const limits = $('<ul class="mb-0">').appendTo(assumptions);
    (result.assumptions || []).forEach(text => $('<li>').text(__(text)).appendTo(limits));

    function renderRecommendations(parent, rows, isPurchase) {
        const showSelection = isPurchase && selectable;
        const body = table(parent, [...(showSelection ? ['Select'] : []), 'Item', 'Quantity', 'Stock UOM', 'Required', 'Release',
            'Review', 'Handoff']);
        for (const {rec, index} of rows) {
            const review = reviews[index] || {};
            const coverage = result.purchase_coverage?.[index];
            const materialLine = result.material_actions?.[index];
            const actionable = mm ? Boolean(isPurchase && materialLine) : true;
            const openAmount = materialLine?.outstanding_qty ?? coverage?.outstanding_qty ?? rec.qty;
            const actions = mrp_line_actions(permissions, review, openAmount);
            const tr = $('<tr>').appendTo(body);
            if (showSelection) {
                const cell = td(tr);
                if (actionable && !review.draft) $('<input type="checkbox">').prop('checked', selected.has(index))
                    .attr('aria-label', __('Select {0} {1} for {2}', [rec.item, qty(openAmount), rec.date])).appendTo(cell)
                    .on('change', function () {
                        if (this.checked && selected.size >= 50) {
                            this.checked = false;
                            frappe.msgprint(__('Select up to 50 recommendations at a time.'));
                        } else if (this.checked) selected.add(index);
                        else selected.delete(index);
                        syncActions();
                    });
            }
            link('item', rec.item).appendTo(td(tr));
            const quantity = td(tr, qty(rec.qty), true);
            if (Number(openAmount) !== Number(rec.qty)) $('<div class="text-muted">').text(__('Outstanding {0}', [qty(openAmount)])).appendTo(quantity);
            td(tr, stockUnit(rec.item));
            td(tr, rec.date);
            const release = td(tr, rec.release_date);
            if (rec.release_date && rec.release_date < frm.doc.as_of_date)
                $('<div class="text-muted">').text(__('Release overdue')).appendTo(release);
            const reviewCell = td(tr, review.status || (actionable ? __('Pending') : '—'));
            if (!mm && frm._led_release?.active_run === frm.doc.name && snapshot.mts?.fg_warehouse)
                $('<div class="text-muted">').text(__('Review receiving warehouse · {0}',
                    [snapshot.mts.fg_warehouse])).appendTo(reviewCell);
            if (!mm && actions.review) {
                const buttons = $('<div class="led-toolbar">').appendTo(reviewCell);
                button(buttons, 'Approve').on('click', () => runAction('review_recommendation', {recommendation_index: index, decision: 'Approved'}));
                button(buttons, 'Reject').on('click', () => runAction('review_recommendation', {recommendation_index: index, decision: 'Rejected'}));
            }
            const mtsSource = (result.mts?.items || []).find(x => x.single_bucket_delta_supported
                && x.item === rec.item && x.demand_id === rec.demand_id && rec.action === 'Manufacture');
            if (mtsSource && canReview) button(reviewCell, 'Reconcile source').on('click', () => runAction(
                'reconcile_mts_allocations', {recommendation_index: index, warehouse: mtsSource.warehouse}));
            const source = td(tr);
            if (review.draft || coverage?.requests?.length) {
                $('<span class="text-muted">').text(__('See linked requests')).appendTo(source);
            }
            if (rec.source_work_order) link('work-order', rec.source_work_order).appendTo(source);
            if (rec.source_purchase_order) link('purchase-order', rec.source_purchase_order.split(':')[1]).appendTo(source);
            if (!mm && actions.draft) {
                button($('<div>').appendTo(source), review.draft ? 'Check existing draft' : 'Create draft')
                    .on('click', () => chooseWarehouse(index));
            }
        }
    }
    function chooseWarehouse(index) {
        const bound = reviews[String(index)]?.release_revision && snapshot.mts?.fg_warehouse;
        const scope = bound ? [snapshot.mts.fg_warehouse] : (snapshot.warehouses || []);
        frappe.prompt([{fieldname: 'warehouse', fieldtype: 'Link', options: 'Warehouse', label: __('Target Warehouse'), reqd: 1,
            default: scope.length === 1 ? scope[0] : undefined,
            get_query: () => ({filters: {name: ['in', scope], company: frm.doc.company, is_group: 0, disabled: 0}})}],
        values => runAction('create_recommendation_draft', {recommendation_index: index, warehouse: values.warehouse}),
        __('Create Material Request Draft'));
    }
    async function runAction(method, args) {
        if (busy) return;
        if (frm.is_dirty()) return frappe.msgprint(__('Save changes before performing this action.'));
        busy = true;
        syncActions();
        try {
            if (frm._led_release?.active_run === frm.doc.name) {
                args.expected_release_revision = frm._led_release.revision;
            }
            const response = await frm.call(method, args);
            if (method === 'reconcile_mts_allocations') {
                const x = response.message;
                frappe.msgprint(__('Eligible {0} · Allocation before {1} · Allocation after {2}',
                    [x.eligible_qty, x.allocated_before, x.allocated_after]));
            }
            await frm.reload_doc();
        } finally { busy = false; syncActions(); }
    }
    function stockUnit(item) {
        return snapshot.policies?.[item]?.stock_uom || __('Unavailable');
    }
    function qty(value) {
        return value == null ? '—' : Number(value).toLocaleString(undefined, {maximumFractionDigits: 6});
    }
    function td(tr, text, numeric = false) {
        return $('<td>').toggleClass('led-number', numeric).text(text ?? '').appendTo(tr);
    }
    function link(type, name) {
        return type && name ? $('<a>').attr('href', '/app/' + type + '/' + encodeURIComponent(name)).text(name)
            : $('<span>').text(name || '');
    }
    function section(title, open = false) {
        const details = $('<details class="led-panel">').prop('open', open).appendTo(root);
        $('<summary>').text(__(title)).appendTo(details);
        return details;
    }
    function button(parent, label, style = 'btn-default') {
        return $('<button type="button" class="btn btn-xs">').addClass(style).text(__(label)).appendTo(parent);
    }
    function search(parent, label) {
        const field = $('<label class="mb-0">').appendTo(parent);
        $('<span class="d-block small text-muted">').text(__(label)).appendTo(field);
        return $('<input type="search" class="form-control input-sm">').appendTo(field);
    }
    function table(parent, headings) {
        const host = $('<div class="led-table-scroll">').appendTo(parent);
        const table = $('<table class="table table-sm led-table">').appendTo(host);
        const head = $('<tr>').appendTo($('<thead>').appendTo(table));
        headings.forEach(h => $('<th scope="col">').text(__(h)).appendTo(head));
        return $('<tbody>').appendTo(table);
    }
    function paged(parent, data, render) {
        const host = $('<div>').appendTo(parent);
        const navigation = $('<div class="led-toolbar">').appendTo(parent);
        const previous = button(navigation, 'Previous');
        const range = $('<span class="text-muted">').appendTo(navigation);
        const next = button(navigation, 'Next');
        let offset = 0;
        const pageSize = 40;
        function refresh(reset = false) {
            if (reset) offset = 0;
            const rows = data();
            host.empty();
            if (rows.length) render(host, rows.slice(offset, offset + pageSize));
            else $('<p class="text-muted">').text(__('No matching rows.')).appendTo(host);
            navigation.toggle(rows.length > pageSize);
            previous.prop('disabled', !offset);
            next.prop('disabled', offset + pageSize >= rows.length);
            range.text(__('{0}–{1} of {2}', [offset + 1, Math.min(offset + pageSize, rows.length), rows.length]));
        }
        previous.on('click', () => { offset -= pageSize; refresh(); });
        next.on('click', () => { offset += pageSize; refresh(); });
        refresh();
        return refresh;
    }
}

function render_run_material_requests(frm, runName, company, root, table, td) {
    const panel = $('<section class="led-panel">').appendTo(root);
    $('<h4>').text(__('Linked material requests')).appendTo(panel);
    const notice = $('<p class="small text-muted" aria-live="polite">').appendTo(panel);
    const results = $('<div>').appendTo(panel);
    const controls = $('<div class="led-toolbar">').hide().appendTo(panel);
    const previous = $('<button type="button" class="btn btn-default btn-sm">')
        .text(__('Previous')).appendTo(controls);
    const next = $('<button type="button" class="btn btn-default btn-sm">')
        .text(__('Next')).appendTo(controls);
    const pageSize = 25;

    async function load(page) {
        notice.text(__('Loading authorized native request status…'));
        controls.hide();
        results.empty();
        let data;
        try {
            const response = await frappe.call({method: 'led_planning.adapters.planning_dashboard.get_view',
                type: 'GET', silent: true,
                args: {section: 'record_links', scope: JSON.stringify({company, run_id: runName}),
                    page, page_size: pageSize}});
            data = response.message;
        } catch (_) {
            data = null;
        }
        if (frm.doc.name !== runName || !panel[0].isConnected) return;
        if (data?.state === 'empty') {
            notice.text(__('No linked material requests in this view.'));
            return;
        }
        const requests = data?.state === 'ready' && Array.isArray(data.rows)
            ? data.rows.filter(entry => entry.doctype === 'Material Request' && entry.name) : [];
        if (!requests.length) {
            notice.text(__('Native request status is unavailable.'));
            return;
        }
        notice.text(data.retrieved_at
            ? __('Current native status · checked {0}', [data.retrieved_at])
            : __('Current native status'));
        const rows = table(results, ['Material Request', 'Type', 'Required date', 'Current status']);
        for (const request of requests) {
            const row = $('<tr>').appendTo(rows);
            $('<button type="button" class="btn btn-link btn-sm">').text(request.name)
                .on('click', () => frappe.set_route('Form', request.doctype, request.name)).appendTo(td(row));
            td(row, request.request_type || __('Unavailable'));
            td(row, request.date || __('Unavailable'));
            td(row, request.status || __('Unavailable'));
        }
        previous.off('click').prop('disabled', page <= 1).on('click', () => load(page - 1));
        next.off('click').prop('disabled', page * pageSize >= Number(data.count))
            .on('click', () => load(page + 1));
        controls.toggle(page > 1 || Number(data.count) > pageSize);
    }

    load(1);
}

function refresh_release_status(frm) {
    if (typeof frappe.xcall !== 'function' || !frm.doc.company) return;
    const name = frm.doc.name;
    frm._led_release = undefined;
    frappe.xcall('led_planning.api.get_release_status', {company: frm.doc.company}, 'GET').then(state => {
        if (frm.doc.name !== name) return;
        frm._led_release = state;
        const active = state.active_run === name;
        frm.dashboard.add_comment(active ? __('Operational release revision {0}', [state.revision]) :
            __('What-if planning. Select this plan for operational release before creating new requests.'), active ? 'green' : 'blue', true);
        if (state.available === false)
            frm.dashboard.add_comment(__('Operational release is unavailable on this site. Existing requests remain available for inspection.'), 'orange', true);
        const reviewer = frappe.session.user === 'Administrator' || frappe.user.has_role(['Manufacturing Manager', 'System Manager', 'LED Production Manager']);
        if (reviewer && frm.has_perm('write') && !active && state.available !== false) {
            frm.add_custom_button(__('Use for operational release'), () => {
                if (frm.is_dirty()) return frappe.msgprint(__('Save changes first.'));
                frappe.xcall('led_planning.api.activate_operational_release', {run_name:name,
                    expected_revision:state.revision, expected_modified:frm.doc.modified}).then(() => frm.reload_doc());
            });
        }
        render_planning_results(frm);
    }).catch(() => {
        if (frm.doc.name !== name) return;
        frm._led_release = null;
        frm.dashboard.add_comment(__('Operational release status is unavailable. This is a what-if plan.'), 'orange', true);
        render_planning_results(frm);
    });
}
