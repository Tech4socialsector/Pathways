# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Only System Manager and Pathways Admin see an application's Progress bar
and Next step (get_my_access.can_view_progress)."""

import frappe
from frappe.tests import IntegrationTestCase

from pathways.api.access import get_my_access


def _user(label, roles):
	email = f"progress-{label}-{frappe.generate_hash(length=6)}@example.com"
	frappe.get_doc({"doctype": "User", "email": email, "first_name": label, "user_type": "System User", "send_welcome_email": 0}).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


class TestProgressVisibility(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def _can_view(self, roles):
		frappe.set_user("Administrator")
		user = _user(roles[0].split()[-1].lower(), roles)
		frappe.set_user(user)
		return get_my_access()["can_view_progress"]

	def test_admin_and_system_manager_see_progress(self):
		self.assertTrue(self._can_view(["Pathways Admin"]))
		self.assertTrue(self._can_view(["System Manager"]))

	def test_other_staff_do_not(self):
		for roles in (
			["Pathways Shortlisting Committee Member"],
			["Pathways Selection Committee Member"],
			["Pathways Recruiter"],
			["Pathways PNCO"],
			["Pathways Tagged Colleague"],
		):
			self.assertFalse(self._can_view(roles), roles)

	def test_guest_does_not(self):
		frappe.set_user("Guest")
		self.assertNotIn("can_view_progress", get_my_access())
