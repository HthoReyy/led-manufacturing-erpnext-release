import json

import frappe
from frappe.model.document import Document

from led_planning.engine.explosion import PlanningError, run

_INTERNAL = object()


def _mts_delta_decision(snapshot, rec):
    return next((item for item in (snapshot.get("mts") or {}).get("items", [])
        if item.get("single_bucket_delta_supported") and item.get("item") == rec.get("item")
        and item.get("demand_id") == rec.get("demand_id") and rec.get("action") == "Manufacture"), None)


def _mts_delta_context(snapshot, result, rec):
    decision = next((item for item in (snapshot.get("mts") or {}).get("items", [])
        if item.get("single_bucket_delta_supported") and item.get("demand_id") == rec.get("demand_id")), None)
    if not decision:
        return None
    roots = [(i, row) for i, row in enumerate(result.get("recommendations", []))
        if row.get("demand_id") == decision["demand_id"] and row.get("item") == decision["item"]
        and row.get("action") == "Manufacture"]
    if len(roots) != 1:
        raise PlanningError("MTS root recommendation is ambiguous; review required")
    return decision, str(roots[0][0]), roots[0][1]


def _reuse_readable_draft(run, rec, review, warehouse):
    """Return an already approved, fully covering draft without creating one."""
    from decimal import Decimal
    from led_planning.services.replenishment import (
        _lock_obligation, _native_is_live, allocation_scope, base_identity,
    )

    name = review.get("draft")
    if not name:
        frappe.throw("Material Request create permission is required to create a draft.", frappe.PermissionError)
    base = base_identity(run.company, rec, warehouse)
    _lock_obligation(allocation_scope(run.company, rec["item"], warehouse))
    _lock_obligation(base)
    rows = frappe.db.sql("""SELECT name FROM `tabLED Replenishment Claim`
        WHERE base_key=%s AND native_doctype='Material Request' AND native_name=%s
        AND state='Active' ORDER BY name FOR UPDATE""", (base, name), as_dict=True)
    if len(rows) != 1:
        frappe.throw("Existing draft ownership is ambiguous; review required.")
    claim = frappe.get_doc("LED Replenishment Claim", rows[0].name, for_update=True)
    doc = frappe.get_doc("Material Request", name, for_update=True)
    doc.check_permission("read")
    if (claim.company != run.company or claim.item_code != rec["item"] or claim.warehouse != warehouse
            or claim.action != rec["action"] or str(claim.requirement_date) != str(rec["date"])
            or (claim.demand_id or "") != (rec.get("demand_id") or "")):
        frappe.throw("Existing claim does not match the approved obligation; review required.")
    if doc.docstatus != 0 or Decimal(str(claim.covered_qty)) < Decimal(str(rec["qty"])):
        frappe.throw("Existing draft no longer fully covers the recommendation; review required.")
    stock_uom = frappe.db.get_value("Item", rec["item"], "stock_uom")
    if (len(doc.items) != 1 or not stock_uom or doc.items[0].uom != stock_uom
            or doc.items[0].stock_uom != stock_uom
            or Decimal(str(doc.items[0].conversion_factor or 0)) != 1
            or Decimal(str(doc.items[0].stock_qty or 0)) != Decimal(str(doc.items[0].qty))):
        frappe.throw("Existing draft UOM or stock quantity requires review.")
    if not _native_is_live(claim):
        frappe.throw("Existing draft is no longer active; review required.")
    return {"doctype": "Material Request", "name": name, "existing": True,
            "coverage": [{"doctype": "Material Request", "name": name, "qty": claim.covered_qty}]}


class LEDMRPRun(Document):
    def _save_internal(self):
        self._internal_mutation = _INTERNAL
        try:
            self.save()
        finally:
            self._internal_mutation = None

    def validate(self):
        if getattr(self, "_internal_mutation", None) is _INTERNAL:
            return
        if self.is_new():
            if self.status not in (None, "", "Draft") or self.result_json or self.snapshot_json or self.review_json or self.is_invalid:
                frappe.throw("Calculated results can only be created by running planning.")
            return
        previous = self.get_doc_before_save()
        if previous and (self.status != previous.status or self.result_json != previous.result_json or self.snapshot_json != previous.snapshot_json or self.review_json != previous.review_json or self.is_invalid != previous.is_invalid):
            frappe.throw("Planning results cannot be edited manually.")
        if previous and previous.status == "Calculated" and (
            self.input_json != previous.input_json or self.as_of_date != previous.as_of_date
            or self.company != previous.company or self.horizon_days != previous.horizon_days or self.mode != previous.mode
        ):
            frappe.throw("Calculated snapshots cannot be edited; create a new run.")

    @frappe.whitelist()
    def execute_planning(self):
        self.check_permission("write")
        if self.is_new():
            frappe.throw("Save a draft run before calculating.")
        # Discard any client-supplied mutations before examining persisted status.
        self.reload()
        self.check_permission("write")
        if self.status != "Draft":
            frappe.throw("Save a draft run before calculating; calculated runs are immutable.")
        try:
            inputs = json.loads(self.input_json)
            if self.mode == "ERPNext":
                if inputs.get("mts"):
                    from led_planning.adapters.mts import snapshot as mts_snapshot, plan_snapshot
                    snapshot = mts_snapshot(self.company, self.as_of_date, self.horizon_days, inputs)
                    result = plan_snapshot(snapshot)
                else:
                    from led_planning.adapters.erpnext import snapshot as erp_snapshot
                    from led_planning.engine.timed import plan
                    snapshot = erp_snapshot(self.company, self.as_of_date, self.horizon_days, inputs)
                    result = plan(snapshot)
            elif self.mode == "Linked Plan":
                from led_planning.adapters.lineage import planning_snapshot
                from led_planning.engine.linked import reconcile

                snapshot = planning_snapshot(self.company, self.as_of_date, self.horizon_days, inputs)
                result = reconcile(snapshot)
            else:
                snapshot = inputs
                result = run(snapshot)
        except (ValueError, TypeError, PlanningError) as exc:
            frappe.throw(f"Invalid planning snapshot: {exc}")
        self.result_json = json.dumps(result, indent=2, sort_keys=True)
        self.snapshot_json = frappe.as_json(snapshot, indent=2)
        self.status = "Calculated"
        self._save_internal()
        return result

    def _locked_recommendation(self, recommendation_index, allow_planner=False):
        self.check_permission("write")
        allowed = ["Manufacturing Manager", "System Manager", "LED Production Manager"]
        if allow_planner:
            allowed.append("LED Production Planner")
        frappe.only_for(allowed)
        if self.is_new():
            frappe.throw("Save the planning run first.")
        # A normal reload after SELECT FOR UPDATE can still read an older
        # REPEATABLE READ snapshot. Reload the document itself with a locking read.
        self.flags.for_update = True
        try:
            self.reload()
        finally:
            self.flags.for_update = False
        self.check_permission("write")
        if self.status != "Calculated" or self.mode != "ERPNext":
            frappe.throw("Recommendations are available only for calculated ERPNext runs.")
        if self.is_invalid or (self.title or "").upper().startswith("INVALID"):
            frappe.throw("Invalid runs cannot be approved or used to create documents.")
        frappe.has_permission("Company", ptype="read", doc=self.company, throw=True)
        try:
            scope = json.loads(self.snapshot_json or "{}")
            warehouses = scope.get("warehouses")
            if not isinstance(warehouses, list) or not warehouses or any(not isinstance(w, str) or not w for w in warehouses):
                raise ValueError("missing warehouse scope")
        except (ValueError, TypeError, AttributeError):
            frappe.throw("Planning snapshot warehouse scope is invalid; review required.")
        for warehouse in warehouses:
            frappe.has_permission("Warehouse", ptype="read", doc=warehouse, throw=True)
        try:
            index = int(recommendation_index)
            recs = json.loads(self.result_json)["recommendations"]
            if index < 0 or index >= len(recs):
                raise ValueError("index out of range")
            rec = recs[index]
            reviews = json.loads(self.review_json or "{}")
            if not isinstance(reviews, dict):
                raise ValueError("invalid review data")
        except (ValueError, TypeError, KeyError, IndexError):
            frappe.throw("Invalid recommendation or review data.")
        return str(index), rec, reviews

    @frappe.whitelist()
    def mark_invalid(self, reason):
        """Administrative evidence quarantine; does not alter calculation JSON."""
        frappe.only_for("System Manager")
        self.check_permission("write")
        if not reason or not str(reason).strip(): frappe.throw("Invalidation reason is required.")
        self.is_invalid = 1
        reviews = json.loads(self.review_json or "{}")
        reviews["_invalidation"] = {"reason": str(reason), "user": frappe.session.user, "at": frappe.utils.now()}
        self.review_json = frappe.as_json(reviews, indent=2)
        self._save_internal()
        return {"name": self.name, "invalid": True, "reason": reason}

    @frappe.whitelist()
    def review_recommendation(self, recommendation_index, decision):
        if decision not in ("Approved", "Rejected", "Pending"):
            frappe.throw("Invalid review decision.")
        key, rec, reviews = self._locked_recommendation(recommendation_index)
        review = reviews.get(key, {"history": []})
        if review.get("draft"):
            frappe.throw("A recommendation with a linked draft cannot be changed.")
        if decision == "Approved":
            try:
                context = _mts_delta_context(json.loads(self.snapshot_json), json.loads(self.result_json), rec)
                if context:
                    from led_planning.services.mts_delta import validate_approval
                    mts_decision, root_key, root_rec = context
                    root_draft = reviews.get(root_key, {}).get("draft")
                    validate_approval(self, root_rec, mts_decision["warehouse"], mts_decision, root_draft)
            except PlanningError as exc:
                frappe.throw(str(exc))
        review["status"] = decision
        review["history"].append({"decision": decision, "user": frappe.session.user, "at": frappe.utils.now()})
        reviews[key] = review
        self.review_json = frappe.as_json(reviews, indent=2)
        self._save_internal()
        return {"index": key, "status": decision, "item": rec["item"]}

    @frappe.whitelist()
    def reconcile_mts_allocations(self, recommendation_index, warehouse):
        """Reconcile only the submitted source owned by this MTS recommendation."""
        key, rec, reviews = self._locked_recommendation(recommendation_index)
        decision = _mts_delta_decision(json.loads(self.snapshot_json), rec)
        if not decision or warehouse != decision.get("warehouse"):
            frappe.throw("This recommendation has no supported MTS source in that warehouse.")
        sources = [row for row in decision["input"]["draft_claims"] if row.get("kind") == "submitted_request"]
        if len(sources) != 1:
            frappe.throw("Submitted source ownership is ambiguous; review required.")
        from led_planning.services.mts_allocation import reconcile_source_allocations
        try:
            return reconcile_source_allocations(sources[0]["source"], company=self.company,
                item=rec["item"], warehouse=warehouse, demand_id=rec["demand_id"],
                requirement_date=rec["date"])
        except PlanningError as exc:
            frappe.throw(str(exc))

    @frappe.whitelist()
    def create_recommendation_draft(self, recommendation_index, warehouse):
        key, rec, reviews = self._locked_recommendation(recommendation_index, allow_planner=True)
        review = reviews.get(key, {})
        if review.get("status") != "Approved":
            frappe.throw("Approve the recommendation before creating a draft.")
        # Always re-evaluate durable coverage: a linked draft may have been
        # cancelled, amended, deleted, or edited after this run's review.
        snapshot = json.loads(self.snapshot_json)
        if warehouse not in snapshot.get("warehouses", []):
            frappe.throw("Choose a warehouse included in the planning snapshot.")
        frappe.has_permission("Company", ptype="read", doc=self.company, throw=True)
        frappe.has_permission("Warehouse", ptype="read", doc=warehouse, throw=True)
        frappe.has_permission("Item", ptype="read", doc=rec["item"], throw=True)
        wh = frappe.db.get_value("Warehouse", warehouse, ["company", "is_group", "disabled"], as_dict=True)
        if not wh or wh.company != self.company or wh.is_group or wh.disabled:
            frappe.throw("Warehouse must be an enabled leaf of the run company.")
        if rec.get("action") not in ("Purchase", "Manufacture"):
            frappe.throw("Unsupported recommendation action.")
        qty = float(rec["qty"])
        if qty <= 0:
            frappe.throw("Recommendation quantity must be positive.")
        delta_decision = _mts_delta_decision(snapshot, rec)
        try:
            context = _mts_delta_context(snapshot, json.loads(self.result_json), rec)
            if context and not delta_decision:
                from led_planning.services.mts_delta import validate_approval
                mts_decision, root_key, root_rec = context
                root_draft = reviews.get(root_key, {}).get("draft")
                validate_approval(self, root_rec, mts_decision["warehouse"], mts_decision, root_draft)
        except PlanningError as exc:
            frappe.throw(str(exc))
        if not frappe.has_permission("Material Request", ptype="create"):
            if delta_decision:
                frappe.throw("Submitted-source delta requires Material Request create permission and lifecycle revalidation.", frappe.PermissionError)
            return _reuse_readable_draft(self, rec, review, warehouse)
        if delta_decision:
            from led_planning.services.mts_delta import create_draft as create_mts_delta
            try:
                return create_mts_delta(self, rec, key, reviews, warehouse, delta_decision)
            except PlanningError as exc:
                frappe.throw(str(exc))
        from led_planning.services.replenishment import claim_existing_or_create
        claim, additional, existing, live_claims = claim_existing_or_create(self, rec, key, warehouse)
        coverage = [{"doctype": item.native_doctype, "name": item.native_name, "qty": item.covered_qty} for item in live_claims]
        if claim.native_name:
            review["draft"] = claim.native_name
            review.setdefault("history", []).append({"decision": "Existing durable draft reused", "user": frappe.session.user,
                                                       "at": frappe.utils.now(), "doctype": claim.native_doctype, "name": claim.native_name})
            reviews[key] = review; self.review_json = frappe.as_json(reviews, indent=2); self._save_internal()
            return {"doctype": claim.native_doctype, "name": claim.native_name, "existing": True, "coverage": coverage}
        if additional <= 0:
            frappe.throw("Existing live draft already covers this replenishment obligation.")
        mr = frappe.get_doc({"doctype": "Material Request", "company": self.company,
                             "material_request_type": rec["action"], "schedule_date": rec["date"],
                             "items": [{"item_code": rec["item"], "qty": float(additional),
                                        "warehouse": warehouse, "schedule_date": rec["date"]}]})
        mr.insert()
        claim.db_set({"native_doctype": "Material Request", "native_name": mr.name})
        review["draft"] = mr.name
        review["history"].append({"decision": "Draft created", "user": frappe.session.user,
                                  "at": frappe.utils.now(), "doctype": "Material Request", "name": mr.name})
        reviews[key] = review
        self.review_json = frappe.as_json(reviews, indent=2)
        self._save_internal()
        coverage.append({"doctype": "Material Request", "name": mr.name, "qty": float(additional)})
        return {"doctype": "Material Request", "name": mr.name, "existing": existing, "additional_qty": float(additional), "coverage": coverage}
