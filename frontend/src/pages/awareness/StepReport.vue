<template>
  <Field :label="t('Date it was held')" id="date" required :hint="d.venue" :error="t(errors.date || '')">
    <DateBox id="date" v-model="d.date" :max="today" :aria-invalid="!!errors.date" />
  </Field>
  <StepOutcome :d="d" :errors="errors" />
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import DateBox from '../../components/form/DateBox.vue'
import StepOutcome from './StepOutcome.vue'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
</script>
