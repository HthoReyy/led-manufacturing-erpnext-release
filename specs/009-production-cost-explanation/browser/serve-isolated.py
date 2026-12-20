"""Serve the attested isolated demo site of Feature 009 on the loopback address only."""
import os

from werkzeug.serving import run_simple
import frappe.app

from led_planning.tests.feature009_site_suite import admit, s

if __name__ == "__main__":
    admit()
    os.chdir(s.SITES)
    frappe.app._site = s.SITE
    frappe.app._sites_path = str(s.SITES)
    run_simple("127.0.0.1", 18509, frappe.app.application_with_statics(), threaded=True)
