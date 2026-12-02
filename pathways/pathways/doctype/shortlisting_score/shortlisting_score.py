# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt
from frappe.model.document import Document

from pathways.utils.rubric import get_rubric_name


class ShortlistingScore(Document):
	def validate(self):
		self.validate_committee_matches_application()
		self.populate_rubric_criteria()
		self.validate_scores()
		self.compute_total_score()

	def validate_scores(self):
		for row in self.criteria or []:
			score, maximum = flt(row.score_given), flt(row.max_score)
			if score < 0 or (maximum and score > maximum):
				frappe.throw(
					_("{0}: enter a score between 0 and {1}.").format(row.criterion_label, frappe.format(maximum)),
					title=_("Invalid Score"),
				)

	def validate_committee_matches_application(self):
		if not (self.application and self.shortlisting_committee):
			return

		app_job_opening = frappe.db.get_value("Application", self.application, "job_opening")
		committee_job_opening = frappe.db.get_value(
			"Shortlisting Committee", self.shortlisting_committee, "job_opening"
		)
		if app_job_opening != committee_job_opening:
			frappe.throw(
				"This Shortlisting Committee is not assigned to the Job Opening of the given Application."
			)

	def populate_rubric_criteria(self):
		if not self.application:
			return

		# A saved score keeps its rubric; a new one takes the job's rubric
		# (see pathways.utils.rubric), the same one the card scored on.
		if not self.rubric:
			job_opening = frappe.db.get_value("Application", self.application, "job_opening")
			self.rubric = get_rubric_name(job_opening, "Shortlisting")
		if not self.rubric or self.criteria:
			return

		rubric = frappe.get_doc("Scoring Rubric Template", self.rubric)
		if rubric.scoring_mode != "Weighted Score":
			return

		for row in rubric.criteria:
			self.append(
				"criteria",
				{"criterion_label": row.criterion_label, "max_score": row.max_score, "score_given": 0},
			)

	def compute_total_score(self):
		self.total_score = sum(row.score_given or 0 for row in self.criteria)
