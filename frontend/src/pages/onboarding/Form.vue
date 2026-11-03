<template>
  <Wizard kind="onboarding" :eyebrow="t('New client onboarding')" :steps-for="stepsFor" :blank="blankDraft"
    :check="check" :to-entry="toEntry" :review="Review" :ctx="ctx" />
</template>

<script setup>
import { onMounted } from 'vue'
import Wizard from '../../components/form/Wizard.vue'
import StepAllotment from './StepAllotment.vue'
import StepCourt from './StepCourt.vue'
import StepDocs from './StepDocs.vue'
import Review from './Review.vue'
import { blankDraft, check, toDoc } from './options'
import { partnerList, cachedList } from '../../lib/lists'
import { loadFormOptions } from '../../lib/formOptions'
import { session } from '../../session'
import { t } from '../../i18n'

const state = session.user.state
const ctx = {
  partners: partnerList(),
  districts: cachedList(`districts:${state}`, 'District', ['name', 'district_name'], state ? { state } : null),
  fellowName: session.user.full_name,
}

// Case types are kept by Nyaaya in the desk (Case Type); the last list seen works offline.
onMounted(loadFormOptions)

const stepsFor = () => [
  { step: 'allotment', title: t('Case allotment'), component: StepAllotment },
  { step: 'court', title: t('Court details'), component: StepCourt },
  { step: 'documents', title: t('Documents'), component: StepDocs },
]

// The DocType stores each paper as a link; the first file of each kind fills its
// field and every file stays attached to the record.
const toEntry = (d) => ({
  doctype: 'New Client Onboarding',
  doc: toDoc(d, session.user.user),
  files: [
    ['case_documents_url', d.documents],
    ['consent_form_url', d.consent_form],
    ['vakalatnama_url', d.vakalatnama],
  ].flatMap(([field, list]) => list.map((f) => ({ field, key: f.key, name: f.name }))),
  done: {},
})
</script>
