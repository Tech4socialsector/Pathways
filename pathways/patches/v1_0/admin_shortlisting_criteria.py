# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Admin shortlisting is now scored, as in the Scoring Sheet: Education,
SOP and Overall, best score 4 each (total 12). Adds the criteria to an
Admin shortlisting rubric that has none; a rubric staff already gave
criteria is left as it is. Decisions saved earlier keep their remarks
and show as unscored until a committee member edits them."""

import frappe

from pathways.master_data import ADMIN_SHORTLISTING_CRITERIA


def execute():
	for name in frappe.get_all(
		"Scoring Rubric Template", {"track": "Admin", "stage": "Shortlisting"}, pluck="name"
	):
		doc = frappe.get_doc("Scoring Rubric Template", name)
		if doc.criteria:
			continue
		for label, max_score, guidance in ADMIN_SHORTLISTING_CRITERIA:
			doc.append("criteria", {"criterion_label": label, "max_score": max_score, "guidance_text": guidance})
		doc.flags.ignore_permissions = True  # system patch, no session user
		doc.save()
