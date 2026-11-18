frappe.ui.form.on("LED MRP Run", {
    mode(frm) { setup_input_buttons(frm); },
    refresh(frm) {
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
            frm.add_custom_button(__("Create non-posting scenario"), () => {
                frappe.new_doc("LED Production Scenario", {company: frm.doc.company, baseline_mrp_run: frm.doc.name, title: `${frm.doc.name} scenario`, input_json: JSON.stringify({demand_factor: 1, supplier_delay_days: 0, emergency_supply: {}, component_shortage: {}, capacity_factor: 1}, null, 2)});
            });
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
    const target = frm.fields_dict.results_view.$wrapper;
    if (!frm.doc.result_json) {
        target.html('<p class="text-muted">' + __("Save a draft and select Calculate to see results.") + '</p>');
        return;
    }
    let result;
    try { result = JSON.parse(frm.doc.result_json); }
    catch (e) { target.text(__("Could not read calculation results.")); return; }
    const esc = value => frappe.utils.escape_html(String(value ?? ""));
    const link = (type, name) => name ? `<a href="/app/${type}/${encodeURIComponent(name)}">${esc(name)}</a>` : "";
    const table = (heads, body, extra_class = "") => `<div class="table-responsive"><table class="table table-bordered table-sm ${extra_class}"><thead><tr>${heads.map(h => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${body || `<tr><td colspan="${heads.length}">${__("No records")}</td></tr>`}</tbody></table></div>`;
    const requirements = (result.requirements || []).map(r => {
        const alloc = (r.allocations || []).map(a => {
            const parts = a.source.split(":");
            const ref = parts[0] === "Purchase Order" ? link("purchase-order", parts[1]) : parts[0] === "Work Order" ? link("work-order", parts[1]) : esc(a.source);
            return `${ref}: ${esc(a.qty)} (${esc(a.date)})`;
        }).join("<br>");
        const flags = [r.past_due ? __("Past due") : "", r.late_release ? __("Release overdue") : "", (r.late_supply || []).length ? __("Later supply exists") : ""].filter(Boolean).join(", ");
        return `<tr data-row-id="${esc(r.id)}" data-short="${Number(r.net_qty) > 0 ? "1" : "0"}"><td>${esc(r.id)} / ${esc(r.parent_id || "—")} <button class="btn btn-xs btn-default led-trace-row" data-id="${esc(r.id)}">${__("Trace")}</button></td><td>${esc(r.demand_id)}</td><td>${link("item", r.item)}</td><td>${link("bom", r.bom)}</td><td>${esc(r.date)}</td><td>${esc(r.gross_qty)}</td><td>${esc(r.allocated_qty ?? r.stock_allocated)}</td><td>${esc(r.net_qty)}</td><td>${alloc}</td><td>${esc(r.release_date)} ${esc(flags)}</td></tr>`;
    }).join("");
    let reviews = {};
    try { reviews = JSON.parse(frm.doc.review_json || "{}"); } catch (e) { reviews = {}; }
    const can_work_with_recs = frm.has_perm("write") && !mrp_evidence_invalid(frm.doc) && frm.doc.mode === "ERPNext";
    const can_review = can_work_with_recs && (frappe.session.user === "Administrator" ||
        frappe.user.has_role(["Manufacturing Manager", "System Manager", "LED Production Manager"]));
    const can_use_draft = can_work_with_recs && (can_review || frappe.user.has_role("LED Production Planner"));
    const can_create_draft = can_use_draft && frappe.model.can_create("Material Request");
    const recs = (result.recommendations || []).map((r, i) => {
        const review = reviews[String(i)] || {};
        const review_buttons = can_review && !review.draft ? `<button class="btn btn-xs btn-default led-review" data-index="${i}" data-decision="Approved">${__("Approve")}</button> <button class="btn btn-xs btn-default led-review" data-index="${i}" data-decision="Rejected">${__("Reject")}</button>` : "";
        const mts_source = (result.mts?.items || []).find(x => x.single_bucket_delta_supported && x.item === r.item && x.demand_id === r.demand_id && r.action === "Manufacture");
        const reconcile = can_review && mts_source ? `<button class="btn btn-xs btn-default led-reconcile" data-index="${i}">${__("Reconcile source")}</button>` : "";
        const draft = review.draft ? `${link("material-request", review.draft)} ${can_use_draft && review.status === "Approved" ? `<button class="btn btn-xs btn-default led-draft" data-index="${i}">${__("Check existing draft")}</button>` : ""}` : can_create_draft && review.status === "Approved" ? `<button class="btn btn-xs btn-primary led-draft" data-index="${i}">${__("Create draft")}</button>` : "";
        const source = r.source_work_order ? link("work-order", r.source_work_order) : r.source_purchase_order ? link("purchase-order", r.source_purchase_order.split(":")[1]) : "";
        return `<tr><td>${link("item", r.item)}</td><td>${esc(r.action)}</td><td>${esc(r.qty)}</td><td>${esc(r.date)}</td><td>${esc(r.release_date)}</td><td>${esc(r.demand_id)} / ${esc(r.priority)}</td><td>${esc((r.requirement_ids || []).join(", "))}</td><td>${source}</td><td>${esc(review.status || "Pending")} ${review_buttons} ${reconcile}</td><td>${draft}</td></tr>`;
    }).join("");
    const issues = (result.exceptions || []).map(e => `<li>${esc(e.item)} ${esc(e.reason)}</li>`).join("");
    const assumptions = (result.assumptions || []).map(a => `<li>${esc(a)}</li>`).join("");
    const plan_link = result.summary && result.summary.plan ? `<p>${__("Production Plan")}: ${link("production-plan", result.summary.plan)}; ${__("remaining quantity")}: ${esc(result.summary.remaining_qty)}</p>` : "";
    target.html(`${plan_link}<h4>${__("Requirements and pegging")}</h4><p>${__("Parent row and demand identify the path to the finished product. Net quantities are shortages.")}</p><input class="form-control led-filter" type="search" placeholder="${__("Filter item, demand or date")}"><label><input type="checkbox" class="led-short-only"> ${__("Shortages only")}</label><p class="led-trace text-muted"></p>${table(["Row / parent", "Demand", "Item", "BOM", "Required", "Gross", "Allocated", "Net", "Supply", "Release / warnings"], requirements, "led-requirements")}<h4>${__("Recommendations")}</h4>${table(["Item", "Action", "Quantity", "Required", "Release", "Demand / priority", "Requirement rows", "Source", "Review", "Draft"], recs)}<h4>${__("Planning exceptions")}</h4><ul>${issues || `<li>${__("None")}</li>`}</ul><h4>${__("Assumptions and limits")}</h4><ul>${assumptions || `<li>${__("None")}</li>`}</ul>`);
    target.off("input change", ".led-filter, .led-short-only").on("input change", ".led-filter, .led-short-only", () => {
        const query = String(target.find(".led-filter").val() || "").toLowerCase();
        const shortages = target.find(".led-short-only").is(":checked");
        target.find(".led-requirements tbody tr[data-row-id]").each(function () {
            $(this).toggle(this.textContent.toLowerCase().includes(query) && (!shortages || $(this).data("short") === 1));
        });
    });
    target.off("click", ".led-trace-row").on("click", ".led-trace-row", function () {
        const index = new Map((result.requirements || []).map(r => [String(r.id), r]));
        let row = index.get(String($(this).data("id")));
        const path = [];
        while (row) { path.unshift(row.item); row = row.parent_id ? index.get(String(row.parent_id)) : null; }
        target.find(".led-trace").text(__("Demand path") + ": " + path.join(" → "));
    });
    target.off("click", ".led-review").on("click", ".led-review", function () {
        if (frm.is_dirty()) { frappe.msgprint(__("Save changes before reviewing.")); return; }
        frm.call("review_recommendation", {recommendation_index: $(this).data("index"), decision: $(this).data("decision")}).then(() => frm.reload_doc());
    });
    target.off("click", ".led-reconcile").on("click", ".led-reconcile", function () {
        if (frm.is_dirty()) { frappe.msgprint(__("Save changes before reconciling.")); return; }
        const index = $(this).data("index");
        const rec = (result.recommendations || [])[index];
        const decision = (result.mts?.items || []).find(x => x.single_bucket_delta_supported && x.item === rec.item && x.demand_id === rec.demand_id);
        if (!decision) { frappe.msgprint(__("No supported MTS source.")); return; }
        frm.call("reconcile_mts_allocations", {recommendation_index: index, warehouse: decision.warehouse}).then(r => {
            const x = r.message;
            frappe.msgprint(__("Eligible: {0}; allocated before: {1}; allocated after: {2}.", [x.eligible_qty, x.allocated_before, x.allocated_after]));
            frm.reload_doc();
        });
    });
    target.off("click", ".led-draft").on("click", ".led-draft", function () {
        if (frm.is_dirty()) { frappe.msgprint(__("Save changes before creating a draft.")); return; }
        const index = $(this).data("index");
        const rec = (result.recommendations || [])[index];
        const snapshot = JSON.parse(frm.doc.snapshot_json || '{}');
        const scope = snapshot.warehouses || [];
        const preferred = rec.action === 'Purchase' ? 'Stores' : rec.item.startsWith('LED-DOWNLIGHT') || rec.item === 'LED-INDUSTRIAL-CUSTOM' ? 'Finished Goods' : 'Semi Finished Goods';
        const defaultWarehouse = scope.find(w=>w.startsWith(preferred+' - '));
        frappe.prompt([{fieldname: "warehouse", fieldtype: "Link", options: "Warehouse", label: __("Target warehouse"), reqd: 1,
            default:defaultWarehouse, get_query:()=>({filters:{name:['in',scope],company:frm.doc.company,is_group:0,disabled:0}})}], values => {
            // Each call is a separate HTTP transaction; Frappe rolls back a
            // deadlocked request before a retry reads committed state again.
            const create = async () => {
                for (let attempt = 0; attempt < 3; attempt++) {
                    try {
                        await frm.call("create_recommendation_draft", {recommendation_index: index, warehouse: values.warehouse});
                        await frm.reload_doc();
                        return;
                    } catch (error) {
                        const kind = error?.responseJSON?.exc_type || error?.exc_type;
                        if (kind !== "QueryDeadlockError" || attempt === 2) throw error;
                    }
                }
            };
            create();
        }, __("Create Material Request draft"));
    });
}
