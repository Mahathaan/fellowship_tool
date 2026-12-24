<template>
  <Field :label="t('Pay into')" id="account" :hint="money.accounts.length ? '' : t('You can send claims without one. The finance team needs it to pay you.')">
    <SelectBox v-if="money.accounts.length" id="account" v-model="d.account" :options="accountOptions()" />
    <RouterLink to="/finance/account" class="new">{{ money.accounts.length ? t('Add another account') : t('Add bank account') }}</RouterLink>
  </Field>
</template>

<script setup>
import { watchEffect } from 'vue'
import Field from '../../components/form/Field.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import { money, accountOptions } from '../../lib/finance'
import { t } from '../../i18n'

const props = defineProps({ d: Object })
// An account corrected since this draft was started is replaced by a new one.
watchEffect(() => {
  if (money.accounts.length && !money.accounts.some((a) => a.name === props.d.account))
    props.d.account = (money.accounts.find((a) => a.is_default) || money.accounts[0]).name
})
</script>

<style scoped>
.new { align-self: flex-start; padding: 0.5rem 0; color: var(--primary); font-weight: 600; text-underline-offset: 3px; }
</style>
