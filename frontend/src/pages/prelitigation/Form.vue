<template>
  <Wizard kind="prelitigation" :eyebrow="t('Pre-litigation support')" :steps-for="stepsFor" :blank="blankDraft"
    :check="check" :to-entry="toEntry" :review="Review" :ctx="ctx" />
</template>

<script setup>
import Wizard from '../../components/form/Wizard.vue'
import StepRequest from './StepRequest.vue'
import Review from './Review.vue'
import { blankDraft, check, toDoc } from './options'
import { partnerList } from '../../lib/lists'
import { session } from '../../session'
import { t } from '../../i18n'

const ctx = { partners: partnerList(), fellowName: session.user.full_name }

// One step: the request goes to the State Manager. What the fellow did is added
// after approval, in ActionForm.
const stepsFor = () => [{ step: 'request', title: t('The request'), component: StepRequest }]

const toEntry = (d) => ({ doctype: 'Pre Litigation Support', doc: toDoc(d, session.user.user), files: [], done: {} })
</script>
