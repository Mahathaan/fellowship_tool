<template>
  <Field v-if="!ctx.manager" :label="t('Has this session happened yet?')" id="held" required group :error="t(errors.held || '')">
    <Choices v-model="d.held" name="held" :options="HELD.map((o) => ({ ...o, label: t(o.label) }))" />
  </Field>

  <template v-if="ctx.manager">
    <Field :label="t('Who is running it')" id="runner">
      <SelectBox id="runner" v-model="d.runner" no-blank
        :options="[{ value: '', label: t('Me') }, ...ctx.runners.value, { value: RESOURCE, label: t('A resource person') }]" />
    </Field>
    <div v-if="d.runner === RESOURCE" class="reveal">
      <Field :label="t('Name of the resource person')" id="resource" required :error="t(errors.resource_person || '')">
        <input id="resource" v-model="d.resource_person" class="box" autocomplete="off" :aria-invalid="!!errors.resource_person" />
      </Field>
    </div>
  </template>
  <Field v-else :label="t('Fellow')" id="fellow" :hint="t('Filled automatically')">
    <input id="fellow" class="box" :value="ctx.fellowName" readonly />
  </Field>

  <Field :label="t('Partner organisation')" id="partner">
    <PartnerPicker id="partner" v-model="d.partner_organisation" :options="ctx.partners.value" :placeholder="t('None')" />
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
import SelectBox from '../../components/form/SelectBox.vue'
import PartnerPicker from '../../components/form/PartnerPicker.vue'
import Icon from '../../components/Icon.vue'
import { HELD, RESOURCE } from './options'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
</script>
