<template>
  <Field :label="t('What was it for?')" id="category" required :error="t(errors.category || '')">
    <SelectBox id="category" :model-value="d.category" :options="CATEGORIES" :invalid="!!errors.category" @update:model-value="pick" />
  </Field>
  <Field v-if="ask" :label="t(ask)" id="record" required :error="t(errors.record_name || '')"
    :hint="records.length ? t('Your own records, newest first') : t('You have no records of this kind yet.')">
    <SelectBox id="record" v-model="d.record_name" :options="records" :invalid="!!errors.record_name" />
  </Field>
  <Field :label="t('Bills')" id="files" required group :error="t(errors.files || '')">
    <Files v-model="d.files" accept="image/*,application/pdf" :action="t('Take a photo or choose a file')" :hint="t('Add as many as you need')" />
  </Field>
  <Field :label="t('Total of the bills, in rupees')" id="amount" required :error="t(errors.amount || '')">
    <input id="amount" v-model="d.amount" class="box" type="number" min="1" step="0.01" inputmode="decimal" :aria-invalid="!!errors.amount" />
  </Field>
  <PayInto :d="d" :errors="errors" />
</template>

<script setup>
import { computed } from 'vue'
import Field from '../../components/form/Field.vue'
import Files from '../../components/form/Files.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import PayInto from './PayInto.vue'
import { askOf } from './options'
import { CATEGORIES, money, on } from '../../lib/finance'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })
const ask = computed(() => askOf(props.d.category))
const records = computed(() => (money.records[props.d.category] || []).map((r) => ({ value: r.value, label: [r.title, on(r.date)].filter(Boolean).join(' · ') })))
function pick(v) {
  props.d.category = v
  props.d.record_name = ''
}
</script>
