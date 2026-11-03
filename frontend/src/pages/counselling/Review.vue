<template>
  <Answers :sections="sections" @edit="$emit('edit', $event)" />
</template>

<script setup>
import { computed } from 'vue'
import Answers from '../../components/form/Answers.vue'
import { MODE, NEXT } from './options'
import { labelOf } from '../awareness/options'
import { t, fmt, day } from '../../i18n'

const props = defineProps({ d: Object, steps: Array, ctx: Object })
defineEmits(['edit'])

const rows = computed(() => {
  const d = props.d
  return {
    details: [
      { label: t('Client'), value: d.client_name },
      { label: t('Date'), value: d.date_of_counselling && fmt(day(d.date_of_counselling), { day: 'numeric', month: 'short', year: 'numeric' }) },
      { label: t('Partner organisation'), value: d.partner_organisation },
      { label: t('Venue / location'), value: d.venue_location === 'Other' ? d.venue_other : d.venue_location },
      { label: t('Mode of interaction'), value: d.mode_of_interaction === 'Other' ? d.mode_other : t(labelOf(MODE, d.mode_of_interaction)) },
    ],
    advice: [
      { label: t('Problem'), value: d.subject_matter },
      { label: t('Advice given'), value: d.advice_given },
      { label: t('Next'), value: [t(labelOf(NEXT, d.next)), d.follow_up_date && fmt(day(d.follow_up_date), { day: 'numeric', month: 'short' })].filter(Boolean).join(' · ') },
    ],
  }
})
const sections = computed(() => props.steps.map((s) => ({ ...s, rows: rows.value[s.step] })))
</script>
