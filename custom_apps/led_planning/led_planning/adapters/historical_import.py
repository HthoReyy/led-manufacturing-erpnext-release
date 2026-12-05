"""Authenticated maintenance entry points (one date per POST)."""
import frappe

from led_planning.services import historical_dataset as service


@frappe.whitelist(methods=["POST"])
def register(dataset_version, registration_authorization_ref):
    return service.register(dataset_version, registration_authorization_ref)


@frappe.whitelist(methods=["POST"])
def authorize_cutoff(dataset_version, requested_cutoff, cutoff_authorization_ref, expected_modified):
    return service.authorize_cutoff(dataset_version, requested_cutoff, cutoff_authorization_ref, expected_modified)


@frappe.whitelist(methods=["POST"])
def preflight(dataset_version, requested_cutoff, authorization_reference, dry_run=True):
    return service.preflight(service.authorized_dataset(dataset_version), requested_cutoff, authorization_reference)


@frappe.whitelist(methods=["POST"])
def import_day(dataset_version, demand_date, manifest_sha256, authorization_reference,
               canonical_day_payload, merkle_proof):
    return service.import_day(dataset_version, demand_date, manifest_sha256, authorization_reference,
                              frappe.parse_json(canonical_day_payload), frappe.parse_json(merkle_proof))


@frappe.whitelist(methods=["GET"])
def status(dataset_version):
    dataset = service.authorized_dataset(dataset_version)
    return {key: dataset.get(key) for key in ("authorized_cutoff", "verified_through", "import_generation")}
