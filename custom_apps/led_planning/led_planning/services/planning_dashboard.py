"""Permission-scoped projections of existing planning and native records."""
from dataclasses import dataclass
from datetime import timedelta
import json

import frappe
import frappe.share
from frappe.model import get_permitted_fields

from led_planning.adapters import historical_demand
from led_planning.engine.explosion import number
from led_planning.engine.forecast_explorer import aggregate, iso_date, period_bounds, read_daily
from led_planning.engine.historical_dataset import VERSION as CERTIFIED_DATASET
from led_planning.engine.material_planning import purchase_rows
from led_planning.services import forecast_version, mrp_access

RUN = "LED MRP Run"
VERSION = "LED Forecast Version"
CLAIM = "LED Replenishment Claim"
REQUEST = "Material Request"
MM_PURPOSE = "Forecast Material Planning"
MAX_CANDIDATES = 200
RUN_CANDIDATE_BATCH = 20
MAX_PAGE_SIZE = 50
GRAINS = {"Day": "Daily", "Week": "Weekly", "Month": "Monthly"}
REVIEW_ROLES = {"Manufacturing Manager", "System Manager"}
RUN_FIELDS = ("company", "status", "is_invalid", "mode", "as_of_date", "horizon_days",
              "input_json", "snapshot_json", "result_json")
CLAIM_FIELDS = ("company", "warehouse", "item_code", "state", "requirement_date", "source_run",
                "recommendation_index", "action", "covered_qty", "native_doctype", "native_name", "demand_id")
MR_FIELDS = ("company", "docstatus", "status", "schedule_date", "material_request_type")
MR_ITEM_FIELDS = {"item_code", "warehouse", "schedule_date", "stock_qty", "stock_uom"}
UNAVAILABLE = "These results are unavailable for the selected scope."
SECTIONS = {
    "overview", "run_choices", "forecast_drafts", "approved_forecasts", "demand_outlook",
    "material_shortages", "uncovered", "claim_attention", "native_requests", "record_links",
}


class Unavailable(Exception):
    """The requested result cannot be safely established."""


def name_value(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 140 or "\0" in value:
        raise ValueError("Select a valid dashboard scope.")
    return value


@dataclass(frozen=True)
class Scope:
    company: str
    workflow: str = ""
    warehouses: tuple = ()
    run_id: str = ""
    window: tuple = ()
    forecast_version: str = ""
    item_code: str = ""
    grain: str = "Day"
    claim_id: str = ""

    @classmethod
    def parse(cls, data):
        if isinstance(data, str):
            if len(data) > 20_000:
                raise ValueError("Select a smaller dashboard scope.")
            data = json.loads(data)
        if not isinstance(data, dict) or data.keys() - cls.__dataclass_fields__.keys():
            raise ValueError("Select valid dashboard filters.")
        company = name_value(data.get("company"))
        workflow = data.get("workflow") or ""
        grain = data.get("grain") or "Day"
        if workflow not in ("", "MM", "MTS") or grain not in GRAINS:
            raise ValueError("Select a valid workflow and period.")
        warehouses = data.get("warehouses") or []
        if not isinstance(warehouses, list) or len(warehouses) > 100:
            raise ValueError("Select up to 100 planning warehouses.")
        warehouses = tuple(sorted({name_value(v) for v in warehouses}))
        window = data.get("window") or {}
        if window:
            if not isinstance(window, dict) or set(window) != {"start", "end"}:
                raise ValueError("Select both scope dates.")
            first, last = iso_date(window["start"]), iso_date(window["end"])
            if first > last or (last - first).days > 3660:
                raise ValueError("Select an ordered date range of up to ten years.")
            window = (first.isoformat(), last.isoformat())
        return cls(company, workflow, warehouses, name_value(data["run_id"]) if data.get("run_id") else "",
                   tuple(window), name_value(data["forecast_version"]) if data.get("forecast_version") else "",
                   name_value(data["item_code"]) if data.get("item_code") else "", grain,
                   name_value(data["claim_id"]) if data.get("claim_id") else "")

    def contains(self, value):
        return not self.window or self.window[0] <= str(value) <= self.window[1]

    def public(self, run=None):
        return {"company": self.company, "workflow": self.workflow or None, "warehouses": list(self.warehouses),
                "run_id": run["name"] if run else None}


def object_json(raw):
    value = json.loads(raw or "{}")
    if not isinstance(value, dict):
        raise Unavailable()
    return value


def document_link(doctype, name):
    return {"doctype": doctype, "name": name}


def page_rows(rows, page, page_size):
    first = (page - 1) * page_size
    return {"state": "ready" if rows else "empty", "count": len(rows), "rows": rows[first:first + page_size],
            "has_more": first + page_size < len(rows)}


def run_context(doc):
    snapshot = object_json(doc.snapshot_json)
    result = object_json(doc.result_json)
    if (doc.status != "Calculated" or int(doc.is_invalid or 0) or snapshot.get("company") != doc.company
            or str(snapshot.get("as_of_date")) != str(doc.as_of_date)
            or not all(isinstance(result.get(key), list) for key in ("requirements", "shortages", "recommendations"))):
        raise Unavailable()
    warehouses = snapshot.get("warehouses")
    if not isinstance(warehouses, list) or not warehouses:
        raise Unavailable()
    warehouses = sorted({name_value(v) for v in warehouses})
    mm, mts = snapshot.get("material_planning"), snapshot.get("mts")
    workflow = "MM" if snapshot.get("purpose") == MM_PURPOSE and isinstance(mm, dict) else (
        "MTS" if isinstance(mts, dict) and isinstance(mts.get("items"), list) else None
    )
    forecast = snapshot.get("forecast_version") or {}
    if not isinstance(forecast, dict):
        forecast = {}
    purchase = mm.get("purchase_warehouse") if workflow == "MM" else None
    fg = mts.get("fg_warehouse") if workflow == "MTS" else None
    if (workflow == "MM" and purchase not in warehouses) or (workflow == "MTS" and fg not in warehouses):
        raise Unavailable()
    reference = {"name": doc.name, "company": doc.company, "warehouses": warehouses, "workflow": workflow,
                 "as_of_date": iso_date(doc.as_of_date).isoformat(), "creation": str(doc.creation),
                 "forecast_version": forecast.get("name"), "forecast_origin": forecast.get("origin"),
                 "forecast_window": {"start": mm.get("from_date"), "end": mm.get("to_date")} if workflow == "MM" else
                 {"start": forecast.get("coverage_start"), "end": forecast.get("coverage_end")},
                 "horizon_days": doc.horizon_days, "purchase_warehouse": purchase, "fg_warehouse": fg}
    return reference, snapshot, result


def mt_outstanding(snapshot, result, index, recommendation):
    coverage = result.get("purchase_coverage")
    if coverage is not None and not isinstance(coverage, dict):
        raise Unavailable()
    if coverage is not None and str(index) in coverage:
        return number(coverage[str(index)]["outstanding_qty"], "Outstanding quantity")
    # The supported MTS shape retains purchase reconciliation and the
    # coverage allocator when eligible MM balances exist.
    current = isinstance(snapshot.get("mts", {}).get("items"), list) and (
        isinstance(snapshot.get("purchase_reconciliation"), list)
        or isinstance(snapshot.get("mts", {}).get("lineage_summary"), dict)
    )
    if coverage is not None or (current and not snapshot.get("mm_purchase_requests")):
        return number(recommendation["qty"], "Purchase quantity")
    raise Unavailable()


def stock_unit(snapshot, item):
    return name_value(snapshot["policies"][item]["stock_uom"])


def snapshot_rows(reference, snapshot, result, scope, section):
    rows = []
    if section == "material_shortages":
        roots = {row["id"]: row["date"] for row in snapshot["demands"]} if reference["workflow"] == "MM" else {}
        seen = set()
        for row in result["shortages"]:
            if row["id"] in seen or not scope.contains(row["date"]):
                continue
            seen.add(row["id"])
            if reference["workflow"] == "MM" and roots[row["demand_id"]] < snapshot["material_planning"]["from_date"]:
                continue
            net = number(row["net_qty"], "Net quantity")
            if net:
                rows.append({"item_code": row["item"], "required_date": row["date"],
                             "release_date": row["release_date"], "net_qty": str(net),
                             "gross_qty": str(number(row["gross_qty"], "Gross quantity")),
                             "allocated_qty": str(number(row["allocated_qty"], "Allocated quantity")),
                             "uom": stock_unit(snapshot, row["item"]),
                             "status": "Late supply" if row["late_supply"] else "Shortage"})
    elif reference["workflow"] == "MM":
        for row in purchase_rows(snapshot, result):
            if row["index"] is not None and scope.contains(row["required_date"]) and number(row["outstanding_qty"], "Outstanding"):
                rows.append({"item_code": row["item"], "required_date": row["required_date"],
                             "release_date": row["release_date"], "outstanding_qty": row["outstanding_qty"],
                             "uom": row["uom"], "status": row["status"]})
    else:
        decisions = {entry["demand_id"]: entry["status"] for entry in snapshot["mts"]["items"]}
        for index, rec in enumerate(result["recommendations"]):
            if rec["action"] != "Purchase" or not scope.contains(rec["date"]):
                continue
            amount = mt_outstanding(snapshot, result, index, rec)
            if amount:
                if decisions.get(rec["demand_id"]) == "Needs Review":
                    status = "Needs Review"
                else:
                    status = "Review release date" if rec["release_date"] < reference["as_of_date"] else "Uncovered"
                rows.append({"item_code": rec["item"], "required_date": rec["date"], "release_date": rec["release_date"],
                             "outstanding_qty": str(amount), "uom": stock_unit(snapshot, rec["item"]), "status": status})
    for row in rows:
        row.update(name=reference["name"], drill_down=document_link(RUN, reference["name"]))
    return rows


def outlook_range(window, grain):
    start, end = map(iso_date, window)
    granularity = GRAINS[grain]
    cursor, periods = start, 0
    while cursor <= end:
        periods += 1
        if periods > 366:
            raise Unavailable("Choose Week or Month for a longer outlook.")
        cursor = period_bounds(cursor, granularity)[1] + timedelta(days=1)
    return start, end, granularity


def outlook_series(actual, forecast, item, unit, window, grain):
    start, end, granularity = outlook_range(window, grain)
    items = [{"item_code": item, "stock_uom": unit}]
    actual_rows = aggregate({item: actual}, items, start, end, granularity)["rows"]
    forecast_rows = aggregate({item: forecast}, items, start, end, granularity)["rows"]
    return [{"period": a["period"], "actual": a["forecast_qty"], "forecast": f["forecast_qty"],
             "period_start": a["period_start"], "period_end": a["period_end"],
             "actual_coverage": a["coverage_status"], "forecast_coverage": f["coverage_status"]}
            for a, f in zip(actual_rows, forecast_rows)]


def claim_matches(claim, native):
    items = native.get("items") or []
    if len(items) != 1:
        return False
    line = items[0]
    return (native.company == claim.company and native.material_request_type == claim.action
            and line.item_code == claim.item_code and line.warehouse == claim.warehouse
            and str(line.schedule_date) == str(claim.requirement_date)
            and number(line.stock_qty, "Request stock quantity") == number(claim.covered_qty, "Claim coverage"))


class DashboardReader:
    def __init__(self, scope, page, page_size):
        self.scope, self.page, self.page_size = scope, page, page_size
        self.user = frappe.session.user
        self.fields = {}
        self.documents = {}
        self.runs = {}
        self.candidates = set()
        self.run_shares = None

    def permitted_fields(self, doctype, parent=None):
        key = (doctype, parent)
        if key not in self.fields:
            self.fields[key] = set(get_permitted_fields(doctype, parenttype=parent, user=self.user, permission_type="read"))
        return self.fields[key]

    def readable(self, doctype, name, fields=()):
        key = (doctype, name)
        if key not in self.documents:
            if doctype in (RUN, VERSION, CLAIM, REQUEST):
                self.reserve(doctype, (name,))
            self.documents[key] = None
            try:
                if doctype == RUN:
                    if self.run_shares is None:
                        self.run_shares = self.user != "Administrator" and bool(frappe.share.get_shared(RUN, self.user, limit=1))
                    if self.run_shares:
                        return None
                document = frappe.get_doc(doctype, name)
                admit_links = self.reserve if doctype == RUN else None
                with mrp_access.scope_reference_admission.set(admit_links):
                    if frappe.has_permission(doctype, "read", doc=document, user=self.user,
                                             ignore_share_permissions=doctype in (RUN, VERSION)):
                        self.documents[key] = document
            except (frappe.DoesNotExistError, frappe.PermissionError):
                pass
        doc = self.documents[key]
        if doc and fields:
            if not set(fields).issubset(self.permitted_fields(doctype)):
                return None
            visible = doc.copy_with_fieldlevel_read_permissions()
            if visible is not doc and any(visible.get(field) != doc.get(field) for field in fields):
                return None
        return doc

    def reserve(self, doctype, names):
        new = {(doctype, name) for name in names} - self.candidates
        if len(self.candidates) + len(new) > MAX_CANDIDATES:
            raise Unavailable()
        self.candidates.update(new)

    def names(self, doctype, filters, order_by="name asc"):
        remaining = MAX_CANDIDATES - len(self.candidates)
        names = frappe.get_all(doctype, filters=filters, order_by=order_by, pluck="name",
                               limit_page_length=remaining + 1)
        self.reserve(doctype, names)
        return names

    def warehouse_allowed(self, name):
        doc = self.readable("Warehouse", name, ("company",))
        return doc is not None and doc.company == self.scope.company

    def check_scope(self):
        if self.user == "Guest" or not self.readable("Company", self.scope.company):
            raise Unavailable()
        if any(not self.warehouse_allowed(name) for name in self.scope.warehouses):
            raise Unavailable()
        if self.scope.item_code and not self.readable("Item", self.scope.item_code):
            raise Unavailable()

    def filters(self, extra=None, date_field=None):
        values = {"company": self.scope.company, **(extra or {})}
        if self.scope.window and date_field:
            values[date_field] = ["between", self.scope.window]
        return values

    def run(self, name):
        if name not in self.runs:
            doc = self.readable(RUN, name, RUN_FIELDS)
            if not doc or doc.company != self.scope.company:
                return None
            try:
                reference, snapshot, result = run_context(doc)
            except (Unavailable, ValueError, TypeError, KeyError):
                return None
            if any(not self.warehouse_allowed(wh) for wh in reference["warehouses"]):
                return None
            forecast = reference["forecast_version"]
            if forecast:
                version = self.readable(VERSION, forecast, ("company",))
                if not version or version.company != self.scope.company:
                    return None
            self.runs[name] = (reference, snapshot, result, doc)
        return self.runs[name]

    def compatible_run(self, run, effective_window=True):
        if not run:
            return False
        ref = run[0]
        return (ref["workflow"] == self.scope.workflow and tuple(ref["warehouses"]) == self.scope.warehouses
                and (not effective_window or self.scope.contains(ref["as_of_date"]))
                and (not self.scope.forecast_version or ref["forecast_version"] == self.scope.forecast_version))

    def run_choices(self, first_only=False):
        if not self.scope.workflow or not self.scope.warehouses:
            raise Unavailable("Choose a workflow and planning warehouses.")
        if first_only and self.scope.run_id:
            run = self.run(self.scope.run_id)
            if not self.compatible_run(run):
                raise Unavailable()
            return [run]
        if not frappe.has_permission(RUN, "read", user=self.user, ignore_share_permissions=True):
            raise Unavailable()
        filters = self.filters({"status": "Calculated", "is_invalid": 0}, "as_of_date")
        order = "as_of_date desc, creation desc, name desc"
        if first_only:
            # Resolve the latest compatible run without prefetching the whole
            # budget, leaving room for the run's permission-scope links.
            offset = 0
            while True:
                remaining = MAX_CANDIDATES - len(self.candidates)
                size = min(remaining, RUN_CANDIDATE_BATCH)
                names = frappe.get_all(RUN, filters=filters, order_by=order, pluck="name",
                                       limit_start=offset, limit_page_length=size or 1)
                # With no slots left this is only a probe; never open its row.
                self.reserve(RUN, names)
                for name in names:
                    run = self.run(name)
                    if self.compatible_run(run):
                        return [run]
                if len(names) < (size or 1):
                    return []
                offset += len(names)
        names = self.names(RUN, filters, order)
        return [run for name in names if self.compatible_run(run := self.run(name))]

    def overview(self):
        sections = []
        if frappe.has_permission(VERSION, "read", user=self.user, ignore_share_permissions=True):
            sections.extend(("approved_forecasts", "demand_outlook"))
            if REVIEW_ROLES.intersection(frappe.get_roles(self.user)):
                sections.append("forecast_drafts")
        if frappe.has_permission(CLAIM, "read", user=self.user):
            sections.append("claim_attention")
        if frappe.has_permission(REQUEST, "read", user=self.user):
            sections.append("native_requests")
        reference, run_state = None, "unavailable"
        if self.scope.workflow and self.scope.warehouses:
            try:
                runs = self.run_choices(first_only=True)
                reference = runs[0][0] if runs else None
                run_state = "ready" if reference else "empty"
            except Unavailable:
                pass
        return {"state": "ready", "sections": sections, "run_state": run_state, "run_reference": reference,
                "scope": self.scope.public(reference), "rows": [], "count": None}

    def forecasts(self, draft=False):
        if ((draft and not REVIEW_ROLES.intersection(frappe.get_roles(self.user)))
                or not frappe.has_permission(VERSION, "read", user=self.user, ignore_share_permissions=True)):
            raise Unavailable()
        filters = self.filters({"status": "Draft" if draft else "Approved"}, "forecast_origin" if draft else None)
        rows = []
        for name in self.names(VERSION, filters, "forecast_origin desc, name asc"):
            doc = self.readable(VERSION, name, ("company", "status", "forecast_origin", "forecast_json", "planning_horizon"))
            if not doc or doc.company != self.scope.company or doc.status != filters["status"]:
                continue
            daily = read_daily(doc.forecast_json, doc.forecast_origin, doc.planning_horizon)
            if self.scope.item_code and self.scope.item_code not in daily:
                continue
            dates = daily[self.scope.item_code] if self.scope.item_code else {day for item in daily.values() for day in item}
            matching = [day for day in dates if self.scope.contains(day)]
            if not draft and not matching:
                continue
            row = {"name": name, "status": doc.status, "forecast_origin": str(doc.forecast_origin),
                   "coverage_start": min(dates).isoformat(), "coverage_end": max(dates).isoformat(),
                   "drill_down": document_link(VERSION, name)}
            if not draft and self.scope.workflow:
                row["eligibility"] = "Verify in planning"
            rows.append(row)
        return rows

    def demand_outlook(self):
        scope = self.scope
        if not scope.forecast_version or not scope.item_code or not scope.window:
            raise Unavailable("Select an Approved Forecast, item, and date range.")
        outlook_range(scope.window, scope.grain)
        doc = self.readable(VERSION, scope.forecast_version, ("company", "status", "forecast_origin", "forecast_json",
                                                             "planning_horizon", "dataset", "provenance_json"))
        if not doc or doc.company != scope.company or doc.status != "Approved":
            raise Unavailable()
        daily = read_daily(doc.forecast_json, doc.forecast_origin, doc.planning_horizon)
        if scope.item_code not in daily:
            raise Unavailable()
        history = historical_demand.read(scope.company, [scope.item_code], scope.window[1], CERTIFIED_DATASET,
                                        "dashboard", lock=False)
        item = self.readable("Item", scope.item_code, ("stock_uom",))
        unit = history["stock_uom_by_item"][scope.item_code]
        if not item or not unit or item.stock_uom != unit:
            raise Unavailable()
        provenance = None if forecast_version.valid_legacy(doc) else forecast_version.verified_provenance(doc)
        if provenance and provenance["stock_uom_by_item"].get(scope.item_code) != unit:
            raise Unavailable()
        actual = {iso_date(row["demand_date"]): number(row["quantity"], "Historical quantity") for row in history["rows"]}
        forecast = daily[scope.item_code]
        rows = outlook_series(actual, forecast, scope.item_code, unit, scope.window, scope.grain)
        certified = (min(history["verified_through"], history["authorized_cutoff"])
                     if history["verified_through"] and history["authorized_cutoff"] else None)
        return {**page_rows(rows, self.page, self.page_size), "uom": unit, "certified_through": certified,
                "series": rows,
                "forecast_origin": str(doc.forecast_origin), "coverage_start": min(forecast).isoformat(),
                "coverage_end": max(forecast).isoformat(), "forecast_version": doc.name,
                "drill_down": document_link(VERSION, doc.name)}

    def native(self, name):
        doc = self.readable(REQUEST, name, MR_FIELDS)
        if (not doc or doc.company != self.scope.company or not doc.get("items")
                or not MR_ITEM_FIELDS.issubset(self.permitted_fields("Material Request Item", REQUEST))):
            return None
        visible_items = doc.copy_with_fieldlevel_read_permissions().get("items") or []
        items = doc.get("items")
        if len(visible_items) != len(items):
            return None
        for row, visible in zip(items, visible_items):
            if (any(visible.get(field) != row.get(field) for field in MR_ITEM_FIELDS)
                    or not self.warehouse_allowed(row.warehouse) or not self.readable("Item", row.item_code)
                    or (self.scope.warehouses and row.warehouse not in self.scope.warehouses)):
                return None
        return doc

    @staticmethod
    def native_row(doc):
        items = doc.get("items") or []
        return {"doctype": REQUEST, "name": doc.name, "status": doc.status, "docstatus": int(doc.docstatus),
                "request_type": doc.material_request_type, "date": str(doc.schedule_date),
                "uom": items[0].stock_uom if len(items) == 1 else None,
                "drill_down": document_link(REQUEST, doc.name)}

    def claim_link(self, name):
        claim = self.readable(CLAIM, name, CLAIM_FIELDS)
        if (not claim or claim.company != self.scope.company or not self.warehouse_allowed(claim.warehouse)
                or not self.readable("Item", claim.item_code)
                or (self.scope.warehouses and claim.warehouse not in self.scope.warehouses)):
            return None, None, None
        run = self.run(claim.source_run) if claim.source_run else None
        if not run:
            return None, None, None
        recommendations = run[2]["recommendations"]
        index = int(claim.recommendation_index)
        if not 0 <= index < len(recommendations):
            return claim, run[0], None
        rec = recommendations[index]
        if ((rec["item"], rec["date"], rec["action"]) != (claim.item_code, str(claim.requirement_date), claim.action)
                or (rec.get("demand_id") or "") != (claim.demand_id or "")
                or claim.warehouse not in run[0]["warehouses"]
                or claim.native_doctype != REQUEST or not claim.native_name):
            return claim, run[0], None
        native = self.native(claim.native_name)
        if not native or not claim_matches(claim, native):
            return claim, run[0], None
        return claim, run[0], native

    def claims(self, run_id=None, active_only=False):
        extra = {}
        if run_id:
            extra["source_run"] = run_id
        if active_only:
            extra["state"] = "Active"
        if self.scope.warehouses:
            extra["warehouse"] = ["in", list(self.scope.warehouses)]
        if not frappe.has_permission(CLAIM, "read", user=self.user):
            return
        for name in self.names(CLAIM, self.filters(extra, "requirement_date" if active_only else None), "requirement_date asc, name asc"):
            claim, ref, native = self.claim_link(name)
            if claim and native:
                yield claim, ref, native

    def claim_attention(self):
        if not frappe.has_permission(CLAIM, "read", user=self.user) or not frappe.has_permission(REQUEST, "read", user=self.user):
            raise Unavailable()
        today = frappe.utils.nowdate()
        rows = []
        for claim, ref, native in self.claims(active_only=True):
            if claim.state != "Active" or not self.scope.contains(claim.requirement_date):
                continue
            if int(native.docstatus) == 0 and str(claim.requirement_date) < today:
                reason = "Overdue Draft"
            elif int(native.docstatus) == 2 or native.status in ("Stopped", "Cancelled"):
                reason = "Native request requires review"
            else:
                continue
            rows.append({"name": claim.name, "item_code": claim.item_code, "warehouse": claim.warehouse,
                         "required_date": str(claim.requirement_date), "state": claim.state, "reason": reason,
                         "covered_qty": str(number(claim.covered_qty, "Claim coverage")), "uom": native.get("items")[0].stock_uom,
                         "source_run": ref["name"], "request": self.native_row(native),
                         "drill_down": document_link(CLAIM, claim.name)})
        return rows

    def review_links(self, run):
        ref, _, result, doc = run
        if "review_json" not in self.permitted_fields(RUN):
            return
        reviews = object_json(doc.review_json)
        for index, review in reviews.items():
            name = review.get("draft") if isinstance(review, dict) else None
            if not name or not index.isdecimal() or int(index) >= len(result["recommendations"]):
                continue
            rec = result["recommendations"][int(index)]
            native = self.native(name)
            if not native or len(native.get("items") or []) != 1 or native.material_request_type != rec["action"]:
                continue
            line = native.get("items")[0]
            if (line.item_code == rec["item"] and str(line.schedule_date) == rec["date"]
                    and line.warehouse in ref["warehouses"]
                    and (rec["action"] != "Purchase" or not ref["purchase_warehouse"]
                         or line.warehouse == ref["purchase_warehouse"])):
                yield native

    def native_requests(self):
        if self.scope.claim_id:
            if self.scope.run_id:
                raise Unavailable()
            claim, ref, native = self.claim_link(self.scope.claim_id)
            if not claim or not ref:
                raise Unavailable()
            extra = {"source_run": ref["name"]}
            if not native:
                return {"state": "unavailable", "count": None, "rows": [], "message": UNAVAILABLE, **extra}
            rows = {native.name: self.native_row(native)}
        else:
            if not frappe.has_permission(REQUEST, "read", user=self.user):
                raise Unavailable()
            rows, extra = {}, {}
            if self.scope.run_id:
                run = self.run(self.scope.run_id)
                # Record forms omit caller-supplied workflow inputs.
                if not run or (self.scope.workflow and not self.compatible_run(run, effective_window=False)):
                    raise Unavailable()
                for native in self.review_links(run):
                    rows[native.name] = self.native_row(native)
            elif frappe.has_permission(RUN, "read", user=self.user, ignore_share_permissions=True):
                for name in self.names(RUN, self.filters({"status": "Calculated", "is_invalid": 0})):
                    run = self.run(name)
                    if run and (not self.scope.warehouses or tuple(run[0]["warehouses"]) == self.scope.warehouses):
                        for native in self.review_links(run):
                            rows[native.name] = self.native_row(native)
            for _, _, native in self.claims(run_id=self.scope.run_id):
                rows[native.name] = self.native_row(native)
        ordered = sorted((row for row in rows.values() if self.scope.contains(row["date"])),
                         key=lambda row: (row["date"], row["name"]))
        grouped = {}
        for row in ordered:
            key = (row["request_type"], row["docstatus"], row["status"])
            grouped[key] = grouped.get(key, 0) + 1
        groups = [{"request_type": key[0], "docstatus": key[1], "status": key[2], "count": count}
                  for key, count in grouped.items()]
        return {**page_rows(ordered, self.page, self.page_size), "groups": groups, **extra}

    def view(self, section):
        self.check_scope()
        if section == "record_links" and bool(self.scope.claim_id) == bool(self.scope.run_id):
            raise Unavailable()
        if section == "overview":
            return self.overview()
        if section == "run_choices":
            return page_rows([run[0] for run in self.run_choices()], self.page, self.page_size)
        if section in ("material_shortages", "uncovered"):
            if not self.scope.run_id:
                raise Unavailable()
            run = self.run(self.scope.run_id)
            if not self.compatible_run(run, effective_window=False):
                raise Unavailable()
            ref, snapshot, result, _ = run
            rows = snapshot_rows(ref, snapshot, result, self.scope, section)
            if any(not self.readable("Item", row["item_code"], ("stock_uom",)) for row in rows):
                raise Unavailable()
            proposals = []
            if section == "uncovered" and ref["workflow"] == "MTS":
                for decision in snapshot["mts"]["items"]:
                    if not self.scope.contains(decision["required_receipt_date"]):
                        continue
                    item = decision["item"]
                    if not self.readable("Item", item, ("stock_uom",)):
                        raise Unavailable()
                    proposals.append({"item_code": item, "required_date": decision["required_receipt_date"],
                                      "quantity": str(number(decision["new_replenishment_qty"], "Proposed replenishment")),
                                      "uom": stock_unit(snapshot, item), "status": decision["status"]})
            return {**page_rows(rows, self.page, self.page_size), "run_reference": ref,
                    "replenishment_proposals": proposals}
        if section == "demand_outlook":
            return self.demand_outlook()
        if section in ("native_requests", "record_links"):
            return self.native_requests()
        rows = self.claim_attention() if section == "claim_attention" else self.forecasts(draft=section == "forecast_drafts")
        return page_rows(rows, self.page, self.page_size)
