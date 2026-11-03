<template>
  <Field :label="t('Fellow')" id="fellow" :hint="t('Filled automatically')">
    <input id="fellow" class="box" :value="ctx.fellowName" readonly />
  </Field>

  <Field :label="t('Client')" id="client" required :error="t(errors.client || '')">
    <ClientPicker id="client" ref="picker" v-model="d.client" :invalid="!!errors.client" />
  </Field>

  <Field :label="t('Support requested')" id="support" required :error="t(errors.support_requested || '')"
    :hint="t('For example: help file an FIR, draft a legal notice, mediation.')">
    <textarea id="support" v-model="d.support_requested" class="box" :aria-invalid="!!errors.support_requested"></textarea>
  </Field>

  <Field :label="t('Partner organisation')" id="partner">
    <SelectBox id="partner" v-model="d.partner_organisation" :placeholder="t('None')"
      :options="ctx.partners.value.map((p) => ({ value: p, label: p }))" />
  </Field>

  <Field :label="t('Date assistance was sought')" id="date" required :error="t(errors.date_of_request || '')">
    <div class="with-icon">
      <input id="date" v-model="d.date_of_request" type="date" class="box" :max="today" :aria-invalid="!!errors.date_of_request" />
      <Icon name="calendar" />
    </div>
  </Field>
</template>

<script setup>
import { ref, watch } from 'vue'
import Field from '../../components/form/Field.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import ClientPicker from '../../components/form/ClientPicker.vue'
import Icon from '../../components/Icon.vue'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')

// Keep the client's name on the record: it is what lists and reports show.
const picker = ref(null)
watch(() => picker.value?.chosen, (c) => {
  if (!c) props.d.client_name = ''
  else if (c.client_name !== c.name) props.d.client_name = c.client_name
}, { immediate: true })
</script>
