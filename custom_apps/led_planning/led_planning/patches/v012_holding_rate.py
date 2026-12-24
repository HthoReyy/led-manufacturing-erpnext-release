"""Plans made before Feature 012 get the holding cost of a new plan, so that a new calculation of an old draft limits early lots and price
breaks as a new plan does. Stored numbers do not change.

A new site marks this patch as done without running it.
"""
import frappe


def execute():
    frappe.db.sql("update `tabLED Plan` set holding_rate = 20 where ifnull(holding_rate, 0) = 0")
