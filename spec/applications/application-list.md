# Applications list

**Where:** Applications page (`/pathways/applications`), via `pathways.api.application.list_applications`.
**Who:** any staff (System) user. Candidates and Guests are refused.

## Behaviour
- Lists every application the user may read, newest first (up to 1000 rows). The page searches, filters and paginates in the browser.
- Rows come from `frappe.get_list("Application")`, so Role Permissions and the Application permission query apply. Committee members and tagged colleagues see only their own job openings' applications.
- Columns from linked records are added on the server for those rows only: candidate **name, email, mobile** (Candidate) and job **title, department** (Job Opening).

## Why not linked fields in get_list
Committee members (Shortlisting / Selection Committee Member, Tagged Colleague) have no Read on Candidate or Job Opening. Frappe v16 silently drops `candidate.full_name`-style columns for DocTypes the user cannot read, so the page showed candidate and job IDs and empty Email / Mobile / Department. The Application detail page already shows these users every Candidate field, so the list shows nothing new.

## Tests
- `pathways.tests.test_application_list`
