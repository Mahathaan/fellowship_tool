<template>
  <Field :label="t('Invoice date')" id="date" required :error="t(errors.invoice_date || '')">
    <div class="with-icon">
      <input id="date" v-model="d.invoice_date" type="date" class="box" :max="today" :aria-invalid="!!errors.invoice_date" />
      <Icon name="calendar" />
    </div>
  </Field>
  <Field :label="t('Invoice')" id="files" required group :error="t(errors.files || '')">
    <Files v-model="d.files" accept="image/*,application/pdf" :action="t('Take a photo or choose a file')" :hint="t('PDF, JPG or PNG, up to 10 MB each')" />
  </Field>
  <PayInto :d="d" :errors="errors" />
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Files from '../../components/form/Files.vue'
import Icon from '../../components/Icon.vue'
import PayInto from './PayInto.vue'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
</script>
