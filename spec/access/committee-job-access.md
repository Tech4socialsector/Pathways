# Committee access to the job page and the ad

**Who:** Pathways Shortlisting Committee Member, Pathways Selection Committee Member.

## Behaviour
- Committee members can open the job page (`/pathways/jobs/<job>`) of the jobs whose committee they sit on. The shortlisting committee email links there, and so does the application page's **Open job** button. The page is read-only for them: no Edit or Advertise, and staff-only panels (interviews, green sheets, selection) stay hidden.
- Other jobs stay closed to them. The job list and search show only their committees' jobs.
- The **"available here"** link in the shortlisting committee email (`posting_link`, `/pathways/portal/jobs/<job>`) opens the ad even after it has closed, for staff who may read that job. The page shows "Applications closed", and Apply is disabled for staff.
- Guests and candidates still see a closed job as "not currently open". Applying and saving drafts (`_get_public_job`) still need the job to be Advertised, for everyone.

## How
- Job Opening DocType grants Read (and Print) to both committee roles. Scoping to their own jobs comes from `pathways.permissions.get_job_opening_permission_query_conditions` and `has_job_opening_permission`. Before this, Frappe refused the page at role level before those hooks ran, so it was blank.
- `pathways.api.application.get_job_opening_detail` uses `_get_staff_readable_job` (System User + `has_permission("read")` on that job) before falling back to the Advertised-only `_get_public_job`.

## Upgrade
- Patch `pathways.patches.v1_0.committee_reads_job_opening`: on sites whose Job Opening permissions were customised on Roles & Permissions, adds the Read rows. Other changes are kept, and it is safe to run twice.

## Tests
- `pathways.tests.test_committee_job_access`
