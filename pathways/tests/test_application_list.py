# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Applications page list: committee members see candidate names and job
titles (not IDs), and still only the applications of their committees."""

import frappe
from frappe.tests import IntegrationTestCase

from pathways.api.application import list_applications

SHORTLISTING_ROLE = "Pathways Shortlisting Committee Member"


def _job(title, department):
	job = frappe.get_doc(
		{"doctype": "Job Opening", "job_title": title, "track": "Admin", "department": department, "employment_type": "Permanent", "vacancies": 1}
	)
	job.flags.ignore_mandatory = True
	job.insert(ignore_permissions=True)
	return job.name


def _application(job, full_name):
	candidate = frappe.get_doc(
		{
			"doctype": "Candidate",
			"full_name": full_name,
			"email": f"app-list-{frappe.generate_hash(length=6)}@example.com",
			"mobile_number": "97" + frappe.generate_hash(length=8).translate(str.maketrans("abcdef", "123456"))[:8],
		}
	)
	candidate.flags.ignore_validate = True
	candidate.insert(ignore_permissions=True)
	app = frappe.get_doc({"doctype": "Application", "candidate": candidate.name, "job_opening": job})
	app.flags.ignore_validate = True
	app.flags.ignore_mandatory = True
	app.insert(ignore_permissions=True)
	return app.name, candidate


class TestApplicationList(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.department = frappe.db.get_value("Pathways Department", {}, "name")
		self.member = f"app-list-member-{frappe.generate_hash(length=6)}@example.com"
		frappe.get_doc(
			{"doctype": "User", "email": self.member, "first_name": "Member", "user_type": "System User", "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		frappe.get_doc("User", self.member).add_roles(SHORTLISTING_ROLE)

		self.job = _job("App List Committee Post", self.department)
		self.other_job = _job("App List Other Post", self.department)
		committee = frappe.get_doc(
			{"doctype": "Shortlisting Committee", "job_opening": self.job, "members": [{"member": self.member}]}
		)
		committee.flags.ignore_validate = True
		committee.insert(ignore_permissions=True)
		self.app, self.candidate = _application(self.job, "Asha Committee Candidate")
		self.other_app, _ = _application(self.other_job, "Other Job Candidate")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_committee_member_sees_names_not_ids(self):
		self.assertFalse(frappe.has_permission("Candidate", "read", user=self.member))
		frappe.set_user(self.member)
		rows = {r.name: r for r in list_applications()}
		self.assertIn(self.app, rows)
		row = rows[self.app]
		self.assertEqual(row.candidate_name, "Asha Committee Candidate")
		self.assertEqual(row.job_title, "App List Committee Post")
		self.assertEqual(row.candidate_email, self.candidate.email)
		self.assertEqual(row.candidate_mobile, self.candidate.mobile_number)
		self.assertEqual(row.department, self.department)
		self.assertEqual(row.candidate, self.candidate.name)

	def test_committee_member_still_scoped_to_own_committees(self):
		frappe.set_user(self.member)
		names = {r.name for r in list_applications()}
		self.assertNotIn(self.other_app, names)

	def test_full_access_user_sees_every_application(self):
		names = {r.name for r in list_applications()}
		self.assertTrue({self.app, self.other_app} <= names)

	def test_website_user_refused(self):
		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, list_applications)
