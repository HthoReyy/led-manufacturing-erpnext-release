"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const source = readFileSync(path.resolve(__dirname, "../led_planning/doctype/led_mrp_run/led_mrp_run.js"), "utf8");
const settle = async () => { for (let i = 0; i < 6; i++) await new Promise(resolve => setImmediate(resolve)); };

/** The small Desk and jQuery surface used by the saved material plan. */
function open() {
    class Element {
        constructor(markup) {
            this.tag = /^<(\w+)/.exec(markup)?.[1];
            this.attrs = Object.fromEntries([...markup.matchAll(/([\w-]+)="([^"]*)"/g)].map(match => [match[1], match[2]]));
            this.children = []; this.handlers = {}; this.label = ""; this[0] = {isConnected: true};
        }
        appendTo(parent) { this.up = parent; parent.children.push(this); return this; }
        append() { return this; }
        parent() { return this.up; }
        add(other) { const all = [this, other]; return {add() { return this; }, on() { return this; }, prop(...args) { all.forEach(x => x.prop(...args)); return this; }}; }
        empty() { this.children = []; return this; }
        text(value) { this.label = String(value); return this; }
        attr(name, value) { this.attrs[name] = value; return this; }
        prop(name, value) { this.attrs[name] = value; return this; }
        addClass() { return this; }
        toggleClass() { return this; }
        toggle(shown) { this.hidden = !shown; return this; }
        hide() { return this.toggle(false); }
        val() { return this.value ?? ""; }
        on(event, handler) { this.handlers[event] = handler; return this; }
        one(event, handler) { return this.on(event, handler); }
        off() { return this; }
    }
    const status = [], sent = [];
    let events;
    const target = new Element("<div>");
    const nodes = (parent = target) => parent.hidden ? [] : [parent, ...parent.children.flatMap(nodes)];
    const frappe = {
        ui: {form: {on: (_doctype, handlers) => { events = handlers; }}},
        utils: {escape_html: value => value}, datetime: {get_today: () => "2026-12-20"}, msgprint() {},
        session: {user: "manager@example.invalid"}, user: {has_role: roles => [roles].flat().includes("LED Production Manager")},
        model: {can_create: () => true}, call: async () => ({message: {state: "empty"}}),
        xcall: () => new Promise((resolve, reject) => status.push({resolve, reject})),
    };
    const context = vm.createContext({frappe, $: markup => new Element(markup), document: {createTextNode: value => value}, setup_input_buttons() {},
        __: (message, values = []) => message.replace(/\{(\d+)\}/g, (match, index) => values[index] ?? match)});
    vm.runInContext(source, context);
    context.setup_input_buttons = () => {};
    const row = (qty, date) => ({action: "Purchase", item: "HEAT-SINK", qty, date, release_date: date});
    const frm = {
        doc: {name: "RUN-1", company: "Company", mode: "ERPNext", status: "Calculated", as_of_date: "2026-12-20", review_json: "{}",
            snapshot_json: JSON.stringify({purpose: "Forecast Material Planning"}),
            result_json: JSON.stringify({recommendations: [row(13, "2026-12-31"), row(400, "2026-12-31")],
                material_actions: {0: {outstanding_qty: 13}, 1: {outstanding_qty: 400}}})},
        fields_dict: {results_view: {$wrapper: target}}, $wrapper: new Element("<form>"), dashboard: {add_comment() {}},
        is_new: () => false, is_dirty: () => false, has_perm: () => true, set_df_property() {}, toggle_display() {}, set_intro() {}, add_custom_button() {},
        call: async (method, args) => { sent.push([method, args]); return {}; }, reload_doc: async () => {},
    };
    return {
        frm, status, sent, refresh: () => events.refresh(frm),
        boxes: () => nodes().filter(node => node.attrs.type === "checkbox" && node.attrs["aria-label"]?.startsWith("Select ")),
        tick(box) { box.checked = true; box.handlers.change.call(box); },
        press: label => nodes().find(node => node.tag === "button" && node.label === label).handlers.click(),
    };
}

test("rows can be ticked only after the release status is known, so no selection is lost", async () => {
    const page = open();
    page.refresh();
    assert.equal(page.boxes().length, 0);
    page.status[0].resolve({active_run: "RUN-1", revision: 4, available: true});
    await settle();
    assert.equal(page.boxes().length, 2);
    page.refresh();  // A reload asks again and may not offer rows drawn from the earlier answer.
    assert.equal(page.boxes().length, 0);
});

test("rows of one item and date are told apart, and the review carries the release revision", async () => {
    const page = open();
    page.refresh();
    page.status[0].resolve({active_run: "RUN-1", revision: 4, available: true});
    await settle();
    const labels = page.boxes().map(box => box.attrs["aria-label"]);
    assert.deepEqual(labels, ["Select HEAT-SINK 13 for 2026-12-31", "Select HEAT-SINK 400 for 2026-12-31"]);
    page.tick(page.boxes()[1]);
    await page.press("Approve Selected");
    assert.deepEqual(JSON.parse(JSON.stringify(page.sent)),
        [["review_material_purchases", {indexes: [1], decision: "Approved", expected_release_revision: 4}]]);
});

test("without a release status the plan stays reviewable but creates no request", async () => {
    const page = open();
    page.refresh();
    page.status[0].reject(new Error("offline"));
    await settle();
    page.tick(page.boxes()[0]);
    await page.press("Approve Selected");
    assert.equal("expected_release_revision" in page.sent[0][1], false);
    assert.throws(() => page.press("Create Purchase Request"));
});
