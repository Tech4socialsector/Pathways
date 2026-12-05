# Dashboard permission (Roles & Permissions)

**Where:** Settings › Roles & Permissions › any role › **Pathways Dashboard** row (shown as *Menu: Dashboard*).
**Who changes it:** System Manager or Pathways Admin (Pathways Admin cannot change its own role's grants).

## Behaviour
- `Pathways Dashboard` is a Single DocType that holds no data. **Read** on it is the dashboard permission; Write, Create, Delete and the submit permissions are not offered.
- A role with Read sees the **Dashboard** menu and the dashboard numbers on `/` (jobs at a glance, deadlines, needs attention, recent applications, drilldowns).
- Without it, the Dashboard menu is hidden. `/` (the logo) still opens and shows the user's shortcuts instead of the numbers.
- The dashboard sums up every application, so record-scoped roles (Candidate, Shortlisting / Selection Committee Member, Tagged Colleague) cannot be given it: the checkbox is disabled and the server refuses the grant.
- Shipped grants: System Manager, Pathways Admin, Pathways Recruiter, Pathways PNCO. These match the roles that read every Application by default, which is who saw the dashboard before.

## Server checks
- `pathways.api.access.can_view_dashboard` uses `has_full_access("Pathways Dashboard")`, so only Read from a non-scoped role counts.
- `get_dashboard`, `get_recruiter_summary` and `get_drilldown` (`pathways.api.dashboard`) call `require_dashboard_access` and raise `PermissionError` without it.
- `get_my_access` returns the `dashboard` menu key and `can_view_dashboard`. `can_view_pipeline` (full Application read) still controls Reports and the Application detail extras.

## Upgrade
- Patch `pathways.patches.v1_0.dashboard_permission` (post model sync). On a site whose Application permissions were customised, it copies the non-scoped roles with Application Read to Pathways Dashboard, so no one gains or loses the dashboard. It skips sites where Pathways Dashboard is already customised, so it never undoes a change made on the screen.

## Tests
- `pathways.tests.test_dashboard_permission`
