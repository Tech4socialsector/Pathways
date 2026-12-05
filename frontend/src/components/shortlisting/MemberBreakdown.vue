<template>
  <!-- One candidate's scores by member, the average, and the panel's remarks. -->
  <div class="flex flex-col gap-3 pt-2">
    <p v-if="row.eligibility === 'Not Eligible'" class="text-sm text-red-700">
      Not eligible<template v-if="row.eligibility_reason">: {{ row.eligibility_reason }}</template>. Ineligible candidates are not scored.
    </p>
    <p v-else-if="!row.members.length" class="text-sm text-gray-600">No member has scored this candidate yet.</p>
    <div v-else class="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table class="min-w-full text-sm">
        <thead class="text-left text-xs text-gray-500">
          <tr class="border-b border-gray-100">
            <th class="px-3 py-2 font-semibold">Member</th>
            <th v-for="c in criteria" :key="c.criterion_label" class="px-3 py-2 text-right font-semibold">
              {{ c.criterion_label }} <span class="font-normal text-gray-400">/{{ fmt(c.max_score) }}</span>
            </th>
            <th class="px-3 py-2 text-right font-semibold">Total <span class="font-normal text-gray-400">/{{ fmt(maxTotal) }}</span></th>
            <th class="min-w-[12rem] px-3 py-2 font-semibold">Note</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="m in row.members" :key="m.member" class="border-b border-gray-100">
            <td class="px-3 py-2">
              <div class="font-medium text-gray-900">{{ m.member_name }}</div>
              <div v-if="m.panel" class="text-xs text-gray-500">Panel's common score</div>
            </td>
            <td v-for="c in criteria" :key="c.criterion_label" class="px-3 py-2 text-right tabular-nums text-gray-800">
              {{ m.scores[c.criterion_label] ?? '–' }}
            </td>
            <td class="px-3 py-2 text-right font-semibold tabular-nums text-gray-900">{{ fmt(m.total) }}</td>
            <td class="px-3 py-2 text-gray-600"><span class="line-clamp-2 whitespace-pre-line">{{ m.remarks || '' }}</span></td>
          </tr>
          <tr class="bg-brand-50/60 font-semibold text-brand-800">
            <td class="px-3 py-2">Average <span class="font-normal">({{ row.average.count }})</span></td>
            <td v-for="c in criteria" :key="c.criterion_label" class="px-3 py-2 text-right tabular-nums">
              {{ row.average.scores[c.criterion_label] ?? '–' }}
            </td>
            <td class="px-3 py-2 text-right tabular-nums">{{ fmt(row.average.total) }}</td>
            <td />
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="row.decision" class="text-sm">
      <div class="font-semibold text-gray-900">Panel decision: {{ row.decision }}</div>
      <div v-if="row.remarks" class="mt-0.5 whitespace-pre-line text-gray-700">Remarks: {{ row.remarks }}</div>
    </div>
    <RouterLink :to="`/applications/${row.application}`" class="self-start text-sm font-medium text-brand-700 hover:underline">
      Open application to score or decide
    </RouterLink>
  </div>
</template>

<script setup>
defineProps({
  row: { type: Object, required: true },
  criteria: { type: Array, default: () => [] },
  maxTotal: { type: Number, default: 0 },
})

function fmt(v) {
  return Math.round((Number(v) || 0) * 100) / 100
}
</script>
