<template>
  <Answers :sections="sections" @edit="$emit('edit', $event)" />
</template>

<script setup>
import { computed } from 'vue'
import Answers from '../../components/form/Answers.vue'
import { FOLLOW_UP, RESOURCE, labelOf } from './options'
import { formOptions } from '../../lib/formOptions'
import { t, fmt, day } from '../../i18n'

const props = defineProps({ d: Object, steps: Array, ctx: Object })
defineEmits(['edit'])

const count = (files, one, many) => (files.length ? t(files.length === 1 ? one : many, files.length) : '')
const other = (value, list, text) => (value === 'Other' ? text : t(labelOf(list, value)))

const all = computed(() => {
  const d = props.d
  return {
    details: [
      { label: t('Session'), value: d.held === 'yes' ? t('Held') : t('Planned') },
      ...(props.ctx.manager ? [{ label: t('Who is running it'), value: d.runner === RESOURCE ? d.resource_person : d.runner ? props.ctx.runners.value.find((r) => r.value === d.runner)?.label : t('Me') }] : []),
      { label: t('Partner organisation'), value: d.partner_organisation },
      { label: t('Point of contact'), value: d.point_of_contact },
      { label: t('Date and venue'), value: [d.date && fmt(day(d.date), { day: 'numeric', month: 'short', year: 'numeric' }), d.venue].filter(Boolean).join(' · ') },
      { label: t('Topic'), value: d.topic },
    ],
    scope: [
      { label: t('Kind of engagement'), value: other(d.kind_of_engagement, formOptions.kind_of_engagement, d.kind_of_engagement_other) },
      { label: t(`Participants' profile`), value: other(d.participants_profile, formOptions.participants_profile, d.participants_profile_other) },
    ],
    outcome: [
      ...(d.session ? [{ label: t('Date it was held'), value: d.date && fmt(day(d.date), { day: 'numeric', month: 'short', year: 'numeric' }) }] : []),
      { label: t('Attendees'), value: d.number_of_attendees },
      { label: t('Follow-up'), value: d.follow_up_required === 'Yes'
        ? t('Yes: {0}', other(d.follow_up_steps, FOLLOW_UP, d.follow_up_steps_other).toLowerCase())
        : d.follow_up_required && t(d.follow_up_required) },
      { label: t('Systemic issues'), value: d.systemic_issues },
    ],
    docs: [
      { label: t('Photos'), value: count(d.photos, '{0} photo', '{0} photos') },
      { label: t('Attendance sheet'), value: count(d.attendance_sheet, '{0} photo', '{0} photos') },
      { label: t('Participant feedback'), value: count(d.feedback_videos, '{0} file', '{0} files') },
    ],
  }
})
const sections = computed(() => props.steps.map((s) => ({ ...s, rows: all.value[s.step] })))
</script>
