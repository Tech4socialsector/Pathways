# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Read on Pathways Dashboard (Roles & Permissions) decides who sees the
recruitment dashboard: menu, page data and drilldowns."""

import frappe
from frappe.tests import IntegrationTestCase

from pathways.api import access, dashboard
from pathways.patches.v1_0 import dashboard_permission

DASH = "Pathways Dashboard"
DEAN = "Pathways Dean Academics"  # non-scoped, no dashboard by default
SCOPED = "Pathways Shortlisting Committee Member"


def _user(label, roles=()):
	email = f"dash-perm-{label}-{frappe.generate_hash(length=6)}@example.com"
	frappe.get_doc({"doctype": "User", "email": email, "first_name": label, "user_type": "System User", "send_welcome_email": 0}).insert(ignore_permissions=True)
	if roles:
		frappe.get_doc("User", email).add_roles(*roles)
	return email


def _as(user, fn, *args, **kwargs):
	frappe.set_user(user)
	try:
		return fn(*args, **kwargs)
	finally:
		frappe.set_user("Administrator")


class TestDashboardPermission(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for role in (DEAN, SCOPED):
			if not frappe.db.exists("Role", role):
				frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)
		settings = frappe.get_single("Pathways Settings")
		if DEAN not in [r.role for r in settings.get("pathways_roles") or []]:
			settings.append("pathways_roles", {"role": DEAN})
			settings.flags.ignore_mandatory = True
			settings.save(ignore_permissions=True)
		# Start from the shipped permissions.
		frappe.db.delete("Custom DocPerm", {"parent": DASH})
		frappe.clear_cache(doctype=DASH)
		self.manager = _user("manager", ("Pathways Admin",))
		self.recruiter = _user("recruiter", ("Pathways Recruiter",))
		self.dean = _user("dean", (DEAN,))

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.clear_cache(doctype=DASH)

	def test_shipped_roles_see_dashboard(self):
		me = _as(self.recruiter, access.get_my_access)
		self.assertIn("dashboard", me["menu"])
		self.assertTrue(me["can_view_dashboard"])
		_as(self.recruiter, dashboard.require_dashboard_access)

	def test_grant_and_revoke_from_roles_and_permissions(self):
		me = _as(self.dean, access.get_my_access)
		self.assertNotIn("dashboard", me["menu"])
		self.assertFalse(me["can_view_dashboard"])
		self.assertRaises(frappe.PermissionError, _as, self.dean, dashboard.get_dashboard)
		self.assertRaises(frappe.PermissionError, _as, self.dean, dashboard.get_recruiter_summary)

		_as(self.manager, access.set_role_permission, DASH, DEAN, "read", 1)
		self.assertTrue(_as(self.dean, access.get_my_access)["can_view_dashboard"])
		_as(self.dean, dashboard.require_dashboard_access)

		_as(self.manager, access.set_role_permission, DASH, DEAN, "read", 0)
		self.assertFalse(_as(self.dean, access.get_my_access)["can_view_dashboard"])
		self.assertRaises(frappe.PermissionError, _as, self.dean, dashboard.require_dashboard_access)

	def test_only_read_and_never_for_scoped_roles(self):
		self.assertRaises(frappe.ValidationError, _as, self.manager, access.set_role_permission, DASH, DEAN, "write", 1)
		self.assertRaises(frappe.ValidationError, _as, self.manager, access.set_role_permission, DASH, SCOPED, "read", 1)
		row = next(d for d in _as(self.manager, access.get_access_matrix)["doctypes"] if d["name"] == DASH)
		self.assertEqual(row["menus"], ["Dashboard"])
		self.assertEqual(row["view_only"], 1)

	def test_non_manager_cannot_grant(self):
		self.assertRaises(frappe.PermissionError, _as, self.dean, access.set_role_permission, DASH, DEAN, "read", 1)

	def test_patch_copies_customised_application_roles(self):
		# Customise Application: Dean gains read, Recruiter loses it.
		access.set_role_permission("Application", DEAN, "read", 1)
		access.set_role_permission("Application", "Pathways Recruiter", "read", 0)
		frappe.db.delete("Custom DocPerm", {"parent": DASH})
		frappe.clear_cache(doctype=DASH)

		dashboard_permission.execute()
		dashboard_permission.execute()  # idempotent
		roles = {p.role for p in frappe.get_all("Custom DocPerm", filters={"parent": DASH, "read": 1}, fields=["role"])}
		self.assertIn(DEAN, roles)
		self.assertIn("System Manager", roles)
		self.assertNotIn("Pathways Recruiter", roles)
		self.assertNotIn(SCOPED, roles)
		self.assertTrue(_as(self.dean, access.get_my_access)["can_view_dashboard"])
		self.assertFalse(_as(self.recruiter, access.get_my_access)["can_view_dashboard"])
