<template>
  <Field :label="t('Fellow')" id="fellow" :hint="t('Filled automatically')">
    <input id="fellow" class="box" :value="ctx.fellowName" readonly />
  </Field>

  <Field :label="t('Client')" id="client" required :error="t(errors.client || '')">
    <ClientPicker id="client" ref="picker" v-model="d.client" :invalid="!!errors.client" />
  </Field>

  <Field :label="t('Date of allotment of case')" id="date" required :error="t(errors.date_of_allotment || '')">
    <div class="with-icon">
      <input id="date" v-model="d.date_of_allotment" type="date" class="box" :max="today" :aria-invalid="!!errors.date_of_allotment" />
      <Icon name="calendar" />
    </div>
  </Field>

  <Field :label="t('Case referred by')" id="referred">
    <SelectBox id="referred" v-model="d.case_referred_by" :placeholder="t('None')"
      :options="ctx.partners.value.map((p) => ({ value: p, label: p }))" />
  </Field>

  <Field :label="t('District')" id="district" required :error="t(errors.district || '')">
    <SelectBox id="district" v-model="d.district" :placeholder="t('Choose one')" :invalid="!!errors.district"
      :options="ctx.districts.value.map((x) => ({ value: x.name, label: x.district_name || x.name }))" />
  </Field>

  <Field :label="t('Block / location')" id="block">
    <input id="block" v-model="d.block_location" class="box" />
  </Field>

  <Field :label="t('Mode of interaction')" id="mode" required :error="t(errors.mode_of_interaction || '')">
    <SelectBox id="mode" v-model="d.mode_of_interaction" :placeholder="t('Choose one')" :invalid="!!errors.mode_of_interaction"
      :options="MODE.map((o) => ({ value: o.value, label: t(o.label) }))" />
  </Field>
  <div v-if="d.mode_of_interaction === 'Other'" class="reveal">
    <Field :label="t('How did the client reach you?')" id="mode-other" required :error="t(errors.mode_other || '')">
      <input id="mode-other" v-model="d.mode_other" class="box" :aria-invalid="!!errors.mode_other" />
    </Field>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import Field from '../../components/form/Field.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import ClientPicker from '../../components/form/ClientPicker.vue'
import Icon from '../../components/Icon.vue'
import { MODE } from './options'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')

// Keep the client's name on the record, and start from the district they live in.
const picker = ref(null)
watch(() => picker.value?.chosen, (c) => {
  if (!c) return void (props.d.client_name = '')
  if (c.client_name !== c.name) props.d.client_name = c.client_name
  if (!props.d.district && c.district) props.d.district = c.district
}, { immediate: true })
</script>
