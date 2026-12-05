# Application detail: Progress and Next step

**Where:** Application detail page (`/pathways/applications/<id>`), the header card.

## Who sees it
- The **Progress** bar (10 steps, Application Received → Joined) and the **Next step** banner are shown only to **System Manager** and **Pathways Admin**.
- Everyone else who can open the application (committee members, recruiters, PNCO, tagged colleagues, other staff) sees the header card without them.

## How
- `pathways.api.access.get_my_access` returns `can_view_progress` (staff user holding a role in `PROGRESS_ROLES`). The page reads it as `session.canViewProgress`.
- This hides a view; it is not a data boundary. The application's status still shows in the header badge and the Details tab for anyone who can read the application.

## Tests
- `pathways.tests.test_progress_visibility`
