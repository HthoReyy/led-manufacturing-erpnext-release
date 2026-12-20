app_name = "led_planning"
app_title = "LED Planning"
app_publisher = "LED Manufacturing"
app_description = "Auditable LED manufacturing planning"
app_email = ""
app_license = "MIT"
required_apps = ["erpnext"]
app_include_css = ["led_planning.bundle.css"]
doctype_js = {"Production Plan": "public/js/production_plan.js", "Work Order": "public/js/work_order.js"}

# Bootstrap navigation roles and the service-only import role before DocPerm sync.
before_install = "led_planning.patches.feature01.bootstrap_roles"
before_migrate = "led_planning.patches.feature01.bootstrap_roles"
# Fresh installs mark patches completed instead of executing them.
after_sync = "led_planning.patches.feature01.execute"

has_permission = {"LED MRP Run": "led_planning.services.mrp_access.has_permission"}
permission_query_conditions = {"LED MRP Run": "led_planning.services.mrp_access.query_conditions"}

# Keep planning assignments from surviving cancellation of their native source.
doc_events = {
    "Material Request": {"on_cancel": "led_planning.services.mts_allocation.release_cancelled_request"},
}

# Keep data-bearing native routes within the same source authorization boundary.
_feature01 = {
    "LED Historical Demand Dataset": "dataset_query",
    "LED Historical Day Evidence": "evidence_query",
    "LED Forecast Evaluation": "evaluation_query",
    "LED Forecast Version": "version_query",
}
_access = "led_planning.services.feature01_access."
has_permission.update({doctype: _access + "has_permission" for doctype in _feature01})
permission_query_conditions.update({doctype: _access + query for doctype, query in _feature01.items()})
doc_events.update({
    doctype: {event: _access + "prohibit_document_transition"
              for event in ("before_submit", "before_cancel", "before_discard", "before_update_after_submit")}
    for doctype in _feature01
})
doc_events["DocShare"] = {"before_insert": _access + "prohibit_share", "before_validate": _access + "prohibit_share"}
doc_events["Sales Order"] = {"before_insert": _access + "marker_guard", "before_validate": _access + "marker_guard",
                            "before_update_after_submit": _access + "marker_guard"}

# Operational authority is service-owned and complete source scoped.
has_permission["LED Operational Release"] = "led_planning.services.release_control.has_permission"
permission_query_conditions["LED Operational Release"] = "led_planning.services.release_control.query_conditions"

# Purchasing decisions are service-owned; supplier conditions belong to one Company.
_procurement = "led_planning.services.procurement_proposal."
has_permission["LED Procurement Proposal"] = _procurement + "has_permission"
permission_query_conditions["LED Procurement Proposal"] = _procurement + "query_conditions"
_supplier_rule = "led_planning.led_planning.doctype.led_supplier_order_rule.led_supplier_order_rule."
has_permission["LED Supplier Order Rule"] = _supplier_rule + "has_permission"
has_permission["File"] = _supplier_rule + "evidence_file_permission"
extend_doctype_class = {"File": [_supplier_rule + "SupplierRuleEvidenceFile"]}
doc_events["File"] = {"validate": _supplier_rule + "validate_evidence_file"}
for _event in ("before_insert", "before_validate"):
    doc_events["DocShare"][_event] = [_access + "prohibit_share", _supplier_rule + "prohibit_evidence_share"]

# Production decisions: both records are written only by their service and change no native document.
for _doctype, _module in (("LED Production Replan", "production_replan"), ("LED Production Exception", "production_exceptions")):
    has_permission[_doctype] = f"led_planning.services.{_module}.has_permission"
    permission_query_conditions[_doctype] = f"led_planning.services.{_module}.query_conditions"

# The analytical standard cost: written only by its service, read within Company and BOM scope.
has_permission["LED Standard Cost Baseline"] = "led_planning.services.cost_baseline.has_permission"
