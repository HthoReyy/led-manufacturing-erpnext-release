"""Serve the attested isolated demo site of Features 006-008 on the loopback address only."""
import os

from werkzeug.serving import run_simple
import frappe.app

from led_planning.tests.feature006_site_suite import SITE, SITES, admit

if __name__ == "__main__":
    admit()
    os.chdir(SITES)
    frappe.app._site = SITE
    frappe.app._sites_path = str(SITES)
    run_simple("127.0.0.1", 18506, frappe.app.application_with_statics(), threaded=True)
