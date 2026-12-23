<!-- After a planned session is held: what happened, written onto the same record
     through the outbox, so it works without signal too. -->
<template>
  <Wizard kind="awareness-report" :eyebrow="title" :steps-for="stepsFor" :blank="blank" :check="check"
    :to-entry="toEntry" :review="Review" :ctx="{}" />
</template>

<script setup>
import { useRoute } from 'vue-router'
import Wizard from '../../components/form/Wizard.vue'
import StepReport from './StepReport.vue'
import StepDocs from './StepDocs.vue'
import Review from './Review.vue'
import { blankReport, checkReport, toReportDoc } from './options'
import { t } from '../../i18n'

const { session = '', venue = '', date = '' } = useRoute().query
const title = t('Report this session')
const today = new Date().toLocaleDateString('en-CA')
// Held on the planned day unless the fellow says otherwise; a day still to come cannot be reported.
const blank = () => blankReport(session, venue, date && date <= today ? date : '')
const check = (step, d) => checkReport(step, d, today)

const stepsFor = () => [
  { step: 'outcome', title: t('Outcome and feedback'), component: StepReport },
  { step: 'docs', title: t('Documentation'), component: StepDocs },
]

const toEntry = (d) => ({
  doctype: 'LLP Session',
  name: d.session,
  update: true,
  doc: toReportDoc(d),
  files: [['photos', d.photos], ['feedback_videos', d.feedback_videos], ['attendance_sheet', d.attendance_sheet]]
    .flatMap(([field, list]) => list.map((f) => ({ field, key: f.key, name: f.name }))),
  done: {},
})
</script>
