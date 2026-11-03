<template>
  <Answers :sections="sections" @edit="$emit('edit', $event)" />
</template>

<script setup>
import { computed } from 'vue'
import Answers from '../../components/form/Answers.vue'
import { MODE } from './options'
import { labelOf } from '../awareness/options'
import { formOptions } from '../../lib/formOptions'
import { t, fmt, day } from '../../i18n'

const props = defineProps({ d: Object, steps: Array, ctx: Object })
defineEmits(['edit'])

const date = (v) => v && fmt(day(v), { day: 'numeric', month: 'short', year: 'numeric' })
const names = (list) => list.map((f) => f.name).join(', ')

const rows = computed(() => {
  const d = props.d
  const district = props.ctx.districts.value.find((x) => x.name === d.district)
  return {
    allotment: [
      { label: t('Client'), value: d.client_name },
      { label: t('Date of allotment'), value: date(d.date_of_allotment) },
      { label: t('Case referred by'), value: d.case_referred_by },
      { label: t('District'), value: [district?.district_name || d.district, d.block_location].filter(Boolean).join(' · ') },
      { label: t('Mode of interaction'), value: d.mode_of_interaction === 'Other' ? d.mode_other : t(labelOf(MODE, d.mode_of_interaction)) },
    ],
    court: [
      { label: t('Case type'), value: d.case_type === 'Other' ? d.case_type_other : labelOf(formOptions.case_type, d.case_type) },
      { label: t('CNR number'), value: d.cnr_number.toUpperCase() },
      { label: t('Court / jurisdiction'), value: d.court_name },
      { label: t('Parties'), value: d.parties },
      { label: t('Stage of the case'), value: d.case_stage },
      { label: t('Next hearing'), value: date(d.next_hearing_date) },
    ],
    documents: [
      { label: t('Documents collected'), value: names(d.documents) },
      { label: t('Consent form'), value: names(d.consent_form) },
      { label: t('Vakalatnama'), value: names(d.vakalatnama) },
    ],
  }
})
const sections = computed(() => props.steps.map((s) => ({ ...s, rows: rows.value[s.step] })))
</script>
