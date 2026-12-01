# Copyright (c) 2026, NLSIU and contributors
# For license information, please see license.txt

"""Small helpers around Frappe's User DocType."""


def reset_password_link(user, send_email=False):
	"""Make a fresh set-password link for `user` (a User doc) and return it.

	Frappe 16.61 renamed User.reset_password() to the private
	_reset_password(); older v16 sites still have only the public name.
	Use whichever this Frappe has.
	"""
	method = getattr(user, "_reset_password", None) or user.reset_password
	return method(send_email=send_email)
