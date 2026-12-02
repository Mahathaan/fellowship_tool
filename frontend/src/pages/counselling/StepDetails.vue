<template>
  <Field :label="t('Fellow')" id="fellow" :hint="t('Filled automatically')">
    <input id="fellow" class="box" :value="ctx.fellowName" readonly />
  </Field>

  <Field :label="t('Client')" id="client" required :error="t(errors.client || '')">
    <ClientPicker id="client" ref="picker" v-model="d.client" :invalid="!!errors.client" />
  </Field>

  <Field :label="t('Date of counselling')" id="date" required :error="t(errors.date_of_counselling || '')">
    <div class="with-icon">
      <input id="date" v-model="d.date_of_counselling" type="date" class="box" :max="today" :aria-invalid="!!errors.date_of_counselling" />
      <Icon name="calendar" />
    </div>
  </Field>

  <Field :label="t('Partner organisation')" id="partner">
    <PartnerPicker id="partner" v-model="d.partner_organisation" :options="ctx.partners.value" :placeholder="t('None')" />
  </Field>

  <Field :label="t('Venue / location')" id="venue">
    <SelectBox id="venue" v-model="d.venue_location" :options="local(VENUE)" />
  </Field>
  <div v-if="d.venue_location === 'Other'" class="reveal">
    <Field :label="t('Where did it happen?')" id="venue-other" required :error="t(errors.venue_other || '')">
      <input id="venue-other" v-model="d.venue_other" class="box" :aria-invalid="!!errors.venue_other" />
    </Field>
  </div>

  <Field :label="t('Mode of interaction')" id="mode">
    <SelectBox id="mode" v-model="d.mode_of_interaction" :options="local(MODE)" />
  </Field>
  <div v-if="d.mode_of_interaction === 'Other'" class="reveal">
    <Field :label="t('How did you meet?')" id="mode-other" required :error="t(errors.mode_other || '')">
      <input id="mode-other" v-model="d.mode_other" class="box" :aria-invalid="!!errors.mode_other" />
    </Field>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import Field from '../../components/form/Field.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import PartnerPicker from '../../components/form/PartnerPicker.vue'
import ClientPicker from '../../components/form/ClientPicker.vue'
import Icon from '../../components/Icon.vue'
import { VENUE, MODE } from './options'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
const local = (list) => list.map((o) => ({ value: o.value, label: t(o.label) }))

// Keep the client's name on the record: it is what lists and reports show.
const picker = ref(null)
watch(() => picker.value?.chosen, (c) => {
  if (!c) props.d.client_name = ''
  else if (c.client_name !== c.name) props.d.client_name = c.client_name
}, { immediate: true })
</script>
