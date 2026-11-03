<template>
  <section class="request" :aria-label="t('The request')">
    <strong>{{ d.client_name || t('Approved request') }}</strong>
    <span v-if="d.support_requested">{{ d.support_requested }}</span>
  </section>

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
import { onMounted } from 'vue'
import { STATUS, YES_NO } from './options'
import { call } from '../../api'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })

// Show which request this is. Kept on the draft, so it still shows with no signal.
onMounted(async () => {
  if (!props.d.request || props.d.client_name) return
  try {
    const r = await call('frappe.client.get_value', {
      doctype: 'Pre Litigation Support',
      filters: props.d.request,
      fieldname: ['client_name', 'support_requested'],
    })
    Object.assign(props.d, { client_name: r.client_name, support_requested: r.support_requested })
  } catch {}
})
const today = new Date().toLocaleDateString('en-CA')
const local = (list) => list.map((o) => ({ value: o.value, label: t(o.label) }))
</script>

<style scoped>
.request {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 1rem;
  border-radius: 0.625rem;
  background: var(--muted);
}
.request span { color: var(--muted-foreground); font-size: 0.9375rem; }
</style>
