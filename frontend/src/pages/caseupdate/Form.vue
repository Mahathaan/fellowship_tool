<!-- What happened at a hearing. Written in court, so it works without signal. -->
<template>
  <Wizard kind="case-update" :eyebrow="t('Case in court')" :intro="t('The next date moves the case and its calendar entry.')" :steps-for="steps"
    :blank="blank" :check="checkUpdate" :to-entry="updateEntry(session.user.user)" :ctx="ctx" direct />
</template>

<script setup>
import { useRoute } from 'vue-router'
import Wizard from '../../components/form/Wizard.vue'
import StepUpdate from './StepUpdate.vue'
import { blankUpdate, checkUpdate, updateEntry } from './options'
import { useCases } from '../../lib/cases'
import { session } from '../../session'
import { t } from '../../i18n'

const route = useRoute()
const first = route.query.case || ''
const blank = () => blankUpdate(first)
const ctx = { cases: useCases() }
const steps = () => [{ step: 'update', title: t('Case update'), component: StepUpdate }]
</script>
