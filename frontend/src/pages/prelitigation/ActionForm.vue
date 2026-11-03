<!-- After a State Manager approves a request: what the fellow did about it. Writes
     onto the same record, through the outbox, so it works without signal too. -->
<template>
  <Wizard kind="prelitigation-action" :eyebrow="t('Pre-litigation support')" :steps-for="stepsFor" :blank="blank"
    :check="check" :to-entry="toEntry" :review="Review" :ctx="ctx" />
</template>

<script setup>
import { reactive } from 'vue'
import { useRoute } from 'vue-router'
import Wizard from '../../components/form/Wizard.vue'
import StepAction from './StepAction.vue'
import Review from './Review.vue'
import { blankAction, check, toActionDoc } from './options'
import { t } from '../../i18n'

const route = useRoute()
const blank = () => blankAction(route.query.request || '')
const ctx = reactive({})

const stepsFor = () => [{ step: 'action', title: t('Action taken'), component: StepAction }]

// The first document fills the record's Attach field; any others stay attached to it.
const toEntry = (d) => ({
  doctype: 'Pre Litigation Support',
  name: d.request,
  update: true,
  doc: toActionDoc(d),
  files: d.documents.map((f) => ({ field: 'supporting_documents', key: f.key, name: f.name })),
  done: {},
})
</script>
