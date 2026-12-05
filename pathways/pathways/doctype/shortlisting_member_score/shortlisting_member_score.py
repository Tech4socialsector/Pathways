# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class ShortlistingMemberScore(Document):
	"""One committee member's rubric scores for one application. Written by
	pathways.utils.member_scores; the panel decision shows their average."""

	def validate(self):
		self.validate_committee_matches_application()
		self.validate_one_per_member()
		self.validate_scores()
		self.total_score = sum(flt(row.score_given) for row in self.criteria or [])

	def validate_committee_matches_application(self):
		job = frappe.db.get_value("Application", self.application, "job_opening")
		if job != frappe.db.get_value("Shortlisting Committee", self.shortlisting_committee, "job_opening"):
			frappe.throw(_("This Shortlisting Committee is not assigned to the Job Opening of the given Application."))

	def validate_one_per_member(self):
		other = frappe.db.exists(
			"Shortlisting Member Score", {"application": self.application, "member": self.member, "name": ["!=", self.name]}
		)
		if other:
			frappe.throw(_("{0} has already scored this application.").format(frappe.utils.get_fullname(self.member)))

	def validate_scores(self):
		for row in self.criteria or []:
			score, maximum = flt(row.score_given), flt(row.max_score)
			if score < 0 or (maximum and score > maximum):
				frappe.throw(
					_("{0}: enter a score between 0 and {1}.").format(row.criterion_label, frappe.format(maximum)),
					title=_("Invalid Score"),
				)
