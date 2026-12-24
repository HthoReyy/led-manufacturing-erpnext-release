"""Serve the already-provisioned and attested disposable Feature 004 site."""
import os

from werkzeug.serving import run_simple
import frappe.app

from led_planning.tests.feature004_site_suite import SITE, SITES, assert_isolation

if __name__ == "__main__":
    assert_isolation()
    os.chdir(SITES)
    frappe.app._site = SITE
    frappe.app._sites_path = str(SITES)
    run_simple("127.0.0.1", 18404, frappe.app.application_with_statics(), threaded=True)
