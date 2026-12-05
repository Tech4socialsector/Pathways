import { createResource } from 'frappe-ui'

// Names, not IDs: the server adds the candidate's name and contacts and the
// job's title and department. Not createListResource: Frappe drops linked
// `candidate.*` / `job_opening.*` columns for users who cannot read those
// DocTypes (committee members), leaving only the IDs.
export function useApplicationList() {
  return createResource({
    url: 'pathways.api.application.list_applications',
    // DataTable searches, filters and paginates client-side, so load all rows.
    auto: true,
  })
}
