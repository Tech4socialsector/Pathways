# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Record the rubric on saved scores that don't have one yet, so a job
keeps the rubric it was scored on (pathways.utils.rubric) and a used
rubric can't be changed under it. Before this, every job used its
track's one active rubric, so that is the rubric, recorded only where
its criteria match the saved rows. Safe to run again."""

import frappe

from pathways.utils.rubric import active_rubric, stage_for_round


def execute():
	labels = {}

	def rubric_labels(name):
		if name not in labels:
			labels[name] = sorted(
				frappe.get_all(
					"Scoring Criterion Row",
					{"parent": name, "parenttype": "Scoring Rubric Template"},
					pluck="criterion_label",
				)
			)
		return labels[name]

	def backfill(doctype, stage_of):
		for row in frappe.get_all(doctype, {"rubric": ["is", "not set"]}, ["name", "application", *stage_of[0]]):
			job = frappe.db.get_value("Application", row.application, "job_opening") if row.application else None
			track = frappe.db.get_value("Job Opening", job, "track") if job else None
			rubric = active_rubric(track, stage_of[1](row)) if track else None
			if not rubric:
				continue
			saved = sorted(
				frappe.get_all("Score Criterion Value", {"parent": row.name, "parenttype": doctype}, pluck="criterion_label")
			)
			if saved and saved != rubric_labels(rubric):
				continue
			frappe.db.set_value(doctype, row.name, "rubric", rubric, update_modified=False)

	backfill("Interview Assessment", (["round_type"], lambda r: stage_for_round(r.round_type)))
	backfill("Shortlisting Score", ([], lambda r: "Shortlisting"))
