"""Serve the attested isolated site of the 001-009 journey on the loopback address only. Its Feature 003 release must be off at the start."""
import os

from werkzeug.serving import run_simple
import frappe.app

from led_planning.tests import integrated_009_site as site

if __name__ == "__main__":
    site.f.admit()
    site.s.admit()
    os.chdir(site.s.SITES)
    frappe.app._site = site.s.SITE
    frappe.app._sites_path = str(site.s.SITES)
    run_simple("127.0.0.1", site.PORT, frappe.app.application_with_statics(), threaded=True)
