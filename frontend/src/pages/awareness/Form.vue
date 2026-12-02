<template>
  <Wizard kind="awareness" :eyebrow="t(manager ? 'Plan a session' : 'Awareness session')" :steps-for="stepsFor" :blank="blank" :check="check"
    :to-entry="toEntry" :review="Review" :ctx="ctx" />
</template>

<script setup>
import { onMounted, ref } from 'vue'
import Wizard from '../../components/form/Wizard.vue'
import StepDetails from './StepDetails.vue'
import StepScope from './StepScope.vue'
import StepOutcome from './StepOutcome.vue'
import StepDocs from './StepDocs.vue'
import Review from './Review.vue'
import { blankDraft, check, toDoc } from './options'
import { partnerList } from '../../lib/lists'
import { loadFormOptions } from '../../lib/formOptions'
import { session } from '../../session'
import { office } from '../../api'
import { t } from '../../i18n'

const STEPS = [
  { step: 'details', title: 'Session details', component: StepDetails },
  { step: 'scope', title: 'Scope of engagement', component: StepScope },
  { step: 'outcome', title: 'Outcome and feedback', component: StepOutcome },
  { step: 'docs', title: 'Documentation', component: StepDocs },
]

// A State Manager plans sessions for the fellows of their state, or for a resource person.
const manager = session.user.role === 'State Manager'
const runners = ref([])
const ctx = { partners: partnerList(), fellowName: session.user.full_name, manager, runners }
const blank = () => ({ ...blankDraft(), held: manager ? 'no' : '' })
onMounted(() => {
  loadFormOptions()
  if (manager) office('fellows').then((r) => (runners.value = r.fellows.map((f) => ({ value: f.user, label: f.full_name })))).catch(() => {})
})

// A planned session stops after its scope; the outcome comes once it is held.
const stepsFor = (d) => (d.held === 'no' ? STEPS.slice(0, 2) : STEPS).map((s) => ({ ...s, title: t(s.title) }))

function toEntry(d) {
  const held = d.held === 'yes'
  const files = held
    ? [['photos', d.photos], ['feedback_videos', d.feedback_videos], ['attendance_sheet', d.attendance_sheet]]
        .flatMap(([field, list]) => list.map((f) => ({ field, key: f.key, name: f.name })))
    : []
  return { doctype: 'LLP Session', doc: toDoc(d, session.user.user, manager ? session.user.state : ''), files, done: { planned: held ? undefined : 1 } }
}
</script>
