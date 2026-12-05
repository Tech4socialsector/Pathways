# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Committee members open their job's page (the "Open job" button and the
link in the shortlisting committee email) and the ad behind "available
here", also after the ad closed, and only for their own committees' jobs."""

import frappe
from frappe.tests import IntegrationTestCase

from pathways.api.application import _get_public_job, get_job_opening_detail
from pathways.api.job_opening import get_job_opening
from pathways.patches.v1_0 import committee_reads_job_opening

SHORTLISTING_ROLE = "Pathways Shortlisting Committee Member"
SELECTION_ROLE = "Pathways Selection Committee Member"


def _job(title, status):
	job = frappe.get_doc(
		{
			"doctype": "Job Opening", "job_title": title, "track": "Admin", "employment_type": "Permanent", "vacancies": 1,
			"department": frappe.db.get_value("Pathways Department", {}, "name"),
		}
	)
	job.flags.ignore_mandatory = True
	job.flags.ignore_validate = True
	job.insert(ignore_permissions=True)
	frappe.db.set_value("Job Opening", job.name, "status", status)
	return job.name


def _user(label, roles, user_type="System User"):
	email = f"committee-job-{label}-{frappe.generate_hash(length=6)}@example.com"
	frappe.get_doc({"doctype": "User", "email": email, "first_name": label, "user_type": user_type, "send_welcome_email": 0}).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


class TestCommitteeJobAccess(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.member = _user("member", (SHORTLISTING_ROLE,))
		self.closed_job = _job("Committee Job Closed Post", "Closed")
		self.other_job = _job("Committee Job Other Post", "Closed")
		committee = frappe.get_doc({"doctype": "Shortlisting Committee", "job_opening": self.closed_job, "members": [{"member": self.member}]})
		committee.flags.ignore_validate = True
		committee.insert(ignore_permissions=True)
		committee_reads_job_opening.execute()  # rollback is per class: start each test granted

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.clear_cache(doctype="Job Opening")

	def _as(self, user, fn, *args):
		frappe.set_user(user)
		try:
			return fn(*args)
		finally:
			frappe.set_user("Administrator")

	def test_committee_member_opens_own_job_page_only(self):
		self.assertEqual(self._as(self.member, get_job_opening, self.closed_job)["name"], self.closed_job)
		self.assertRaises(frappe.PermissionError, self._as, self.member, get_job_opening, self.other_job)

	def test_committee_member_sees_closed_ad(self):
		detail = self._as(self.member, get_job_opening_detail, self.closed_job)
		self.assertEqual(detail["name"], self.closed_job)
		self.assertTrue(detail["viewer"]["is_staff"])  # the page disables Apply for staff
		self.assertRaises(frappe.DoesNotExistError, self._as, self.member, get_job_opening_detail, self.other_job)

	def test_closed_ad_stays_hidden_from_public_and_closed_to_applications(self):
		self.assertRaises(frappe.DoesNotExistError, self._as, "Guest", get_job_opening_detail, self.closed_job)
		candidate = _user("candidate", ("Pathways Candidate",), user_type="Website User")
		self.assertRaises(frappe.DoesNotExistError, self._as, candidate, get_job_opening_detail, self.closed_job)
		# Submitting and drafts still use the Advertised-only check, for everyone.
		self.assertRaises(frappe.DoesNotExistError, self._as, self.member, _get_public_job, self.closed_job)

	def test_patch_grants_read_on_customised_site(self):
		from frappe.permissions import setup_custom_perms

		setup_custom_perms("Job Opening")
		frappe.db.delete("Custom DocPerm", {"parent": "Job Opening", "role": ["in", [SHORTLISTING_ROLE, SELECTION_ROLE]]})
		frappe.clear_cache(doctype="Job Opening")
		self.assertRaises(frappe.PermissionError, self._as, self.member, get_job_opening, self.closed_job)

		committee_reads_job_opening.execute()
		committee_reads_job_opening.execute()  # idempotent
		self.assertEqual(
			frappe.db.count("Custom DocPerm", {"parent": "Job Opening", "role": SHORTLISTING_ROLE, "read": 1, "permlevel": 0}), 1
		)
		self.assertEqual(self._as(self.member, get_job_opening, self.closed_job)["name"], self.closed_job)
