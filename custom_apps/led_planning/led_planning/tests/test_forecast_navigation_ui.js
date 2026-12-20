"use strict";

// Runs the shared navigation helper and the real MM/MTS pages together, so a
// hand-off cannot pass here while being lost in Desk. Set LED_UI_ROOT to run the
// same cases against another copy of the application directory.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const root = process.env.LED_UI_ROOT || path.resolve(__dirname, "..");
const MM = "demand-forecast-explorer", MTS = "mts-inventory-planning", FORM = "Form";
const LATEST = "LED-FC-00016", CHOSEN = "LED-FC-00015";
const WAREHOUSES = ["Finished Goods", "Stores"];
const settle = async () => { for (let i = 0; i < 40; i++) await new Promise(done => setImmediate(done)); };
const gate = () => { let open; const wait = new Promise(done => { open = done; }); return {wait, open}; };

function versionData(name) {
    return {version: name, status: "Approved", method: "PPC-WLS", origin: "2026-12-01", coverage_start: "2026-12-02",
        coverage_end: "2027-01-27", from_date: "2026-12-02", to_date: "2027-01-27", summaries: [], rows: [],
        items: [{item_code: "Item-A", item_name: "A", stock_uom: "Nos"}, {item_code: "Item-B", item_name: "B", stock_uom: "Nos"}]};
}

function desk(route, {api} = {}) {
    let current = [FORM, "LED Forecast Version", CHOSEN], now = 1000;
    const fields = {}, calls = [], listeners = [], primary = {};
    class Element {
        constructor(tag) { Object.assign(this, {0: this, length: 1, tag, children: [], handlers: {}, attrs: {}}); }
        appendTo(parent) { parent.children.push(this); this.up = parent; return this; }
        append(node) { this.children.push(node); return this; }
        empty() { this.children = []; this.label = ""; return this; }
        remove() { if (this.up) this.up.children = this.up.children.filter(node => node !== this); return this; }
        text(value) { this.label = String(value); return this; }
        attr(name, value) { if (typeof name === "string") this.attrs[name] = value; return this; }
        prop(name, value) { if (arguments.length === 1) return this.attrs[name]; this.attrs[name] = value; return this; }
        val(value) { if (!arguments.length) return this.value || ""; this.value = value; return this; }
        on(events, handler) { for (const event of events.split(" ")) this.handlers[event] = handler; return this; }
        trigger(event) { return this.handlers[event]?.(); }
        parent() { return this.up || new Element("parent"); }
        is(state) { return Boolean(this.attrs[state.slice(1)]); }
        get isConnected() { return true; }
    }
    for (const name of ["toggle", "toggleClass", "addClass", "find", "prev", "eq", "last", "wrapInner", "each"])
        Element.prototype[name] = function () { return this; };
    Element.prototype.children_ = null;
    const main = new Element("main"), wrapper = new Element("wrapper");
    const walk = node => [node, ...node.children.flatMap(child => child instanceof Element ? walk(child) : [])];
    const $ = value => value instanceof Element ? value : new Element(/^<(\w+)/.exec(value)?.[1] || "node");
    const respond = async (method, args = {}) => {
        calls.push({method, args: JSON.parse(JSON.stringify(args))});
        const custom = await api?.(method, args);
        if (custom !== undefined) { if (custom instanceof Error) throw custom; return custom; }
        if (method === "frappe.client.get_list") return args.doctype === "Company" ? [{name: "Company"}] :
            WAREHOUSES.map(name => ({name, warehouse_name: name}));
        if (method.endsWith(".planning_defaults")) return {warehouses: WAREHOUSES, fg_warehouse: "Finished Goods"};
        if (method.endsWith(".report")) return versionData(args.version || LATEST);
        if (method.endsWith("material_planning.preview")) return {rows: [], exceptions: [], filters: {due_soon_days: 7},
            summary: {materials_required: 0, materials_requiring_purchase: 0, overdue_releases: 0, due_within: 0, exception_count: 0}};
        if (method.endsWith("mts.preview")) return {snapshot_digest: "digest", mts: {items: []}, exceptions: []};
        throw Error("Unexpected method " + method);
    };
    const page = {main, wrapper, btn_primary: new Element("button"), clear_primary_action() {}, add_inner_button() {},
        set_primary_action(label, action) { primary.label = label; primary.action = action; }};
    const frappe = {
        require: () => Promise.resolve(), pages: {[MM]: {}, [MTS]: {}}, session: {user: "planner"},
        user: {has_role: () => true}, defaults: {get_user_default: () => "Company"},
        datetime: {get_today: () => "2026-12-19", add_days: day => day},
        utils: {escape_html: value => value}, Chart: class { destroy() {} }, msgprint() {}, show_alert() {},
        get_route: () => current,
        set_route: (...next) => { current = next; listeners.forEach(listener => listener()); return Promise.resolve(); },
        router: {on(event, listener) { if (event === "change") listeners.push(listener); }},
        xcall: respond, call: async ({method, args}) => ({message: await respond(method, args)}),
        ui: {form: {make_control: ({df, parent}) => {
            const many = df.fieldtype === "MultiSelectList";
            let value = many ? [] : "";
            const field = {df, $wrapper: new Element("control").appendTo(parent), $list_wrapper: new Element("list"),
                get_value: () => value, set_input: next => { value = next; }, update_status() {}, process_options: list => list,
                set_value: async next => {
                    const changed = JSON.stringify(next) !== JSON.stringify(value);
                    value = next; field.values = next;
                    if (changed) await df.change?.();
                }};
            return fields[df.fieldname] = field;
        }}},
    };
    frappe.ui.make_app_page = () => page;
    class Clock extends Date { static now() { return now; } }
    const context = vm.createContext({frappe, $, window: {}, Date: Clock, document: {createTextNode: String}, console,
        __: (message, values = []) => String(message).replace(/\{(\d+)\}/g, (match, index) => values[index] ?? match)});
    const load = file => vm.runInContext(readFileSync(path.join(root, file), "utf8"), context, {filename: file});
    load("public/js/led_planning_ui.js");
    const folder = route.replaceAll("-", "_");
    load(`led_planning/page/${folder}/${folder}.js`);
    let opened = false;
    const ui = {
        fields, calls, primary,
        version: () => fields[route === MM ? "version" : "forecast_version"].get_value(),
        node: (label, attribute) => walk(main).find(node => attribute ? node.attrs[attribute] === label : node.label === label),
        text: () => walk(main).map(node => node.label).filter(Boolean).join(" | "),
        advance: ms => { now += ms; },
        go: scope => context.window.ledPlanningUI.go(route, scope),
        // Desk runs page load once, then a show event on every visit.
        enter() {
            if (current[0] !== route) frappe.set_route(route);
            if (!opened) { opened = true; frappe.pages[route].on_page_load(wrapper); }
            frappe.pages[route].on_page_show(wrapper);
        },
        leave(...destination) {
            frappe.set_route(...(destination.length ? destination : ["List", "Item"]));
            for (const [event, handler] of Object.entries(wrapper.handlers)) if (event.startsWith("hide.")) handler();
        },
        async calculate() {
            const before = calls.length;
            if (route === MTS) fields.reuse_policy.set_input("Reuse Existing Forecast / Drop Past Targets");
            await (route === MM ? primary.action() : walk(main).find(node => node.label === "Calculate MTS").trigger("click"));
            await settle();
            return calls.slice(before).filter(call => call.method.endsWith(".preview"))
                .map(({args}) => args.inputs.forecast_version || args.inputs.mts.forecast_version);
        },
    };
    return ui;
}
const link = {company: "Company", forecast_version: CHOSEN, items: ["Item-A"], mode: "material",
    from_date: "2026-12-19", to_date: "2027-01-27"};
const isCompany = (method, args) => method === "frappe.client.get_list" && args.doctype === "Company";

for (const route of [MM, MTS]) {
    test(`${route}: a page slower than any timeout still calculates the chosen Version`, async () => {
        const slow = gate();
        const ui = desk(route, {api: (method, args) => isCompany(method, args) ? slow.wait.then(() => undefined) : undefined});
        ui.go(link);
        ui.enter();
        await settle();
        ui.advance(10 * 60 * 1000);
        slow.open();
        await settle();
        assert.equal(ui.version(), CHOSEN);
        assert.deepEqual([...ui.fields.items.get_value()], ["Item-A"]);
        assert.deepEqual(await ui.calculate(), [CHOSEN]);
    });

    test(`${route}: an unavailable linked Version is named, cleared and never replaced`, async () => {
        const ui = desk(route, {api: (method, args) =>
            method.endsWith(".report") && args.version === CHOSEN ? Error("denied") : undefined});
        ui.go(link);
        ui.enter();
        await settle();
        assert.equal(ui.version(), "");
        assert.match(ui.text(), /Forecast Version LED-FC-00015 could not be opened.*Select an Approved Forecast Version/);
        assert.deepEqual(await ui.calculate(), []);
        // An explicit selection by the planner is accepted again.
        await ui.fields[route === MM ? "version" : "forecast_version"].set_value(LATEST);
        await settle();
        assert.deepEqual(await ui.calculate(), [LATEST]);
    });

    test(`${route}: a linked company outside the planner's scope leaves no usable Version`, async () => {
        const ui = desk(route, {api: (method, args) =>
            isCompany(method, args) && args.filters.name === "Other Company" ? [] : undefined});
        ui.enter();
        await settle();
        ui.leave(FORM);
        ui.go({...link, company: "Other Company"});
        ui.enter();
        await settle();
        assert.equal(ui.version(), "");
        assert.match(ui.text(), /could not be opened/);
        assert.deepEqual(await ui.calculate(), []);
    });

    test(`${route}: leaving before the link is applied resumes the same Version on return`, async () => {
        const slow = gate();
        let held = false;
        const ui = desk(route, {api: (method, args) =>
            held && isCompany(method, args) ? slow.wait.then(() => undefined) : undefined});
        ui.enter();
        await settle();
        ui.leave(FORM);
        held = true;
        ui.go(link);
        ui.enter();
        await settle();
        ui.leave();
        ui.enter();
        slow.open();
        await settle();
        assert.equal(ui.version(), CHOSEN);
        assert.deepEqual(await ui.calculate(), [CHOSEN]);
    });

    test(`${route}: calculation waits for the linked Version`, async () => {
        const slow = gate();
        let held = false;
        const ui = desk(route, {api: (method, args) =>
            held && isCompany(method, args) ? slow.wait.then(() => undefined) : undefined});
        ui.enter();
        await settle();
        if (route === MTS) await ui.fields.forecast_version.set_value(LATEST);
        await settle();
        ui.leave(FORM);
        held = true;
        ui.go(link);
        ui.enter();
        await settle();
        assert.deepEqual(await ui.calculate(), []);
        slow.open();
        await settle();
        assert.deepEqual(await ui.calculate(), [CHOSEN]);
    });

    test(`${route}: a link abandoned for another page is not applied later`, async () => {
        const ui = desk(route);
        ui.go(link);
        ui.leave();
        ui.enter();
        await settle();
        assert.equal(ui.version(), route === MM ? LATEST : "");
    });

    test(`${route}: normal navigation keeps the existing default behaviour`, async () => {
        const ui = desk(route);
        ui.enter();
        await settle();
        assert.equal(ui.version(), route === MM ? LATEST : "");
        assert.deepEqual(await ui.calculate(), route === MM ? [LATEST] : []);
    });

    test(`${route}: the most recent link wins over an earlier Version`, async () => {
        const ui = desk(route);
        ui.go(link);
        ui.enter();
        await settle();
        ui.leave(FORM);
        ui.go({...link, forecast_version: LATEST});
        ui.enter();
        await settle();
        assert.equal(ui.version(), LATEST);
        assert.deepEqual(await ui.calculate(), [LATEST]);
    });
}

const purchaseRow = {index: 3, item: "Item-A", actionable: true, gross_qty: "5", allocated_qty: "0", outstanding_qty: "5", uom: "Nos",
    required_date: "2026-12-28", release_date: "2026-12-20", status: "Due Soon", requests: [], later_requests: [], incoming: [], requirements: [],
    warnings: [], review: "Approved"};

/** A saved plan with one approved, selected row; `state` is the release status the server reports. */
async function savedPlan(state) {
    const ui = desk(MM, {api: (method, args) => {
        if (method.endsWith("material_planning.preview")) return {rows: [{...purchaseRow}], exceptions: [], assumptions: [], snapshot_digest: "digest",
            can_save: true, filters: {due_soon_days: 7}, summary: {schedule: {}}};
        if (method.endsWith("material_planning.save")) return {run: "RUN-1"};
        if (method.endsWith("saved_rows")) return {rows: [{...purchaseRow}], can_review: false, can_create: true};
        if (method.endsWith("get_release_status")) return state instanceof Error ? state : {...state};
        if (method === "run_doc_method") return [{name: "MR-1"}, {name: "MR-2"}];
    }});
    ui.enter();
    await settle();
    await ui.calculate();
    const press = async label => { ui.node(label).trigger("click"); await settle(); };
    await press("Save Material Plan");
    ui.node("Select Item-A 5 for 2026-12-28", "aria-label").handlers.change.call({checked: true});
    return {ui, press, create: () => ui.node("Create Purchase Request")};
}

test(`${MM}: the plan in operational release sends its revision with the request`, async () => {
    const {ui, press, create} = await savedPlan({available: true, active_run: "RUN-1", revision: 7});
    assert.equal(create().attrs.disabled, false);
    assert.match(ui.text(), /Operational release revision 7/);
    await press("Create Purchase Request");
    const sent = ui.calls.find(call => call.method === "run_doc_method");
    assert.equal(sent.args.method, "create_material_purchase_requests");
    assert.deepEqual(JSON.parse(sent.args.args), {indexes: [3], expected_release_revision: 7});
});

for (const [name, state, reason] of [
    ["a what-if plan", {available: true, active_run: "RUN-9", revision: 7}, /What-if plan/],
    ["a disabled release", {available: false, active_run: "RUN-1", revision: 7}, /unavailable on this site/],
    ["an unknown release status", Error("denied"), /status is unavailable/],
]) test(`${MM}: ${name} cannot create a request and the page says why`, async () => {
    const {ui, create} = await savedPlan(state);
    assert.equal(create().attrs.disabled, true);
    assert.match(ui.text(), reason);
});
