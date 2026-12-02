# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Admin shortlisting is scored as in the Scoring Sheet: Education, SOP and
Overall, best score 4 each (total 12)."""

import frappe
from frappe.tests import IntegrationTestCase

from pathways.api import scoring, shortlisting_report
from pathways.patches.v1_0 import admin_shortlisting_criteria

LABELS = ["Education", "Statement of Purpose (SOP)", "Overall"]


def _admin_rubric():
	name = frappe.db.get_value(
		"Scoring Rubric Template", {"track": "Admin", "stage": "Shortlisting", "is_active": 1, "position": ["is", "not set"]}, "name"
	)
	return frappe.get_doc("Scoring Rubric Template", name)


def _clear_criteria(rubric):
	# Straight to the table: a used rubric's criteria can't change through save().
	frappe.db.delete("Scoring Criterion Row", {"parent": rubric.name, "parenttype": "Scoring Rubric Template"})
	return frappe.get_doc("Scoring Rubric Template", rubric.name)


class TestAdminShortlistingScore(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		# Rollback is per class, not per test: start each test from the sheet's criteria.
		_clear_criteria(_admin_rubric())
		admin_shortlisting_criteria.execute()
		department = frappe.db.get_value("Pathways Department", {}, "name")
		self.job = frappe.get_doc(
			{"doctype": "Job Opening", "job_title": "Test Admin Scoring Post", "track": "Admin", "department": department, "employment_type": "Permanent", "vacancies": 1}
		)
		self.job.flags.ignore_mandatory = True
		self.job.insert(ignore_permissions=True)
		committee = frappe.get_doc(
			{"doctype": "Shortlisting Committee", "job_opening": self.job.name, "members": [{"member": "Administrator"}]}
		)
		committee.flags.ignore_validate = True
		committee.insert(ignore_permissions=True)
		self.committee = committee.name
		self.app = self._application()

	def _application(self):
		candidate = frappe.get_doc(
			{
				"doctype": "Candidate",
				"full_name": "Admin Scoring Candidate",
				"email": f"admin-score-{frappe.generate_hash(length=6)}@example.com",
				"mobile_number": "96" + frappe.generate_hash(length=8).translate(str.maketrans("abcdef", "123456"))[:8],
			}
		)
		candidate.flags.ignore_validate = True
		candidate.insert(ignore_permissions=True)
		app = frappe.get_doc({"doctype": "Application", "candidate": candidate.name, "job_opening": self.job.name})
		app.flags.ignore_validate = True
		app.flags.ignore_mandatory = True
		app.insert(ignore_permissions=True)
		frappe.db.set_value("Application", app.name, {"status": "Under Review", "eligibility_status": "Eligible"})
		return app.name

	def test_patch_adds_sheet_criteria_once(self):
		_clear_criteria(_admin_rubric())

		admin_shortlisting_criteria.execute()
		admin_shortlisting_criteria.execute()  # safe to run twice

		rubric = _admin_rubric()
		self.assertEqual([r.criterion_label for r in rubric.criteria], LABELS)
		self.assertEqual(rubric.max_total_score, 12)

	def test_patch_keeps_criteria_staff_set(self):
		rubric = _clear_criteria(_admin_rubric())
		rubric.append("criteria", {"criterion_label": "Custom", "max_score": 10})
		rubric.save(ignore_permissions=True)

		admin_shortlisting_criteria.execute()

		self.assertEqual([r.criterion_label for r in _admin_rubric().criteria], ["Custom"])

	def test_scores_use_rubric_maximum_not_client(self):
		sent = [{"criterion_label": label, "max_score": 100, "score_given": 3} for label in LABELS]
		result = scoring.submit_shortlisting_score(self.app, self.committee, 1, "Strong CV", criteria=sent)

		score = frappe.get_doc("Shortlisting Score", result["name"])
		self.assertEqual([(r.criterion_label, r.max_score, r.score_given) for r in score.criteria], [(label, 4, 3) for label in LABELS])
		self.assertEqual(score.total_score, 9)
		self.assertEqual(result["status"], "Shortlisted")

		# Above the sheet's best score of 4 is refused, whatever max the client sends.
		sent[0]["score_given"] = 5
		self.assertRaises(frappe.ValidationError, scoring.submit_shortlisting_score, self.app, self.committee, 1, "x", criteria=sent)

	def test_admin_sheet_has_score_columns(self):
		sent = [{"criterion_label": label, "score_given": s} for label, s in zip(LABELS, (4, 2, 3))]
		scoring.submit_shortlisting_score(self.app, self.committee, 1, "Good fit", criteria=sent)

		sheet = shortlisting_report.build_report(self.job.name)["sheets"][0]
		cols, row = sheet["columns"], sheet["rows"][0]
		self.assertIn("Education (MAX SCORE = 4)", cols)
		self.assertEqual(row[cols.index("TOTAL SCORE (BEST SCORE = 12)")], 9)
		self.assertEqual(row[cols.index("Statement of Purpose (SOP) (MAX SCORE = 4)")], 2)
		self.assertEqual(row[cols.index("Shortlisted")], "Yes")
