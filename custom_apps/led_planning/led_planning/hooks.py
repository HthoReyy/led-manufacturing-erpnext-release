app_name = "led_planning"
app_title = "LED Planning"
app_publisher = "LED Manufacturing"
app_description = "Auditable LED manufacturing planning"
app_email = ""
app_license = "MIT"
required_apps = ["erpnext"]
app_include_css = ["led_planning.bundle.css"]

has_permission = {"LED MRP Run": "led_planning.services.mrp_access.has_permission"}
permission_query_conditions = {"LED MRP Run": "led_planning.services.mrp_access.query_conditions"}

# Keep planning assignments from surviving cancellation of their native source.
doc_events = {
    "Material Request": {"on_cancel": "led_planning.services.mts_allocation.release_cancelled_request"},
}
