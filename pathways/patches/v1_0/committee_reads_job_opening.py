# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Shortlisting and Selection Committee members may read Job Opening.

Their emails send them to the job page (/pathways/jobs/<job>) and the ad,
but without a role-level Read on Job Opening Frappe refused the page before
the scoping hooks (pathways.permissions.has_job_opening_permission and the
query conditions, which limit them to their own committees' jobs) ran, so
they saw a blank page. The shipped DocType JSON now grants it; a site whose
Job Opening permissions were customised on Roles & Permissions gets it here,
keeping every other change. Safe to run twice."""

import frappe

DOCTYPE = "Job Opening"
ROLES = ("Pathways Shortlisting Committee Member", "Pathways Selection Committee Member")


def execute():
	if not frappe.db.exists("Custom DocPerm", {"parent": DOCTYPE}):
		return  # the shipped permissions apply
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			continue
		name = frappe.db.get_value("Custom DocPerm", {"parent": DOCTYPE, "role": role, "permlevel": 0, "if_owner": 0}, "name")
		if name:
			frappe.db.set_value("Custom DocPerm", name, {"read": 1, "print": 1})
		else:
			frappe.get_doc(
				{
					"doctype": "Custom DocPerm", "parent": DOCTYPE, "parenttype": "DocType", "parentfield": "permissions",
					"role": role, "permlevel": 0, "read": 1, "print": 1,
				}
			).insert(ignore_permissions=True)
	frappe.clear_cache(doctype=DOCTYPE)
