<!-- One page, straight to Submit: the design has no review step for this form. -->
<template>
  <Wizard kind="activity" :eyebrow="t('Additional activity')" :intro="t('For events that are not an awareness session.')"
    direct :steps-for="stepsFor" :blank="blankDraft" :check="check" :to-entry="toEntry" :ctx="ctx" />
</template>

<script setup>
import { onMounted } from 'vue'
import Wizard from '../../components/form/Wizard.vue'
import StepActivity from './StepActivity.vue'
import { blankDraft, check, toDoc } from './options'
import { partnerList } from '../../lib/lists'
import { loadFormOptions } from '../../lib/formOptions'
import { session } from '../../session'
import { t } from '../../i18n'

const ctx = { partners: partnerList() }
onMounted(loadFormOptions)

const stepsFor = () => [{ step: 'activity', title: t('Log an activity'), component: StepActivity }]

// The first file fills the session's photo field; the rest stay attached to it.
const toEntry = (d) => ({
  doctype: 'LLP Session',
  doc: toDoc(d, session.user.user),
  files: d.files.map((f) => ({ field: 'photos', key: f.key, name: f.name })),
  done: {},
})
</script>
