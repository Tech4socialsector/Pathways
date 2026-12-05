# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""The dashboard gets its own permission (Read on Pathways Dashboard).

Until now exactly the roles that could read every Application saw it. The
shipped DocType grants the default ones. On a site whose Application
permissions were customised on the Roles & Permissions screen, copy that
role list to Pathways Dashboard so nobody gains or loses the dashboard.
Runs only while Pathways Dashboard is uncustomised, so it never undoes a
change made on the screen; safe to run twice."""

import frappe

from pathways.permissions import SCOPED_ROLES

DOCTYPE = "Pathways Dashboard"
ALWAYS = {"System Manager", "Administrator"}


def execute():
	if not frappe.db.exists("DocType", DOCTYPE):
		return
	if frappe.db.exists("Custom DocPerm", {"parent": DOCTYPE}):
		return  # already managed on the Roles & Permissions screen
	if not frappe.db.exists("Custom DocPerm", {"parent": "Application"}):
		return  # shipped permissions on both: they already match

	roles = {
		row.role
		for row in frappe.get_all(
			"Custom DocPerm",
			filters={"parent": "Application", "read": 1, "permlevel": 0, "if_owner": 0},
			fields=["role"],
		)
		if row.role not in SCOPED_ROLES and frappe.db.exists("Role", row.role)
	} | ALWAYS

	from frappe.permissions import setup_custom_perms

	setup_custom_perms(DOCTYPE)
	have = set()
	for row in frappe.get_all("Custom DocPerm", filters={"parent": DOCTYPE}, fields=["name", "role"]):
		if row.role in roles:
			have.add(row.role)
		else:
			frappe.delete_doc("Custom DocPerm", row.name, ignore_permissions=True)
	for role in sorted(roles - have):
		if role == "Administrator":
			continue  # holds every permission anyway
		frappe.get_doc(
			{
				"doctype": "Custom DocPerm", "parent": DOCTYPE, "parenttype": "DocType", "parentfield": "permissions",
				"role": role, "permlevel": 0, "read": 1,
			}
		).insert(ignore_permissions=True)
	frappe.clear_cache(doctype=DOCTYPE)
