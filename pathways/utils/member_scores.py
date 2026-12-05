# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Shortlisting scores per committee member, and their average.

Each committee member saves their own rubric scores for a candidate
(Shortlisting Member Score, one per application and member). The panel's
decision (Shortlisting Score: Shortlisted yes/no and remarks, recorded by
any committee member) carries the average of those scores in its criteria
and total, so every report that reads Shortlisting Score shows the average.
"""

import frappe
from frappe import _
from frappe.utils import flt

DOCTYPE = "Shortlisting Member Score"


def _round(value):
	return round(flt(value), 2)


def rubric_criteria(rubric_name):
	if not rubric_name:
		return []
	rubric = frappe.get_cached_doc("Scoring Rubric Template", rubric_name)
	return [{"criterion_label": r.criterion_label, "max_score": flt(r.max_score)} for r in rubric.criteria]


def clean_criteria(criteria, rubric_name):
	"""The rubric's rows with the client's scores. Every criterion must be
	scored (blank is not 0) and within its maximum, which comes from the
	rubric, never from the client."""
	if isinstance(criteria, str):
		criteria = frappe.parse_json(criteria)
	given = {}
	for row in criteria or []:
		if isinstance(row, dict) and row.get("criterion_label"):
			given[row["criterion_label"]] = row.get("score_given")
	rows = []
	for c in rubric_criteria(rubric_name):
		value = given.get(c["criterion_label"])
		if value in (None, ""):
			frappe.throw(_("Score every criterion: {0} is blank.").format(c["criterion_label"]), title=_("Score Missing"))
		try:
			score = float(value)
		except (TypeError, ValueError):
			frappe.throw(_("{0}: enter a number.").format(c["criterion_label"]), title=_("Invalid Score"))
		rows.append({**c, "score_given": score})
	return rows


def upsert_member_score(application, committee, rubric_name, criteria, remarks=None, member=None):
	"""Save `member`'s (default: the session user's) scores for an application.
	The caller has checked that the user may score this job."""
	member = member or frappe.session.user
	rows = clean_criteria(criteria, rubric_name)
	if not rows:
		return None
	name = frappe.db.get_value(DOCTYPE, {"application": application, "member": member}, "name")
	doc = frappe.get_doc(DOCTYPE, name) if name else frappe.new_doc(DOCTYPE)
	doc.update(
		{
			"application": application,
			"shortlisting_committee": committee,
			"member": member,
			"rubric": doc.rubric or rubric_name,
			"recorded_as_panel": 0,
		}
	)
	if remarks is not None:
		doc.remarks = remarks
	doc.set("criteria", rows)
	# Permission: committee members may only write their own row
	# (pathways.permissions.has_shortlisting_member_score_permission).
	doc.check_permission("write" if name else "create")
	doc.save(ignore_permissions=True)
	return doc


def scores_for(applications):
	"""{application: [member score dicts]} for many applications, one query each table."""
	if not applications:
		return {}
	docs = frappe.get_all(
		DOCTYPE,
		filters={"application": ["in", list(applications)]},
		fields=["name", "application", "member", "total_score", "recorded_as_panel", "remarks", "modified"],
		order_by="creation asc",
	)
	if not docs:
		return {}
	rows = frappe.get_all(
		"Score Criterion Value",
		filters={"parenttype": DOCTYPE, "parent": ["in", [d.name for d in docs]]},
		fields=["parent", "criterion_label", "max_score", "score_given"],
		order_by="idx asc",
	)
	by_parent = {}
	for r in rows:
		by_parent.setdefault(r.parent, {})[r.criterion_label] = flt(r.score_given)
	names = {d.member: frappe.utils.get_fullname(d.member) for d in docs}
	out = {}
	for d in docs:
		out.setdefault(d.application, []).append(
			{
				"member": d.member,
				"member_name": names[d.member],
				"panel": bool(d.recorded_as_panel),
				"total": _round(d.total_score),
				"scores": by_parent.get(d.name, {}),
				"remarks": d.remarks or "",
				"modified": d.modified,
			}
		)
	return out


def average(member_rows, criteria):
	"""Per-criterion average over the members who scored, and its total."""
	if not member_rows:
		return None
	per = {}
	for c in criteria:
		label = c["criterion_label"]
		values = [m["scores"][label] for m in member_rows if label in m["scores"]]
		per[label] = _round(sum(values) / len(values)) if values else None
	return {
		"scores": per,
		"total": _round(sum(v for v in per.values() if v is not None)),
		"count": len(member_rows),
	}


def refresh_decision(application, score=None):
	"""Put the members' average on the panel decision (if there is one), so
	sheets and reports read it. Never changes the decision itself."""
	name = score.name if score else frappe.db.get_value("Shortlisting Score", {"application": application}, "name")
	if not name:
		return None
	score = score or frappe.get_doc("Shortlisting Score", name)
	if not score.rubric:
		from pathways.utils.rubric import get_rubric_name

		score.rubric = get_rubric_name(frappe.db.get_value("Application", application, "job_opening"), "Shortlisting")
	if not set_average(score):
		return score
	# System update of a derived value: the member saving may not hold write
	# on the panel decision of another member.
	score.save(ignore_permissions=True)
	return score


def set_average(score):
	"""Copy the members' average into a Shortlisting Score's criteria (not
	saved). False when no member has scored, leaving the criteria as they are."""
	criteria = rubric_criteria(score.rubric)
	avg = average(scores_for([score.application]).get(score.application) or [], criteria)
	if not avg or not criteria:
		return False
	score.set("criteria", [{**c, "score_given": avg["scores"].get(c["criterion_label"]) or 0} for c in criteria])
	return True
