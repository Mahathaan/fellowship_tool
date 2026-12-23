<template>
  <Field :label="t('Date it was held')" id="date" required :hint="d.venue" :error="t(errors.date || '')">
    <div class="with-icon">
      <input id="date" v-model="d.date" type="date" class="box" :max="today" :aria-invalid="!!errors.date" />
      <Icon name="calendar" />
    </div>
  </Field>
  <StepOutcome :d="d" :errors="errors" />
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Icon from '../../components/Icon.vue'
import StepOutcome from './StepOutcome.vue'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
</script>
