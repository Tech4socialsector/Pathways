<template>
  <!-- The committee's scores for one candidate: average per criterion, then
       each member's total, then who has not scored yet. -->
  <div class="flex flex-col gap-3 text-sm">
    <div v-if="average" class="rounded-lg border border-gray-200">
      <div class="flex items-center justify-between gap-3 border-b border-gray-100 px-3 py-2.5">
        <span class="font-semibold text-gray-900">Average</span>
        <span class="text-xs text-gray-500">{{ scoredCount }} of {{ rosterCount }} member{{ rosterCount === 1 ? '' : 's' }} scored</span>
      </div>
      <div class="flex flex-col gap-2 px-3 py-2.5">
        <div v-for="c in criteria" :key="c.criterion_label" class="grid grid-cols-[minmax(0,1fr)_9rem] items-center gap-3">
          <span class="truncate text-gray-700" :title="c.criterion_label">{{ c.criterion_label }}</span>
          <ScoreBar :value="average.scores[c.criterion_label]" :max="c.max_score" :label="`Average ${c.criterion_label}`" />
        </div>
        <div class="grid grid-cols-[minmax(0,1fr)_9rem] items-center gap-3 border-t border-gray-100 pt-2">
          <span class="font-semibold text-gray-900">Total</span>
          <ScoreBar :value="average.total" :max="maxTotal" label="Average total" strong />
        </div>
      </div>
    </div>
    <p v-else class="rounded-lg bg-gray-50 px-3 py-2.5 text-gray-600">No member has scored this candidate yet.</p>

    <ul v-if="members.length || pending.length" class="flex flex-col divide-y divide-gray-100 rounded-lg border border-gray-200">
      <li v-for="m in members" :key="m.member" class="flex items-center gap-3 px-3 py-2">
        <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-50 text-xs font-bold text-brand-700">{{ initial(m.member_name) }}</span>
        <div class="min-w-0 flex-1">
          <div class="truncate font-medium text-gray-900">
            {{ m.member_name }}<span v-if="m.member === currentUser" class="font-normal text-gray-500"> (you)</span>
          </div>
          <div v-if="m.panel" class="text-xs text-gray-500">Panel's common score, recorded before members scored separately</div>
        </div>
        <div class="w-36 shrink-0"><ScoreBar :value="m.total" :max="maxTotal" :label="`${m.member_name} total`" /></div>
      </li>
      <li v-for="p in pending" :key="p.member" class="flex items-center gap-3 px-3 py-2 text-gray-500">
        <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-dashed border-gray-300 text-xs">{{ initial(p.member_name) }}</span>
        <span class="min-w-0 flex-1 truncate">{{ p.member_name }}<template v-if="p.member === currentUser"> (you)</template></span>
        <span class="shrink-0 text-xs">Not scored yet</span>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import ScoreBar from './ScoreBar.vue'

const props = defineProps({
  criteria: { type: Array, default: () => [] },
  average: { type: Object, default: null },
  members: { type: Array, default: () => [] },
  committeeMembers: { type: Array, default: () => [] },
  currentUser: { type: String, default: '' },
})

const maxTotal = computed(() => props.criteria.reduce((sum, c) => sum + (Number(c.max_score) || 0), 0))
const scored = computed(() => new Set(props.members.map((m) => m.member)))
const pending = computed(() => props.committeeMembers.filter((m) => !scored.value.has(m.member)))
const scoredCount = computed(() => props.members.length)
// Scores can come from outside the roster (a recorded panel score, staff).
const rosterCount = computed(() => props.members.length + pending.value.length)

function initial(name) {
  return (name || '?').trim().charAt(0).toUpperCase()
}
</script>
