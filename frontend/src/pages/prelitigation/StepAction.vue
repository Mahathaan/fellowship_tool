<template>
  <Field :label="t('What did you do?')" id="action" required :error="t(errors.action_taken || '')">
    <textarea id="action" v-model="d.action_taken" class="box" :aria-invalid="!!errors.action_taken"></textarea>
  </Field>

  <Field :label="t('Supporting documents')" id="documents" group>
    <Files v-model="d.documents" accept="image/*,application/pdf" :action="t('Add documents')"
      :hint="t('For example: copy of the FIR or legal notice')" />
  </Field>

  <Field :label="t('Status')" id="status" required group :error="t(errors.status || '')">
    <Choices v-model="d.status" name="status" :options="local(STATUS)" />
  </Field>

  <Field :label="t('Follow-up required')" id="follow" group>
    <Choices v-model="d.follow_up_required" name="follow" pair :options="local(YES_NO)" />
  </Field>
  <div v-if="d.follow_up_required === 'Yes'" class="reveal">
    <Field :label="t('Follow-up date')" id="follow-date">
      <div class="with-icon">
        <input id="follow-date" v-model="d.follow_up_date" type="date" class="box" :min="today" />
        <Icon name="calendar" />
      </div>
    </Field>
  </div>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Files from '../../components/form/Files.vue'
import Choices from '../../components/form/Choices.vue'
import Icon from '../../components/Icon.vue'
import { STATUS, YES_NO } from './options'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
const local = (list) => list.map((o) => ({ value: o.value, label: t(o.label) }))
</script>
