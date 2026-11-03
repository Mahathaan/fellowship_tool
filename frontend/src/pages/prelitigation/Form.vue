<template>
  <Wizard kind="prelitigation" :eyebrow="t('Pre-litigation support')" :steps-for="stepsFor" :blank="blankDraft"
    :check="check" :to-entry="toEntry" :review="Review" :ctx="ctx" />
</template>

<script setup>
import Wizard from '../../components/form/Wizard.vue'
import StepRequest from './StepRequest.vue'
import StepAction from './StepAction.vue'
import Review from './Review.vue'
import { blankDraft, check, toDoc } from './options'
import { partnerList } from '../../lib/lists'
import { session } from '../../session'
import { t } from '../../i18n'

const ctx = { partners: partnerList(), fellowName: session.user.full_name }

const stepsFor = () => [
  { step: 'request', title: t('The request'), component: StepRequest },
  { step: 'action', title: t('Action taken'), component: StepAction },
]

// The first document fills the record's Attach field; any others stay attached to it.
const toEntry = (d) => ({
  doctype: 'Pre Litigation Support',
  doc: toDoc(d, session.user.user),
  files: d.documents.map((f) => ({ field: 'supporting_documents', key: f.key, name: f.name })),
  done: {},
})
</script>
