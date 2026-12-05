# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Which Scoring Rubric Template a job is scored on, for each stage.

Every screen, controller and report asks get_rubric(); none look rubrics
up themselves, so the card, the saved score and the sheets always agree.

For a job and stage it is, in order:
1. the rubric the job's scores for that stage already use, so a rubric
   added or changed mid-recruitment never splits one job's candidates
   across two sets of criteria (it stays even if later deactivated);
2. the active rubric for the job's Position;
3. the active rubric for the job's Recruitment Track (no position).
"""

import frappe

_INTERVIEW_SQL = """select ia.rubric from `tabInterview Assessment` ia
	inner join `tabApplication` a on a.name = ia.application
	where a.job_opening = %s and coalesce(ia.rubric, '') != ''
	and coalesce(ia.round_type, '') {} 'HR Interaction'
	order by ia.creation asc limit 1"""
_HR_ROUND_SQL = _INTERVIEW_SQL.format("=")
_OTHER_ROUND_SQL = _INTERVIEW_SQL.format("!=")


def get_rubric(job_opening, stage):
	name = get_rubric_name(job_opening, stage)
	return frappe.get_doc("Scoring Rubric Template", name) if name else None


def get_rubric_name(job_opening, stage):
	if not job_opening:
		return None
	job = frappe.db.get_value("Job Opening", job_opening, ["track", "position"], as_dict=True)
	if not job or not job.track:
		return None
	return (
		rubric_in_use(job_opening, stage)
		or (job.position and active_rubric(job.track, stage, job.position))
		or active_rubric(job.track, stage)
	)


def active_rubric(track, stage, position=None):
	return frappe.db.get_value(
		"Scoring Rubric Template",
		{"track": track, "stage": stage, "is_active": 1, "position": position or ["is", "not set"]},
		"name",
	)


def rubric_in_use(job_opening, stage):
	"""The rubric of this job's earliest saved score for the stage."""
	if stage == "Shortlisting":
		# Decisions and members' own scores both lock the rubric.
		rows = frappe.db.sql(
			"""select rubric from (
				select s.rubric, s.creation from `tabShortlisting Score` s
				inner join `tabApplication` a on a.name = s.application
				where a.job_opening = %(job)s and coalesce(s.rubric, '') != ''
				union all
				select m.rubric, m.creation from `tabShortlisting Member Score` m
				inner join `tabApplication` a on a.name = m.application
				where a.job_opening = %(job)s and coalesce(m.rubric, '') != ''
			) used order by creation asc limit 1""",
			{"job": job_opening},
		)
	else:
		# Interviews score any round other than HR on the Final Interview
		# rubric (stage_for_round), so match that here.
		rows = frappe.db.sql(
			_HR_ROUND_SQL if stage == "HR Interaction" else _OTHER_ROUND_SQL,
			job_opening,
		)
	return rows[0][0] if rows else None


def stage_for_round(round_type):
	return "HR Interaction" if round_type == "HR Interaction" else "Final Interview"


def rubric_usage(rubric):
	"""How many saved scores (shortlisting and interview) use this rubric."""
	return (
		frappe.db.count("Shortlisting Score", {"rubric": rubric})
		+ frappe.db.count("Shortlisting Member Score", {"rubric": rubric})
		+ frappe.db.count("Interview Assessment", {"rubric": rubric})
	)
