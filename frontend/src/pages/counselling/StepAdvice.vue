<template>
  <Field :label="t('What is the problem?')" id="problem" required :error="t(errors.subject_matter || '')">
    <textarea id="problem" v-model="d.subject_matter" class="box" :aria-invalid="!!errors.subject_matter"></textarea>
  </Field>
  <Field :label="t('Advice given')" id="advice" required :error="t(errors.advice_given || '')">
    <textarea id="advice" v-model="d.advice_given" class="box" :aria-invalid="!!errors.advice_given"></textarea>
  </Field>
  <Field :label="t('What happens next?')" id="next" required group :error="t(errors.next || '')">
    <Choices v-model="d.next" name="next" :options="NEXT.map((o) => ({ value: o.value, label: t(o.label) }))" />
  </Field>
  <Field v-if="d.next && d.next !== 'none'" :label="t('Follow-up date')" id="follow-date">
    <div class="with-icon">
      <input id="follow-date" v-model="d.follow_up_date" type="date" class="box" :min="today" />
      <Icon name="calendar" />
    </div>
  </Field>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import Icon from '../../components/Icon.vue'
import { NEXT } from './options'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
</script>
