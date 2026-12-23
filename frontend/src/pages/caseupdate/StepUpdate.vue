<template>
  <Field :label="t('Case')" id="case" required :error="t(errors.onboarding || '')">
    <CasePicker id="case" v-model="d.onboarding" :cases="ctx.cases.value" :invalid="!!errors.onboarding" />
  </Field>
  <Field :label="t('Hearing date')" id="hearing" required :error="t(errors.hearing_date || '')">
    <div class="with-icon">
      <input id="hearing" v-model="d.hearing_date" type="date" class="box" :max="today" :aria-invalid="!!errors.hearing_date" />
      <Icon name="calendar" />
    </div>
  </Field>
  <Field :label="t('What happened in court?')" id="happened" required :error="t(errors.update_comment || '')">
    <textarea id="happened" v-model="d.update_comment" class="box" :aria-invalid="!!errors.update_comment"></textarea>
  </Field>
  <Field :label="t('Next date')" id="next" :hint="t('Leave empty if the court gave none.')" :error="t(errors.next_date || '')">
    <div class="with-icon">
      <input id="next" v-model="d.next_date" type="date" class="box" :min="d.hearing_date" :aria-invalid="!!errors.next_date" />
      <Icon name="calendar" />
    </div>
  </Field>
  <Field :label="t('Have you told the client?')" id="told" group>
    <Choices v-model="d.client_informed" name="told" pair :options="[{ value: 'Yes', label: t('Yes') }, { value: 'No', label: t('No') }]" />
  </Field>
  <Field :label="t('Documents')" id="documents" group>
    <Files v-model="d.documents" accept="image/*,application/pdf" :action="t('Add documents')" :hint="t('For example: the order sheet')" />
  </Field>
</template>

<script setup>
import { watch } from 'vue'
import Field from '../../components/form/Field.vue'
import Files from '../../components/form/Files.vue'
import Choices from '../../components/form/Choices.vue'
import CasePicker from '../../components/form/CasePicker.vue'
import Icon from '../../components/Icon.vue'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')

// The case already knows its last hearing date; start from it once that day has come.
watch([() => props.d.onboarding, () => props.ctx.cases.value], () => {
  const c = props.ctx.cases.value.find((x) => x.name === props.d.onboarding)
  if (c?.hearing && c.hearing <= today && !props.d.hearing_date) props.d.hearing_date = c.hearing
}, { immediate: true })
</script>
