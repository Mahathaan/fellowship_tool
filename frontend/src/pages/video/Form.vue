<!-- One page, straight to Submit, as in the design. -->
<template>
  <Wizard kind="video" :eyebrow="t('Video or audio')" :intro="t(&quot;Nyaaya's team will review it. Explainers and audio go on to the editor.&quot;)"
    direct :steps-for="stepsFor" :blank="blankDraft" :check="check" :to-entry="toEntry" :ctx="{}" />
</template>

<script setup>
import { onMounted } from 'vue'
import Wizard from '../../components/form/Wizard.vue'
import StepVideo from './StepVideo.vue'
import { blankDraft, check, toDoc } from './options'
import { loadFormOptions } from '../../lib/formOptions'
import { session } from '../../session'
import { t } from '../../i18n'

onMounted(loadFormOptions)

const stepsFor = () => [{ step: 'video', title: t('Upload a video or audio'), component: StepVideo }]
const toEntry = (d) => ({ doctype: 'Video Documentation', doc: toDoc(d, session.user.user), files: [], done: {} })
</script>
