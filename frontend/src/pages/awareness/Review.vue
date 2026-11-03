<template>
  <section v-for="s in sections" :key="s.step" class="block">
    <div class="head">
      <h2 class="section-title">{{ s.title }}</h2>
      <button type="button" class="link" @click="$emit('edit', s.step)">{{ t('Edit') }}<span class="sr"> {{ s.title }}</span></button>
    </div>
    <dl>
      <div v-for="r in s.rows" :key="r.label">
        <dt>{{ r.label }}</dt>
        <dd>{{ r.value || t('None') }}</dd>
      </div>
    </dl>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { FOLLOW_UP, labelOf } from './options'
import { formOptions } from '../../lib/formOptions'
import { t, fmt, day } from '../../i18n'

const props = defineProps({ d: Object, steps: Array })
defineEmits(['edit'])

const count = (files, one, many) => (files.length ? t(files.length === 1 ? one : many, files.length) : '')
const other = (value, list, text) => (value === 'Other' ? text : t(labelOf(list, value)))

const all = computed(() => {
  const d = props.d
  return {
    details: [
      { label: t('Session'), value: d.held === 'yes' ? t('Held') : t('Planned') },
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
      { label: t('Attendees'), value: d.number_of_attendees },
      { label: t('Follow-up'), value: d.follow_up_required === 'Yes'
        ? t('Yes: {0}', other(d.follow_up_steps, FOLLOW_UP, d.follow_up_steps_other).toLowerCase())
        : d.follow_up_required && t(d.follow_up_required) },
      { label: t('Systemic issues'), value: d.systemic_issues },
    ],
    docs: [
      { label: t('Photos'), value: count(d.photos, '{0} photo', '{0} photos') },
      { label: t('Attendance sheet'), value: count(d.attendance_sheet, '{0} photo', '{0} photos') },
      { label: t('Feedback videos'), value: count(d.feedback_videos, '{0} video', '{0} videos') },
    ],
  }
})
const sections = computed(() => props.steps.map((s) => ({ ...s, rows: all.value[s.step] })))
</script>

<style scoped>
.block { display: flex; flex-direction: column; gap: 0.75rem; }
.head { display: flex; align-items: center; justify-content: space-between; }
.head .link { padding: 0.5rem 0; min-height: 0; }
dl { margin: 0; padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.75rem; line-height: 1.4; }
dt { font-size: 0.875rem; color: var(--muted-foreground); }
dd { margin: 2px 0 0; font-weight: 600; white-space: pre-line; overflow-wrap: anywhere; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
