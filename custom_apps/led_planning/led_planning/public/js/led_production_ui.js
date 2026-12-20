/** Display helpers shared by Production Control, Plan Again and the exception list. Text is always set as text. */
(() => {
    if (window.ledProductionUI) return;

    const colors = {
        Ready: "green", "On Time": "green", "Awaiting Receipt": "orange", "At Risk": "orange", Shortage: "red", Late: "red",
        "Needs Review": "gray", "Not Assessed": "gray", "No Date": "gray", Urgent: "red", Upcoming: "orange",
        Draft: "gray", "Pending Approval": "orange", Approved: "green", Rejected: "red", Superseded: "gray", Cancelled: "gray",
        New: "blue", "In Progress": "orange", Resolved: "green",
        Updated: "green", Started: "green", Closed: "gray", "Not changed": "orange", "Changed differently": "red", "No date to apply": "gray",
        Interim: "orange", "No output yet": "gray", "Recorded, with gaps": "orange", "Recorded, with assumptions": "orange", "Recorded plus estimates": "green",
        Recorded: "green", Estimated: "blue", Allocated: "blue", Assumption: "orange", "Not enough data": "red", Note: "gray", Discarded: "gray",
    };
    const states = {Shortage: "Short", "Awaiting Receipt": "Waiting for delivery", Ready: "Ready"};

    const node = (tag, parent, text) => {
        const element = $(`<${tag}>`).appendTo(parent);
        return text === undefined ? element : element.text(text);
    };
    const button = (parent, label, action, primary) =>
        node(`button type='button' class='btn btn-sm ${primary ? "btn-primary" : "btn-default"}'`, parent, __(label)).on("click", action);
    const notice = (parent, text, warning) =>
        node(`p class='led-notice${warning ? " led-warning" : ""}'`, parent, text).attr("role", warning ? "alert" : "status");
    const chip = (parent, state) => node(`span class='indicator-pill no-indicator-dot ${colors[state] || "gray"}'`, parent, __(states[state] || state));
    const day = value => value ? frappe.datetime.str_to_user(String(value).slice(0, 10)) : "–";
    const time = value => value ? frappe.datetime.str_to_user(String(value).slice(0, 19)) : "–";
    const qty = (value, uom) => {
        if (value === null || value === undefined || value === "") return "–";
        const [whole, part] = String(value).split(".");
        return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (part && Number(part) ? "." + part : "") + (uom ? " " + uom : "");
    };
    const has = (...roles) => roles.some(role => frappe.user.has_role(role));

    /** A link to a native record, or plain text when the server withheld the name. */
    function record(parent, doctype, name, hidden) {
        if (!name) return node("span class='text-muted'", parent, hidden || "–");
        return node("button type='button' class='btn btn-link btn-sm p-0'", parent, name).attr("title", __("Open {0}", [__(doctype)]))
            .on("click", () => frappe.set_route("Form", doctype, name));
    }

    /** Headings ending in # are numbers. A cell is text or a function that fills it. */
    function table(parent, headings, rows, empty, size = 25) {
        if (!rows.length) return notice(parent, __(empty || "Nothing to show."));
        const host = node("div", parent);
        const draw = page => {
            host.empty();
            const element = node("table class='table led-table'", node("div class='led-table-scroll' tabindex='0'", host));
            const head = node("tr", node("thead", element));
            headings.forEach(label => node(`th scope='col'${label.endsWith("#") ? " class='led-number'" : ""}`, head, __(label.replace("#", ""))));
            const content = node("tbody", element);
            rows.slice((page - 1) * size, page * size).forEach(row => {
                const line = node("tr", content);
                row.forEach((value, index) => {
                    const cell = node(`td${headings[index].endsWith("#") ? " class='led-number text-nowrap'" : ""}`, line);
                    if (typeof value === "function") value(cell);
                    else cell.text(value ?? "–");
                });
            });
            window.ledPlanningUI.pager(host, page, size, rows.length, draw);
        };
        draw(1);
        return host;
    }

    /** Decision numbers. A tile with an action is a button; null means that the source was not available. */
    function tiles(parent, rows) {
        const host = node("div class='led-kpis'", parent);
        rows.forEach(([label, value, action, active]) => {
            const card = node(action ? "button type='button' class='led-kpi led-kpi-action'" : "div class='led-kpi'", host);
            if (action) card.attr("aria-pressed", active ? "true" : "false").on("click", action);
            node("div class='text-muted'", card, __(label));
            node("strong", card, value === null || value === undefined ? __("Not available") : String(value));
        });
        return host;
    }

    /** One change at a time. The server message explains a refusal and entered values stay. */
    let busy = false;
    async function act(control, method, args, done, type) {
        if (busy) return;
        busy = true;
        control?.prop("disabled", true);
        try {
            await done(await (type ? frappe.xcall(method, args, type) : frappe.xcall(method, args)));
        } catch (error) {
            // Desk already shows the message of the server.
        } finally {
            busy = false;
            control?.prop("disabled", false);
        }
    }

    window.ledProductionUI = Object.freeze({node, button, notice, chip, day, time, qty, has, record, table, tiles, act});
})();
