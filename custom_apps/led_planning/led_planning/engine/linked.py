"""Owner-aware reconciliation for a deliberately narrow linked-plan shape.

Ambiguous or progressed structures fail closed; no ERPNext dependency.
"""
from datetime import date, timedelta
from decimal import Decimal

from led_planning.engine.explosion import PlanningError, number
from led_planning.engine.execution import replenishment_obligation, reconcile_wo_movements

ZERO = Decimal(0)


def _qty(value):
    return number(value or 0, "quantity")


def reconcile(snapshot):
    graph, boms = snapshot["graph"], snapshot["boms"]
    plan = graph["plan"]
    if plan["docstatus"] != 1 or plan["status"] in ("Closed", "Cancelled"):
        raise PlanningError("Linked plan must be submitted and open")
    roots = graph["demand_rows"]
    if len(roots) != 1:
        raise PlanningError("Linked planning supports exactly one plan demand row")
    root = roots[0]
    as_of = date.fromisoformat(snapshot["as_of_date"])
    horizon = int(snapshot["horizon_days"])
    if not 1 <= horizon <= 3660:
        raise PlanningError("Horizon must be between 1 and 3660 days")
    planned, produced = _qty(root.get("planned_qty")), _qty(root.get("produced_qty"))
    if produced > planned:
        raise PlanningError("Plan produced quantity exceeds planned quantity")
    work_orders = graph["work_orders"]
    active = [w for w in work_orders if w["docstatus"] == 1 and w["status"] not in ("Cancelled", "Closed", "Stopped", "Completed")]
    fg_orders = [w for w in work_orders if w.get("production_plan_item") == root["name"] and w["docstatus"] == 1]
    if sum((_qty(w.get("produced_qty")) for w in fg_orders), ZERO) != produced:
        raise PlanningError("Plan and finished-good Work Order completed quantities disagree")
    if any(w.get("production_plan_item") == root["name"] for w in active):
        raise PlanningError("Active finished-good Work Order reconciliation is not yet supported")
    if any(_qty(w.get("process_loss_qty")) or w.get("skip_transfer") for w in active):
        raise PlanningError("Active Work Order process loss or skip-transfer is not yet supported")
    for w in active:
        if _qty(w.get("produced_qty")):
            raise PlanningError("Partial subassembly output requires finished-goods Stock Entry reconciliation")
        entries = [entry for entry in graph.get("stock_entries", []) if entry.get("work_order") == w["name"] and entry.get("docstatus") == 1]
        progressed = any(_qty(row.get("transferred_qty")) or _qty(row.get("consumed_qty")) for row in w["required_items"])
        if entries or progressed:
            if "stock_ledger_entries" not in graph:
                raise PlanningError(f"Work Order {w['name']}: Needs Review; Stock Ledger Entry evidence is missing")
            try:
                reconcile_wo_movements(w, entries, graph["stock_ledger_entries"])
            except ValueError as exc:
                raise PlanningError(f"Work Order {w['name']}: Needs Review; {exc}") from None
        for r in w["required_items"]:
            try:
                replenishment_obligation(r)
            except ValueError as exc:
                raise PlanningError(f"Work Order {w['name']}: {exc}") from None
    remaining = planned - produced
    if plan["status"] == "Completed" and remaining:
        raise PlanningError("Completed plan has an outstanding quantity")
    if not remaining:
        return {"requirements": [], "shortages": [], "recommendations": [], "exceptions": [],
                "summary": {"plan": plan["name"], "planned_qty": str(planned), "completed_qty": str(produced), "remaining_qty": "0"},
                "assumptions": ["Plan completion uses Production Plan Item produced_qty and matching submitted finished-good Work Orders"]}
    if not root.get("planned_start_date"):
        raise PlanningError("Plan row has no planned start date")
    due = date.fromisoformat(str(root["planned_start_date"])[:10])
    if due > as_of + timedelta(days=horizon):
        raise PlanningError("Plan demand is outside the planning horizon")
    bom = boms.get(root["item_code"])
    if not bom or bom.get("name") != root.get("bom_no"):
        raise PlanningError("Plan's selected finished-good BOM does not match snapshot")
    subs = graph["subassemblies"]
    by_sub = {}
    for sub in subs:
        if sub.get("production_plan_item") not in (None, "", root["name"]) or sub.get("parent_item_code") != root["item_code"]:
            raise PlanningError("Subassembly cannot be unambiguously assigned to the plan row")
        item = sub["production_item"]
        if item in by_sub or sub.get("type_of_manufacturing") != "In House":
            raise PlanningError("Duplicate or non-in-house subassembly requires manual reconciliation")
        by_sub[item] = sub
    material_rows = {r["name"]: r for r in graph["material_plan_rows"]}
    material_keys = set()
    for mr in material_rows.values():
        subid = mr.get("sub_assembly_item_reference")
        sub = next((s for s in subs if s["name"] == subid), None) if subid else None
        if (subid and (not sub or mr.get("from_bom") != sub.get("bom_no"))) or (not subid and mr.get("from_bom") != root.get("bom_no")):
            raise PlanningError("Material-plan row cannot be assigned to its exact BOM branch")
        key = (subid or root["name"], mr["item_code"])
        if key in material_keys:
            raise PlanningError("Duplicate material-plan rows require row-level reconciliation")
        material_keys.add(key)
    wo_items = {r["name"]: (w, r) for w in active for r in w["required_items"]}
    active_by_sub = {}
    for w in active:
        subid = w.get("production_plan_sub_assembly_item")
        if not subid or subid in active_by_sub or subid not in {s["name"] for s in subs}:
            raise PlanningError("Active Work Order lacks a unique plan subassembly row")
        active_by_sub[subid] = w
    # Compute physical availability from all active claims, not only this plan.
    claims = {}
    if len({s["name"] for s in snapshot["active_reservations"]}) != len(snapshot["active_reservations"]):
        raise PlanningError("Duplicate Stock Reservation Entry in snapshot")
    for s in snapshot["active_reservations"]:
        balance = max(ZERO, _qty(s.get("reserved_qty")) - _qty(s.get("delivered_qty")) - _qty(s.get("transferred_qty")) - _qty(s.get("consumed_qty")))
        key = (s["item_code"], s["warehouse"])
        claims[key] = claims.get(key, ZERO) + balance
    bins = {(b["item_code"], b["warehouse"]): _qty(b.get("actual_qty")) for b in snapshot["bins"]}
    if any(qty > bins.get(key, ZERO) for key, qty in claims.items()):
        raise PlanningError("Active reservations exceed physical stock in a selected warehouse")
    free = {}
    stock_warnings = []
    for b in snapshot["bins"]:
        key = (b["item_code"], b["warehouse"])
        free_qty = bins[key] - claims.get(key, ZERO)
        legacy = sum((_qty(b.get(field)) for field in ("reserved_qty", "reserved_qty_for_production", "reserved_qty_for_production_plan", "reserved_qty_for_sub_contract")), ZERO)
        if free_qty and legacy:
            stock_warnings.append({"item": key[0], "reason": f"Free stock in {key[1]} excluded because legacy Bin commitments may overlap SRE claims"})
            free_qty = ZERO
        free[key[0]] = free.get(key[0], ZERO) + free_qty
    settings = {r["name"]: r for r in snapshot["item_settings"]}
    for item in free:
        free[item] = max(ZERO, free[item] - _qty(settings.get(item, {}).get("safety_stock")))
    owned, reservation_warnings = [], []
    for s in snapshot["active_reservations"]:
        detail, branch = s.get("voucher_detail_no"), None
        if s["voucher_type"] == "Production Plan" and s["voucher_no"] == plan["name"]:
            sub = next((x for x in subs if x["name"] == detail and x["production_item"] == s["item_code"]), None)
            mr = material_rows.get(detail)
            if sub and (not sub.get("fg_warehouse") or sub["fg_warehouse"] == s["warehouse"]):
                branch = sub["name"]
            elif mr and mr["item_code"] == s["item_code"] and (not mr.get("warehouse") or mr["warehouse"] == s["warehouse"]):
                branch = mr.get("sub_assembly_item_reference") or root["name"]
        elif s["voucher_type"] == "Work Order" and detail in wo_items:
            wo, wr = wo_items[detail]
            if s["voucher_no"] == wo["name"] and wr["item_code"] == s["item_code"] and (not wr.get("source_warehouse") or wr["source_warehouse"] == s["warehouse"]):
                branch = wo.get("production_plan_sub_assembly_item")
        if branch:
            balance = max(ZERO, _qty(s.get("reserved_qty")) - _qty(s.get("delivered_qty")) - _qty(s.get("transferred_qty")) - _qty(s.get("consumed_qty")))
            owned.append({"item": s["item_code"], "branch": branch, "remaining": balance, "source": s["name"], "warehouse": s["warehouse"]})
        elif (s["voucher_type"] == "Production Plan" and s["voucher_no"] == plan["name"]) or (s["voucher_type"] == "Work Order" and s["voucher_no"] in {w["name"] for w in work_orders}):
            reservation_warnings.append({"item": s["item_code"], "reason": f"Reservation {s['name']} has no supported active owner row and was excluded"})
    # Pending PO rows can only cover the exact material-plan row they reference.
    mr_map = {r["name"]: r for r in graph["material_request_rows"]}
    mr_docs = {r["name"]: r for r in graph["material_requests"]}
    po_docs = {r["name"]: r for r in graph["purchase_orders"]}
    po_lots = []
    if len({r["name"] for r in graph["purchase_order_rows"]}) != len(graph["purchase_order_rows"]):
        raise PlanningError("Duplicate Purchase Order Item in snapshot")
    for row in graph["purchase_order_rows"]:
        po, mr = po_docs.get(row["parent"]), mr_map.get(row.get("material_request_item"))
        mr_doc = mr_docs.get(mr["parent"]) if mr else None
        if not po or po["docstatus"] != 1 or po["status"] in ("Closed", "Cancelled", "On Hold", "Completed"):
            continue
        pending = max(ZERO, _qty(row.get("qty")) - _qty(row.get("received_qty"))) * _qty(row.get("conversion_factor") or 1)
        if not pending:
            continue
        if not mr_doc or mr_doc["docstatus"] != 1 or mr_doc["status"] in ("Closed", "Stopped", "Cancelled"):
            raise PlanningError(f"Pending Purchase Order row {row['name']} has no supported open Material Request lineage")
        if row.get("warehouse") not in snapshot["warehouses"] or row["item_code"] != mr["item_code"]:
            raise PlanningError(f"Pending Purchase Order row {row['name']} has unsupported warehouse or item lineage")
        mrplan = material_rows.get(mr.get("material_request_plan_item"))
        if not mrplan or mrplan["item_code"] != row["item_code"]:
            raise PlanningError(f"Pending Purchase Order row {row['name']} has no matching plan material row")
        if pending and row.get("schedule_date"):
            po_lots.append({"item": row["item_code"], "branch": mrplan.get("sub_assembly_item_reference") or root["name"],
                            "remaining": pending, "date": date.fromisoformat(str(row["schedule_date"])[:10]),
                            "source": f"Purchase Order:{row['parent']}:{row['name']}"})
        elif pending:
            raise PlanningError(f"Pending Purchase Order row {row['name']} has no schedule date")
    rows, recs, exceptions = [], [], stock_warnings + reservation_warnings
    # A draft FG Work Order may name a source warehouse that does not contain
    # its plan-owned subassemblies; do not imply those reservations are ready.
    for draft in work_orders:
        if draft["docstatus"] != 0 or draft.get("production_plan_item") != root["name"]:
            continue
        for req in draft["required_items"]:
            sub = by_sub.get(req["item_code"])
            reserved_wh = {s["warehouse"] for s in owned if sub and s["branch"] == sub["name"] and s["item"] == req["item_code"] and s["remaining"]}
            if reserved_wh and req.get("source_warehouse") not in reserved_wh:
                exceptions.append({"item": req["item_code"], "reason": f"Draft Work Order {draft['name']} source warehouse differs from the plan reservation; review transfer/source setup"})

    def allocation(item, qty, branch, required):
        left, allocations = qty, []
        for lot in owned:
            if lot["item"] == item and lot["branch"] == branch and left:
                take = min(left, lot["remaining"])
                if take:
                    lot["remaining"] -= take
                    left -= take
                    allocations.append({"source": "Stock Reservation Entry:" + lot["source"], "warehouse": lot["warehouse"], "qty": str(take)})
        take = min(left, free.get(item, ZERO))
        if take:
            free[item] -= take
            left -= take
            allocations.append({"source": "Free stock", "qty": str(take)})
        for lot in po_lots:
            if lot["item"] == item and lot["branch"] == branch and as_of <= lot["date"] <= max(required, as_of) and left:
                take = min(left, lot["remaining"])
                lot["remaining"] -= take
                left -= take
                if take:
                    allocations.append({"source": lot["source"], "qty": str(take), "date": lot["date"].isoformat()})
        return left, allocations

    def add(item, qty, branch, parent, required, kind, wo=None, execution=None):
        left, alloc = (qty, []) if parent is None else allocation(item, qty, branch, required)
        lead = _qty(settings.get(item, {}).get("lead_time_days"))
        if lead != lead.to_integral_value():
            raise PlanningError(f"Item {item} lead time must be a whole number of days")
        release = required if parent is None else required - timedelta(days=int(lead))
        row_id = str(len(rows) + 1)
        late_wo = False
        if wo:
            outstanding = _qty(wo["qty"]) - _qty(wo.get("produced_qty"))
            if outstanding != left:
                raise PlanningError(f"Work Order {wo['name']} quantity differs from the uncovered subassembly demand")
            eta = date.fromisoformat(str(wo["planned_end_date"])[:10]) if wo.get("planned_end_date") else None
            late_wo = not eta or eta > max(required, as_of) or eta < as_of
            if not late_wo:
                alloc.append({"source": "Work Order:" + wo["name"], "date": eta.isoformat(), "qty": str(left)})
                left = ZERO
        row = {"id": row_id, "parent_id": parent, "demand_id": "Production Plan:" + plan["name"] + ":" + root["name"],
               "item": item, "date": required.isoformat(), "gross_qty": str(qty), "allocated_qty": str(qty-left),
               "net_qty": str(left), "allocations": alloc, "bom": (boms.get(item) or {}).get("name"),
               "priority": 0, "release_date": release.isoformat(), "late_release": release < as_of,
               "past_due": required < as_of, "late_supply": [], "owner_branch": branch, "work_order": wo["name"] if wo else None,
               "execution": execution}
        rows.append(row)
        if left:
            drafts = [w for w in work_orders if w["docstatus"] == 0 and
                      ((parent is None and w.get("production_plan_item") == root["name"]) or
                       (branch != root["name"] and w.get("production_plan_sub_assembly_item") == branch))]
            if kind == "Manufacture" and len(drafts) > 1:
                raise PlanningError("Multiple draft Work Orders for one branch require manual reconciliation")
            draft = drafts[0] if drafts else None
            action = "Review late Work Order" if late_wo else "Review existing draft" if draft and kind == "Manufacture" else kind
            unaddressed = left
            if kind == "Purchase":
                for lot in po_lots:
                    if lot["item"] == item and lot["branch"] == branch and lot["remaining"] and (lot["date"] < as_of or lot["date"] > max(required, as_of)) and unaddressed:
                        review_qty = min(unaddressed, lot["remaining"])
                        lot["remaining"] -= review_qty
                        unaddressed -= review_qty
                        recs.append({"item": item, "action": "Review late Purchase Order", "qty": str(review_qty),
                                     "date": required.isoformat(), "release_date": release.isoformat(),
                                     "demand_id": row["demand_id"], "priority": 0, "requirement_ids": [row_id],
                                     "reason": "Linked incoming supply is overdue or arrives after the requirement", "source_purchase_order": lot["source"]})
            if unaddressed:
                recs.append({"item": item, "action": action, "qty": str(unaddressed), "date": required.isoformat(),
                             "release_date": release.isoformat(), "demand_id": row["demand_id"], "priority": 0,
                             "requirement_ids": [row_id], "reason": "Late linked Work Order" if late_wo else "Existing draft Work Order" if draft and kind == "Manufacture" else "Uncovered requirement",
                             "source_work_order": wo["name"] if wo else draft["name"] if draft else None})
        return row_id, left

    root_id, _ = add(root["item_code"], remaining, root["name"], None, due, "Manufacture")
    seen_items = set()
    for line in bom["components"]:
        item = line["item"]
        if item in seen_items:
            raise PlanningError("Repeated direct BOM components require row-level allocation")
        seen_items.add(item)
        gross = remaining * _qty(line["stock_qty"]) / _qty(bom["output_qty"])
        sub = by_sub.get(item)
        if boms[item] is not None:
            if not sub or sub.get("bom_no") != boms[item].get("name"):
                raise PlanningError("Manufactured component lacks an unambiguous selected plan subassembly BOM")
            wo = active_by_sub.get(sub["name"])
            sid, shortage = add(item, gross, sub["name"], root_id, due, "Manufacture", wo)
            qty_to_make = _qty(wo["qty"]) if wo else shortage
            sub_bom = boms[item]
            lead = _qty(settings.get(item, {}).get("lead_time_days"))
            child_due = date.fromisoformat(str(wo["planned_start_date"])[:10]) if wo and wo.get("planned_start_date") else due - timedelta(days=int(lead))
            if qty_to_make:
                for component in sub_bom["components"]:
                    if boms[component["item"]] is not None:
                        raise PlanningError("Linked planning supports three-level BOMs only")
                    required_qty = qty_to_make * _qty(component["stock_qty"]) / _qty(sub_bom["output_qty"])
                    if wo:
                        matches = [r for r in wo["required_items"] if r["item_code"] == component["item"]]
                        if len(matches) != 1 or _qty(matches[0]["required_qty"]) != required_qty:
                            raise PlanningError("Work Order required items do not match its selected BOM")
                    execution = None
                    if wo:
                        execution_row = matches[0]
                        obligation = replenishment_obligation(execution_row)
                        execution = {"required_qty": str(_qty(execution_row["required_qty"])),
                                     "transferred_qty": str(_qty(execution_row.get("transferred_qty"))),
                                     "consumed_qty": str(_qty(execution_row.get("consumed_qty"))),
                                     "wip_or_consumed_coverage": str(_qty(execution_row["required_qty"]) - obligation)}
                        required_qty = obligation
                    add(component["item"], required_qty, sub["name"], sid, child_due, "Purchase", execution=execution)
        else:
            add(item, gross, root["name"], root_id, due, "Purchase")
    return {"requirements": rows, "shortages": [r for r in rows if Decimal(r["net_qty"]) > 0],
            "recommendations": recs, "exceptions": exceptions,
            "summary": {"plan": plan["name"], "source_row": root["name"], "planned_qty": str(planned),
                        "completed_qty": str(produced), "remaining_qty": str(remaining)},
            "assumptions": ["Single finished-good plan row; explicit owner and child-row links", "Due date is Production Plan Item planned start date", "Draft work orders are review items, not committed supply", "For active subassembly WO with zero output, transferred/consumed material reduces only its own replenishment obligation", "Active finished-good WO, partial subassembly output, return/reversal, process loss and skip-transfer remain explicit review cases"]}
