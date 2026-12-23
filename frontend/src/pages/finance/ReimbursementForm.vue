<template>
  <Wizard kind="reimbursement" :eyebrow="t('Finance')" :intro="intro" :steps-for="steps" :blank="() => blankClaim(account)" :check="checkClaim"
    :to-entry="claimEntry" direct />
</template>

<script setup>
import { onMounted } from 'vue'
import Wizard from '../../components/form/Wizard.vue'
import StepClaim from './StepClaim.vue'
import { blankClaim, checkClaim, claimEntry } from './options'
import { money, loadMine, loadRecords } from '../../lib/finance'
import { session } from '../../session'
import { t } from '../../i18n'

const account = money.accounts.find((a) => a.is_default)?.name || ''
const intro = session.user.role === 'State Manager' ? t('The central team approves it, then the finance team pays.') : t('Your state manager approves it, then the finance team pays.')
const steps = () => [{ step: 'claim', title: t('Claim a reimbursement'), component: StepClaim }]
onMounted(() => {
  loadMine().catch(() => {})
  loadRecords().catch(() => {})
})
</script>
