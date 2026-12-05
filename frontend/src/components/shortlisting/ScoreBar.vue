<template>
  <!-- A score against its best possible score: value, then a thin bar. -->
  <div class="flex min-w-0 items-center gap-2" :title="label">
    <span class="shrink-0 tabular-nums" :class="strong ? 'text-sm font-bold text-gray-900' : 'text-sm text-gray-800'">
      <template v-if="hasValue">{{ fmt(value) }}<span class="font-normal text-gray-400">/{{ fmt(max) }}</span></template>
      <span v-else class="text-gray-400">–</span>
    </span>
    <div
      class="h-1.5 min-w-[2.5rem] flex-1 overflow-hidden rounded-full bg-gray-100"
      role="meter"
      :aria-valuenow="hasValue ? value : undefined"
      aria-valuemin="0"
      :aria-valuemax="max"
      :aria-label="label"
    >
      <div v-if="hasValue" class="h-full rounded-full" :class="tone" :style="{ width: `${pct}%` }" />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: Number, default: null },
  max: { type: Number, default: 0 },
  label: { type: String, default: '' },
  strong: { type: Boolean, default: false },
})

const hasValue = computed(() => props.value !== null && props.value !== undefined && !Number.isNaN(props.value))
const pct = computed(() => (props.max > 0 ? Math.min(100, Math.max(0, (props.value / props.max) * 100)) : 0))
// High / middle / low thirds of the best score.
const tone = computed(() => (pct.value >= 67 ? 'bg-green-600' : pct.value >= 34 ? 'bg-amber-500' : 'bg-red-500'))

function fmt(v) {
  return Math.round((Number(v) || 0) * 100) / 100
}
</script>
