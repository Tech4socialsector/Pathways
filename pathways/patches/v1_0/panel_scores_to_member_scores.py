# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Shortlisting scores saved before members scored individually.

Each Shortlisting Score held the panel's common rubric score. Committee
members now save their own scores (Shortlisting Member Score) and the
decision shows their average. Keep each old score as one member score,
marked "recorded as the panel's common score", in the name of whoever last
saved it, so the average equals the old score. Safe to run twice: a score
whose application already has member scores is skipped."""

import frappe

DOCTYPE = "Shortlisting Member Score"


def execute():
	if not frappe.db.exists("DocType", DOCTYPE):
		return
	done = set(frappe.get_all(DOCTYPE, pluck="application"))
	for row in frappe.get_all(
		"Shortlisting Score",
		fields=["name", "application", "shortlisting_committee", "rubric", "owner", "modified_by"],
	):
		if row.application in done or not frappe.db.exists("Application", row.application):
			continue
		criteria = frappe.get_all(
			"Score Criterion Value",
			filters={"parenttype": "Shortlisting Score", "parent": row.name},
			fields=["criterion_label", "max_score", "score_given"],
			order_by="idx asc",
		)
		if not criteria:
			continue  # a decision without scores: nothing to keep
		member = next(
			(u for u in (row.modified_by, row.owner, "Administrator") if u and u != "Guest" and frappe.db.exists("User", u)),
			None,
		)
		doc = frappe.get_doc(
			{
				"doctype": DOCTYPE,
				"application": row.application,
				"shortlisting_committee": row.shortlisting_committee,
				"member": member,
				"rubric": row.rubric,
				"recorded_as_panel": 1,
				"criteria": [dict(c) for c in criteria],
			}
		)
		doc.flags.ignore_links = True  # an old score may point at a removed rubric
		try:
			doc.insert(ignore_permissions=True)
		except frappe.ValidationError:
			# Bad old data (committee of another job, score above its maximum):
			# leave that decision as it is rather than stop the migration.
			frappe.log_error(title=f"Panel score not converted: {row.name}")
			continue
		done.add(row.application)
