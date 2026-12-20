"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");

const source = readFileSync(path.resolve(__dirname, "../public/js/production_plan.js"), "utf8");
const LABEL = "Work Order / Subcontract PO";

function open({write = false, create = true, docstatus = 1, offered = true} = {}) {
    let handlers;
    const calls = [], native = () => calls.push("native form method");
    const frm = {doctype: "Production Plan", doc: {name: "PLAN-1", docstatus}, custom_buttons: offered ? {[LABEL]: native} : {},
        has_perm: () => write, reload_doc: () => calls.push("reload"),
        remove_custom_button(label) { delete this.custom_buttons[label]; },
        add_custom_button(label, action) { this.custom_buttons[label] = action; }};
    vm.runInNewContext(source, {__: text => text, frappe: {ui: {form: {on: (doctype, events) => { handlers = events; }}},
        model: {can_create: () => create}, call: async request => { calls.push(request); }}});
    handlers.refresh(frm);
    return {calls, press: () => frm.custom_buttons[LABEL]?.(), offered: () => Boolean(frm.custom_buttons[LABEL])};
}

test("a Manager without Write on the plan runs the native method on the stored plan", async () => {
    const form = open();
    await form.press();
    assert.equal(form.calls[0].method, "run_doc_method");
    assert.deepEqual({...form.calls[0].args}, {dt: "Production Plan", dn: "PLAN-1", method: "make_work_order"});
    assert.equal(form.calls[1], "reload");
});

test("ERPNext's button stays as it is for every other user and state", async () => {
    for (const state of [{write: true}, {create: false}, {docstatus: 0}]) {
        const form = open(state);
        await form.press();
        assert.deepEqual(form.calls, ["native form method"], JSON.stringify(state));
    }
    assert.equal(open({offered: false}).offered(), false);
});
