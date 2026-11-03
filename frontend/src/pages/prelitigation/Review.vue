<template>
  <Answers :sections="sections" @edit="$emit('edit', $event)" />
</template>

<script setup>
import { computed } from 'vue'
import Answers from '../../components/form/Answers.vue'
import { STATUS } from './options'
import { labelOf } from '../awareness/options'
import { t, fmt, day } from '../../i18n'

const props = defineProps({ d: Object, steps: Array, ctx: Object })
defineEmits(['edit'])

const date = (v) => v && fmt(day(v), { day: 'numeric', month: 'short', year: 'numeric' })

const rows = computed(() => {
  const d = props.d
  return {
    request: [
      { label: t('Client'), value: d.client_name },
      { label: t('Support requested'), value: d.support_requested },
      { label: t('Partner organisation'), value: d.partner_organisation },
      { label: t('Date assistance was sought'), value: date(d.date_of_request) },
    ],
    action: [
      { label: t('What you did'), value: d.action_taken },
      { label: t('Documents'), value: (d.documents || []).map((f) => f.name).join(', ') },
      { label: t('Status'), value: t(labelOf(STATUS, d.status)) },
      { label: t('Follow-up'), value: d.follow_up_required === 'Yes'
        ? [t('Yes'), date(d.follow_up_date)].filter(Boolean).join(' · ')
        : d.follow_up_required && t('No') },
    ],
  }
})
const sections = computed(() => props.steps.map((s) => ({ ...s, rows: rows.value[s.step] })))
</script>
