<template>
  <Field :label="t('Has this session happened yet?')" id="held" required group :error="t(errors.held || '')">
    <Choices v-model="d.held" name="held" :options="HELD.map((o) => ({ ...o, label: t(o.label) }))" />
  </Field>

  <Field :label="t('Fellow')" id="fellow" :hint="t('Filled automatically')">
    <input id="fellow" class="box" :value="fellowName" readonly />
  </Field>

  <Field :label="t('Partner organisation')" id="partner">
    <div class="with-icon">
      <select id="partner" v-model="d.partner_organisation" class="box">
        <option value="">{{ partners.length ? t('None') : t('No partners in your state yet') }}</option>
        <option v-for="p in partners" :key="p" :value="p">{{ p }}</option>
      </select>
      <Icon name="down" />
    </div>
  </Field>

  <Field :label="t('Point of contact (name and number)')" id="contact">
    <input id="contact" v-model="d.point_of_contact" class="box" autocomplete="off" />
  </Field>

  <Field :label="t('Date of the session')" id="date" required :error="t(errors.date || '')">
    <div class="with-icon">
      <input id="date" v-model="d.date" type="date" class="box" :aria-invalid="!!errors.date"
        :min="d.held === 'no' ? today : undefined" :max="d.held === 'yes' ? today : undefined" />
      <Icon name="calendar" />
    </div>
  </Field>

  <Field :label="t('Venue')" id="venue" required :error="t(errors.venue || '')">
    <input id="venue" v-model="d.venue" class="box" :aria-invalid="!!errors.venue" />
  </Field>

  <Field :label="t('Topic of the session')" id="topic" required :error="t(errors.topic || '')">
    <textarea id="topic" v-model="d.topic" class="box" :aria-invalid="!!errors.topic"></textarea>
  </Field>

  <p v-if="d.held !== 'yes'" class="callout">
    {{ t('Planned sessions appear on your calendar. You can fill in the outcome after the session.') }}
  </p>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import Icon from '../../components/Icon.vue'
import { HELD } from './options'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, partners: Array, fellowName: String })
const today = new Date().toLocaleDateString('en-CA')
</script>
