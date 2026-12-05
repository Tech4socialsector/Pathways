# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Position-wise scoring rubrics: a Scoring Rubric Template set for a
Position overrides its track's rubric for that position's jobs, a job keeps
the rubric its first score used, and a used rubric's criteria are locked."""

import frappe
from frappe.tests import IntegrationTestCase

from pathways.api import scoring
from pathways.utils.rubric import get_rubric_name


def _track_rubric(stage="Shortlisting", track="Admin"):
	return frappe.db.get_value(
		"Scoring Rubric Template", {"track": track, "stage": stage, "is_active": 1, "position": ["is", "not set"]}, "name"
	)


class TestPositionRubric(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		# Rollback is per class, not per test: drop rubrics earlier tests made.
		for name in frappe.get_all("Scoring Rubric Template", {"rubric_name": ["like", "Test %"]}, pluck="name"):
			frappe.db.delete("Scoring Criterion Row", {"parent": name, "parenttype": "Scoring Rubric Template"})
			frappe.db.delete("Scoring Rubric Template", name)
		self.position =frappe.db.get_value("Position", {"track": "Admin"}, "name")
		self.department = frappe.db.get_value("Pathways Department", {}, "name")
		self.job = self._job(self.position)

	def _job(self, position=None):
		job = frappe.get_doc(
			{"doctype": "Job Opening", "job_title": "Test Position Rubric Post", "track": "Admin", "position": position,
			 "department": self.department, "employment_type": "Permanent", "vacancies": 1}
		)
		job.flags.ignore_mandatory = True
		job.flags.ignore_validate = True
		job.insert(ignore_permissions=True)
		return job.name

	def _rubric(self, name, criteria, stage="Shortlisting", position=None, track="Admin", active=1):
		return frappe.get_doc(
			{"doctype": "Scoring Rubric Template", "rubric_name": name, "track": track, "stage": stage,
			 "position": position, "is_active": active,
			 "criteria": [{"criterion_label": label, "max_score": best} for label, best in criteria]}
		).insert(ignore_permissions=True)

	def _scored_application(self, job, scores):
		candidate = frappe.get_doc(
			{"doctype": "Candidate", "full_name": "Rubric Candidate",
			 "email": f"rubric-{frappe.generate_hash(length=6)}@example.com",
			 "mobile_number": "95" + frappe.generate_hash(length=8).translate(str.maketrans("abcdef", "123456"))[:8]}
		)
		candidate.flags.ignore_validate = True
		candidate.insert(ignore_permissions=True)
		app = frappe.get_doc({"doctype": "Application", "candidate": candidate.name, "job_opening": job})
		app.flags.ignore_validate = True
		app.flags.ignore_mandatory = True
		app.insert(ignore_permissions=True)
		frappe.db.set_value("Application", app.name, {"status": "Under Review", "eligibility_status": "Eligible"})
		committee = frappe.db.get_value("Shortlisting Committee", {"job_opening": job}, "name")
		if not committee:
			doc = frappe.get_doc({"doctype": "Shortlisting Committee", "job_opening": job, "members": [{"member": "Administrator"}]})
			doc.flags.ignore_validate = True
			committee = doc.insert(ignore_permissions=True).name
		criteria = [{"criterion_label": label, "score_given": s} for label, s in scores.items()]
		return scoring.submit_shortlisting_score(app.name, committee, 1, "ok", criteria=criteria)["name"]

	# ------------------------------------------------------------ resolution

	def test_position_rubric_overrides_track(self):
		rubric = self._rubric("Test Position Shortlisting", [("Finance Knowledge", 5), ("SOP", 5)], position=self.position)

		self.assertEqual(scoring.get_rubric_for_job_opening(self.job, "Shortlisting")["name"], rubric.name)
		# A job without that position still uses the track's rubric.
		self.assertEqual(get_rubric_name(self._job(), "Shortlisting"), _track_rubric())
		# Other stages without a position rubric fall back to the track's.
		self.assertEqual(get_rubric_name(self.job, "Final Interview"), _track_rubric("Final Interview"))

	def test_position_rubric_for_interview_stage(self):
		rubric = self._rubric("Test Position Final", [("Domain Knowledge", 30)], stage="Final Interview", position=self.position)
		self.assertEqual(get_rubric_name(self.job, "Final Interview"), rubric.name)

	def test_scores_use_position_criteria(self):
		self._rubric("Test Position Shortlisting", [("Finance Knowledge", 5), ("SOP", 5)], position=self.position)
		score = frappe.get_doc("Shortlisting Score", self._scored_application(self.job, {"Finance Knowledge": 4, "SOP": 3}))

		self.assertEqual(score.rubric, "Test Position Shortlisting")
		self.assertEqual([(r.criterion_label, r.max_score) for r in score.criteria], [("Finance Knowledge", 5), ("SOP", 5)])
		self.assertEqual(score.total_score, 7)

	def test_job_keeps_rubric_once_scoring_started(self):
		track_rubric = _track_rubric()
		self._scored_application(self.job, {"Education": 3, "Statement of Purpose (SOP)": 3, "Overall": 3})

		# A position rubric added mid-recruitment doesn't split this job.
		self._rubric("Test Late Position Rubric", [("Finance Knowledge", 5)], position=self.position)
		self.assertEqual(get_rubric_name(self.job, "Shortlisting"), track_rubric)
		second = frappe.get_doc("Shortlisting Score", self._scored_application(self.job, {"Education": 2, "Statement of Purpose (SOP)": 2, "Overall": 2}))
		self.assertEqual(second.rubric, track_rubric)
		self.assertEqual(second.total_score, 6)
		# A new job for the position picks the new rubric.
		self.assertEqual(get_rubric_name(self._job(self.position), "Shortlisting"), "Test Late Position Rubric")

	# ------------------------------------------------------------ validation

	def test_one_active_rubric_per_scope(self):
		self._rubric("Test Position A", [("A", 5)], position=self.position)
		with self.assertRaises(frappe.ValidationError):
			self._rubric("Test Position B", [("B", 5)], position=self.position)
		# Inactive copies are fine, e.g. drafts for the next round.
		self._rubric("Test Position C", [("C", 5)], position=self.position, active=0)
		# A second active track default is refused too.
		with self.assertRaises(frappe.ValidationError):
			self._rubric("Test Track Duplicate", [("D", 5)])

	def test_position_must_be_on_rubric_track(self):
		with self.assertRaises(frappe.ValidationError):
			self._rubric("Test Wrong Track", [("A", 5)], position=self.position, track="Faculty")

	def test_duplicate_and_zero_criteria_refused(self):
		with self.assertRaises(frappe.ValidationError):
			self._rubric("Test Duplicate Label", [("Education", 4), ("education ", 4)], position=self.position)
		with self.assertRaises(frappe.ValidationError):
			self._rubric("Test Zero Max", [("Education", 0)], position=self.position)

	def test_used_rubric_criteria_locked(self):
		rubric = self._rubric("Test Used Rubric", [("Finance Knowledge", 5)], position=self.position)
		self._scored_application(self.job, {"Finance Knowledge": 4})

		rubric.reload()
		rubric.criteria[0].guidance_text = "Reference: CV"
		rubric.pass_threshold_percent = 60
		rubric.save(ignore_permissions=True)  # guidance and threshold stay editable

		rubric.criteria[0].max_score = 10
		self.assertRaises(frappe.ValidationError, rubric.save, ignore_permissions=True)
		rubric.reload()
		rubric.append("criteria", {"criterion_label": "Extra", "max_score": 5})
		self.assertRaises(frappe.ValidationError, rubric.save, ignore_permissions=True)
		rubric.reload()
		rubric.position = None
		self.assertRaises(frappe.ValidationError, rubric.save, ignore_permissions=True)

		# Deactivating is allowed; the job that used it keeps it.
		rubric.reload()
		rubric.is_active = 0
		rubric.save(ignore_permissions=True)
		self.assertEqual(get_rubric_name(self.job, "Shortlisting"), rubric.name)

	def test_unused_rubric_is_editable(self):
		rubric = self._rubric("Test Unused Rubric", [("Finance Knowledge", 5)], position=self.position)
		rubric.criteria[0].max_score = 10
		rubric.append("criteria", {"criterion_label": "Extra", "max_score": 5})
		rubric.save(ignore_permissions=True)
		self.assertEqual(rubric.max_total_score, 15)

	# ------------------------------------------------------- Master Setup delete

	def test_master_setup_deletes_unused_rubric(self):
		from pathways.api.master_setup import delete_master

		rubric = self._rubric("Test Draft Rubric", [("A", 5)], position=self.position, active=0)
		# Frappe 16.61 logs every create; logs must not block a delete (ignore_links_on_delete).
		if frappe.db.exists("DocType", "User Activity Log"):
			frappe.get_doc(
				{"doctype": "User Activity Log", "user": "Administrator", "action": "Create",
				 "reference_doctype": "Scoring Rubric Template", "reference_name": rubric.name}
			).insert(ignore_permissions=True)

		delete_master("Scoring Rubric Template", rubric.name)
		self.assertFalse(frappe.db.exists("Scoring Rubric Template", rubric.name))

	def test_master_setup_refuses_deleting_used_rubric(self):
		from pathways.api.master_setup import delete_master

		rubric = self._rubric("Test Used Draft", [("Finance Knowledge", 5)], position=self.position)
		self._scored_application(self.job, {"Finance Knowledge": 4})

		with self.assertRaises(frappe.LinkExistsError) as raised:
			delete_master("Scoring Rubric Template", rubric.name)
		# The first linked record found: the decision or a member's own score.
		self.assertRegex(str(raised.exception), r"Shortlisting (Member )?Score")
