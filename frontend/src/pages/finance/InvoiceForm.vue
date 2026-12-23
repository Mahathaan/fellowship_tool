<template>
  <Wizard kind="invoice" :eyebrow="t('Finance')" :intro="intro" :steps-for="steps" :blank="() => blankInvoice(account)" :check="checkInvoice"
    :to-entry="invoiceEntry" direct />
</template>

<script setup>
import { onMounted } from 'vue'
import Wizard from '../../components/form/Wizard.vue'
import StepInvoice from './StepInvoice.vue'
import { blankInvoice, checkInvoice, invoiceEntry } from './options'
import { money, loadMine } from '../../lib/finance'
import { session } from '../../session'
import { t } from '../../i18n'

const account = money.accounts.find((a) => a.is_default)?.name || ''
const intro = session.user.role === 'State Manager' ? t('The central team approves it, then the finance team pays.') : t('Your state manager approves it, then the finance team pays.')
const steps = () => [{ step: 'invoice', title: t('Add invoice'), component: StepInvoice }]
onMounted(() => loadMine().catch(() => {}))
</script>
