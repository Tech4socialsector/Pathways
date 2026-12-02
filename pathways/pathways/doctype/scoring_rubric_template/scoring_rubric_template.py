# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from pathways.utils.rubric import rubric_usage


class ScoringRubricTemplate(Document):
	def validate(self):
		# A Shortlisting rubric without criteria is a shortlist / reject
		# decision with remarks only; interview rounds are always scored.
		if not self.criteria and self.stage != "Shortlisting":
			frappe.throw(_("At least one Scoring Criterion is required for the {0} stage.").format(self.stage))
		self.validate_criteria()
		self.validate_position()
		self.validate_one_active()
		self.validate_used_rubric_unchanged()

	def validate_criteria(self):
		seen = set()
		for row in self.criteria:
			label = (row.criterion_label or "").strip()
			if label.lower() in seen:
				# Saved scores and the sheets match criteria by label.
				frappe.throw(_("Criterion {0} is listed twice.").format(frappe.bold(label)), title=_("Duplicate Criterion"))
			seen.add(label.lower())
			row.criterion_label = label
			if flt(row.max_score) <= 0:
				frappe.throw(_("{0}: the max score must be more than 0.").format(label), title=_("Invalid Max Score"))

	def validate_position(self):
		if not self.position:
			return
		position_track = frappe.db.get_value("Position", self.position, "track")
		if position_track and position_track != self.track:
			frappe.throw(
				_("Position {0} is on the {1} track, not {2}.").format(
					frappe.bold(self.position), position_track, self.track
				),
				title=_("Track Mismatch"),
			)

	def validate_one_active(self):
		"""Scoring screens use the one active rubric per track + stage
		(+ position), so a second one would make the choice arbitrary."""
		if not self.is_active:
			return
		other = frappe.db.get_value(
			"Scoring Rubric Template",
			{
				"track": self.track,
				"stage": self.stage,
				"position": self.position or ["is", "not set"],
				"is_active": 1,
				"name": ["!=", self.name or ""],
			},
			"name",
		)
		if other:
			scope = _("position {0}").format(self.position) if self.position else _("the {0} track").format(self.track)
			frappe.throw(
				_("{0} is already the active {1} rubric for {2}. Deactivate it first, or leave this one inactive.").format(
					frappe.bold(other), self.stage, scope
				),
				title=_("Active Rubric Exists"),
			)

	def validate_used_rubric_unchanged(self):
		"""Saved scores copy this rubric's criteria and jobs keep the rubric
		their first score used, so once used, what is scored can't change.
		Guidance text, pass threshold and Active stay editable, and a
		decision-only rubric may still gain criteria."""
		before = self.get_doc_before_save()
		if self.is_new() or not before:
			return

		def scope(doc):
			return (doc.track, doc.stage, doc.position or None)

		def criteria(doc):
			return sorted((row.criterion_label, flt(row.max_score)) for row in doc.criteria)

		changed = scope(before) != scope(self) or (before.criteria and criteria(before) != criteria(self))
		if not changed:
			return
		used = rubric_usage(self.name)
		if used:
			frappe.throw(
				_(
					"{0} has already been used for {1} saved score(s), so its criteria, maximum scores, track, "
					"stage and position can't change. You can still edit guidance text, pass threshold and Active. "
					"For different criteria, create a new rubric (for the track or for a position); jobs that "
					"have already started scoring keep this one."
				).format(frappe.bold(self.name), used),
				title=_("Rubric In Use"),
			)

	@property
	def max_total_score(self):
		return sum(row.max_score or 0 for row in self.criteria)
