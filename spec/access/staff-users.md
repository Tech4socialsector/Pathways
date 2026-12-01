# Staff users (Roles & Permissions)

**Where:** Settings › Roles & Permissions › **New Staff User** (`pathways.api.access.create_staff_user`).
**Who:** System Manager or Pathways Admin.

## Behaviour
- Creates a System User with the chosen Pathways roles in one insert. Roles outside Pathways and the Candidate role are dropped.
- If the **Staff Welcome** email rule (`staff_welcome`, Email Setup › Staff & Access) is on, Pathways sends it with a fresh set-password link. Otherwise Frappe's standard welcome email goes out.
- An existing email is refused; assign roles to that user instead.

## Set-password links
- Links come from `pathways.utils.user.reset_password_link`, which calls `User._reset_password()` on Frappe 16.61+ and `User.reset_password()` on older v16. The candidate portal's **Forgot your current password** uses the same helper.

## Tests
- `pathways.tests.test_pathways_admin_access` — `test_create_staff_user_sends_welcome_with_roles`
- `pathways.tests.test_candidate_account` — `test_candidate_password_reset_email`
