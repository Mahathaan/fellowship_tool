<template>
  <Wizard kind="counselling" :eyebrow="t('Client counselling')" :steps-for="stepsFor" :blank="blankDraft" :check="check"
    :to-entry="toEntry" :review="Review" :ctx="ctx" />
</template>

<script setup>
import Wizard from '../../components/form/Wizard.vue'
import StepDetails from './StepDetails.vue'
import StepAdvice from './StepAdvice.vue'
import Review from './Review.vue'
import { blankDraft, check, toDoc } from './options'
import { partnerList } from '../../lib/lists'
import { session } from '../../session'
import { t } from '../../i18n'

const ctx = { partners: partnerList(), fellowName: session.user.full_name }

const stepsFor = () => [
  { step: 'details', title: t('Counselling details'), component: StepDetails },
  { step: 'advice', title: t('What you discussed'), component: StepAdvice },
]

const toEntry = (d) => ({ doctype: 'Client Counselling', doc: toDoc(d, session.user.user), files: [], done: {} })
</script>
