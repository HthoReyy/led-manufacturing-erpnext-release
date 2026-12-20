(() => {
    if (window.ledPlanningUI) return;

    const pages = new Set([
        "planning-dashboard", "forecast-evaluation", "generate-forecast",
        "demand-forecast-explorer", "mts-inventory-planning",
    ]);
    const fields = [
        "company", "item_code", "items", "warehouses", "purchase_warehouse", "fg_warehouse",
        "forecast_version", "date_from", "date_to", "from_date", "to_date",
        "forecast_from", "forecast_to", "planning_date", "evaluation", "method", "mode",
    ];
    // A hand-off belongs to one navigation, however long its destination takes to load.
    // It is dropped as soon as Desk moves to any other page.
    let handoff = null;
    frappe.router.on("change", () => {
        if (handoff && frappe.get_route()[0] !== handoff.destination) handoff = null;
    });

    function safeText(value) {
        return typeof value === "string" && value.length <= 140 && !/[\u0000-\u001f]/.test(value);
    }

    function go(destination, options = {}) {
        if (!pages.has(destination)) return;
        const copy = {};
        for (const key of fields) {
            const value = options[key];
            if (safeText(value)) {
                copy[key] = value;
            } else if (["items", "warehouses"].includes(key) && Array.isArray(value)) {
                copy[key] = value.filter(safeText).slice(0, 50);
            }
        }
        if (options.settings) {
            const settings = {};
            for (const key of ["delta", "review_days", "lead_days"]) {
                const value = options.settings[key];
                if ((typeof value === "number" && Number.isFinite(value)) || safeText(value))
                    settings[key] = value;
            }
            copy.settings = settings;
        }
        handoff = {destination, copy};
        return frappe.set_route(destination);
    }

    function take(destination) {
        if (handoff?.destination !== destination) return {};
        const selection = handoff.copy;
        handoff = null;
        return selection;
    }

    const selectionObservers = new WeakMap();

    function safeMultiSelect(field, onChange) {
        const existing = selectionObservers.get(field);
        if (existing) {
            existing.onChange = onChange;
            return field;
        }
        const selected = () => JSON.stringify([...(field.values || [])].sort());
        const state = {onChange, values: selected()};
        selectionObservers.set(field, state);

        // Native controls interpolate the unmatched selection and option labels as HTML.
        // The status is always plain text. Dynamic option objects must have escaped labels.
        field.set_status = function () {
            const values = this.values || [];
            const status = values.length === 1 ? values[0]
                : values.length ? __("{0} values selected", [values.length]) : this.df.placeholder || __("Select");
            this.$list_wrapper.find(".status-text").text(status);
        };
        const processOptions = field.process_options;
        field.process_options = function (options) {
            const safeOptions = options.map(option => typeof option === "string" ? {
                value: option, label: frappe.utils.escape_html(option), description: "",
            } : {
                ...option, label: option.label || frappe.utils.escape_html(option.value),
                description: option.description || "",
            });
            return processOptions.call(this, safeOptions);
        };
        const updateStatus = field.update_status;
        field.update_status = function () {
            updateStatus.call(this);
            const values = selected();
            if (values === state.values) return;
            state.values = values;
            state.onChange?.();
        };
        field.update_status();
        return field;
    }

    function control(parent, tick, fieldname, label, fieldtype, options = {}) {
        const field = frappe.ui.form.make_control({
            parent: $("<div>").appendTo(parent),
            df: {fieldname, label: __(label), fieldtype, change: fieldtype === "MultiSelectList" ? undefined : tick, ...options},
            render_input: true,
        });
        return fieldtype === "MultiSelectList" ? safeMultiSelect(field, tick) : field;
    }

    function pager(parent, page, pageSize, count, open) {
        if (!Number.isInteger(count) || count <= pageSize) return;
        const last = Math.ceil(count / pageSize);
        const pager = $("<nav class='led-toolbar led-result-pager'>")
            .attr("aria-label", __("Result pages")).appendTo(parent);
        $("<span class='text-muted'>").text(__("Page {0} of {1}", [page, last])).appendTo(pager);
        $("<button type='button' class='btn btn-default btn-sm'>").text(__("Previous"))
            .prop("disabled", page <= 1).on("click", () => open(page - 1)).appendTo(pager);
        $("<button type='button' class='btn btn-default btn-sm'>").text(__("Next"))
            .prop("disabled", page >= last).on("click", () => open(page + 1)).appendTo(pager);
    }

    function revision() {
        let stamp = 0;
        return {
            next: () => ++stamp,
            current: ticket => ticket === stamp,
        };
    }

    /** What a saved material plan may do now. Only the plan selected for operational release has a revision. */
    function release(state, run) {
        if (!run) return {note: __('Save the plan to review and release selected lines.')};
        if (!state) return {note: __('Operational release status is unavailable. This is a what-if plan.')};
        if (state.available === false) return {note: __('Operational release is unavailable on this site. No purchase request can be created.')};
        if (state.active_run !== run) return {note: __('What-if plan. A manager selects it for operational release in the MRP Run first.')};
        return {revision: state.revision, note: __('Operational release revision {0}. Approved lines create draft Purchase requests.', [state.revision])};
    }

    window.ledPlanningUI = Object.freeze({go, take, control, safeMultiSelect, pager, revision, release});
})();
