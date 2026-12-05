# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class PathwaysDashboard(Document):
	"""Holds no data. Its Read permission (Pathways > Roles & Permissions)
	decides who sees the recruitment dashboard; see pathways.api.dashboard."""
