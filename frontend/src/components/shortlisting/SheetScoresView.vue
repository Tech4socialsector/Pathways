<template>
  <!-- Shortlisting sheet, Scores view: one row per candidate with the
       committee's average (per criterion and total), who has scored, and the
       panel decision. A row opens to each member's scores. -->
  <div class="flex flex-col gap-4 p-4 sm:p-6">
    <!-- Where the job stands -->
    <div class="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <div v-for="s in stats" :key="s.label" class="rounded-lg border border-gray-200 bg-white px-3 py-2.5">
        <div class="text-xs text-gray-500">{{ s.label }}</div>
        <div class="text-lg font-bold text-gray-900">{{ s.value }}<span v-if="s.of" class="text-sm font-normal text-gray-400"> / {{ s.of }}</span></div>
      </div>
    </div>
    <div v-if="scoring.committee.length" class="flex flex-wrap items-center gap-2 text-xs">
      <span class="font-semibold uppercase tracking-wide text-gray-500">Scored by member</span>
      <span v-for="m in memberProgress" :key="m.member" class="rounded-full border px-2.5 py-1" :class="m.done === eligibleCount && eligibleCount ? 'border-green-200 bg-green-50 text-green-800' : 'border-gray-200 bg-white text-gray-700'">
        {{ m.member_name }} · {{ m.done }}/{{ eligibleCount }}
      </span>
    </div>

    <!-- Find and order -->
    <div class="flex flex-wrap items-end gap-2">
      <FormControl class="w-full sm:w-64" type="text" placeholder="Search name or application ID" v-model="search" aria-label="Search candidates" />
      <FormControl class="w-44" type="select" :options="FILTERS" v-model="filter" aria-label="Show" />
      <FormControl class="w-48" type="select" :options="SORTS" v-model="sort" aria-label="Sort by" />
      <span class="ml-auto text-xs text-gray-500">{{ visible.length }} of {{ scoring.rows.length }} candidates</span>
    </div>

    <div class="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table class="min-w-full text-sm">
        <thead class="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-600">
          <tr>
            <th class="w-10 px-3 py-2.5">#</th>
            <th class="min-w-[13rem] px-3 py-2.5">Candidate</th>
            <th v-for="c in scoring.criteria" :key="c.criterion_label" class="min-w-[8.5rem] px-3 py-2.5" :title="`Average, best ${c.max_score}`">
              {{ c.criterion_label }}
            </th>
            <th class="min-w-[10rem] px-3 py-2.5">Average total</th>
            <th class="px-3 py-2.5">Scored</th>
            <th class="min-w-[8rem] px-3 py-2.5">Decision</th>
            <th class="w-10 px-2 py-2.5"><span class="sr-only">Details</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!visible.length">
            <td :colspan="columnCount" class="px-4 py-10 text-center text-gray-500">No candidates match.</td>
          </tr>
          <template v-for="row in visible" :key="row.application">
            <tr
              class="cursor-pointer border-t border-gray-100 hover:bg-gray-50 focus:bg-gray-50 focus:outline-none"
              tabindex="0"
              :aria-expanded="isOpen(row)"
              @click="toggle(row)"
              @keydown.enter.prevent="toggle(row)"
              @keydown.space.prevent="toggle(row)"
            >
              <td class="px-3 py-2.5 align-top text-gray-500">{{ row.position }}</td>
              <td class="px-3 py-2.5 align-top">
                <div class="font-medium text-gray-900">{{ row.candidate_name }}</div>
                <div class="text-xs text-gray-500">{{ row.application_id || row.application }}</div>
                <span v-if="row.eligibility !== 'Eligible'" class="mt-1 inline-block rounded px-1.5 py-0.5 text-[11px]" :class="row.eligibility === 'Not Eligible' ? 'bg-red-50 text-red-700' : 'bg-amber-50 text-amber-700'">
                  {{ row.eligibility === 'Not Eligible' ? 'Not eligible' : 'Eligibility pending' }}
                </span>
              </td>
              <td v-for="c in scoring.criteria" :key="c.criterion_label" class="px-3 py-2.5 align-top">
                <ScoreBar :value="row.average?.scores[c.criterion_label] ?? null" :max="c.max_score" :label="`${row.candidate_name}: average ${c.criterion_label}`" />
              </td>
              <td class="px-3 py-2.5 align-top">
                <ScoreBar :value="row.average?.total ?? null" :max="scoring.max_total" :label="`${row.candidate_name}: average total`" strong />
              </td>
              <td class="whitespace-nowrap px-3 py-2.5 align-top text-gray-700">
                <template v-if="row.eligibility === 'Eligible'">{{ row.members.length }}<span class="text-gray-400">/{{ rosterSize(row) }}</span></template>
                <span v-else class="text-gray-400">–</span>
              </td>
              <td class="px-3 py-2.5 align-top">
                <span v-if="row.decision" class="rounded-full px-2 py-0.5 text-xs font-semibold" :class="row.decision === 'Shortlisted' ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-700'">{{ row.decision }}</span>
                <span v-else-if="row.eligibility === 'Eligible'" class="text-xs text-gray-500">Undecided</span>
              </td>
              <td class="px-2 py-2.5 align-top text-gray-400">
                <FeatherIcon :name="isOpen(row) ? 'chevron-up' : 'chevron-down'" class="h-4 w-4" />
              </td>
            </tr>
            <tr v-if="isOpen(row)" class="bg-gray-50/70">
              <td :colspan="columnCount" class="px-3 pb-4 pt-1 sm:px-6">
                <MemberBreakdown :row="row" :criteria="scoring.criteria" :max-total="scoring.max_total" />
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { FeatherIcon, FormControl } from 'frappe-ui'
import ScoreBar from './ScoreBar.vue'
import MemberBreakdown from './MemberBreakdown.vue'

const props = defineProps({
  scoring: { type: Object, required: true },
})

const FILTERS = [
  { label: 'All candidates', value: 'all' },
  { label: 'Eligible', value: 'eligible' },
  { label: 'Needs scores', value: 'needs' },
  { label: 'Undecided', value: 'undecided' },
  { label: 'Shortlisted', value: 'shortlisted' },
  { label: 'Not shortlisted', value: 'not_shortlisted' },
]
const SORTS = [
  { label: 'Average: high to low', value: 'avg_desc' },
  { label: 'Average: low to high', value: 'avg_asc' },
  { label: 'Application order', value: 'order' },
  { label: 'Name', value: 'name' },
]
const search = ref('')
const filter = ref('all')
const sort = ref('avg_desc')

const columnCount = computed(() => props.scoring.criteria.length + 6)
const rosterIds = computed(() => new Set(props.scoring.committee.map((m) => m.member)))
// Roster, plus anyone outside it who scored this row (staff, a recorded panel score).
function rosterSize(row) {
  return rosterIds.value.size + row.members.filter((m) => !rosterIds.value.has(m.member)).length
}
const eligible = computed(() => props.scoring.rows.filter((r) => r.eligibility === 'Eligible'))
const eligibleCount = computed(() => eligible.value.length)

const stats = computed(() => [
  { label: 'Applications', value: props.scoring.rows.length },
  { label: 'Eligible', value: eligibleCount.value },
  { label: 'Scored by every member', value: eligible.value.filter((r) => r.members.length >= rosterSize(r) && r.members.length).length, of: eligibleCount.value },
  { label: `Shortlisted (target 1:${props.scoring.ratio || '–'})`, value: props.scoring.rows.filter((r) => r.decision === 'Shortlisted').length, of: props.scoring.target || '–' },
])
const memberProgress = computed(() =>
  props.scoring.committee.map((m) => ({
    ...m,
    done: eligible.value.filter((r) => r.members.some((s) => s.member === m.member)).length,
  })),
)

const MATCH = {
  all: () => true,
  eligible: (r) => r.eligibility === 'Eligible',
  needs: (r) => r.eligibility === 'Eligible' && r.members.length < rosterSize(r),
  undecided: (r) => r.eligibility === 'Eligible' && !r.decision,
  shortlisted: (r) => r.decision === 'Shortlisted',
  not_shortlisted: (r) => r.decision === 'Not shortlisted',
}

const visible = computed(() => {
  const q = search.value.trim().toLowerCase()
  const rows = props.scoring.rows
    .map((r, i) => ({ ...r, position: i + 1 }))
    .filter((r) => MATCH[filter.value](r))
    .filter((r) => !q || `${r.candidate_name} ${r.application_id || ''}`.toLowerCase().includes(q))
  const avg = (r) => r.average?.total ?? -1 // unscored last when high to low
  const by = {
    avg_desc: (a, b) => avg(b) - avg(a) || a.position - b.position,
    avg_asc: (a, b) => (a.average ? a.average.total : Infinity) - (b.average ? b.average.total : Infinity) || a.position - b.position,
    order: (a, b) => a.position - b.position,
    name: (a, b) => (a.candidate_name || '').localeCompare(b.candidate_name || ''),
  }[sort.value]
  return rows.sort(by)
})

const open = reactive(new Set())
const isOpen = (row) => open.has(row.application)
function toggle(row) {
  if (open.has(row.application)) open.delete(row.application)
  else open.add(row.application)
}
</script>
