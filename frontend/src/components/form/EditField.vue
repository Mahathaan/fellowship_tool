<!-- One field of a saved record as an input, whatever type it is. -->
<template>
  <Field :id="id" :label="f.label" :required="f.required" :error="error" :hint="isFile && f.value ? t('Now: {0}', f.value.split('/').pop()) : ''">
    <SelectBox v-if="f.options" :id="id" :model-value="modelValue || ''" :options="f.options" :no-blank="f.required && !!modelValue" @update:model-value="set" />
    <textarea v-else-if="LONG.includes(f.type)" :id="id" class="box" :value="modelValue" :aria-invalid="!!error" @input="set($event.target.value)"></textarea>
    <input v-else-if="isFile" :id="id" type="file" class="box" @change="$emit('file', $event.target.files[0] || null)" />
    <DateBox v-else-if="type === 'date'" :id="id" :model-value="shown" :aria-invalid="!!error" @update:model-value="set" />
    <input v-else :id="id" class="box" :type="type" :min="type === 'number' ? 0 : undefined" :value="shown" :aria-invalid="!!error" autocomplete="off"
      @input="set($event.target.value)" />
  </Field>
</template>

<script setup>
import { computed } from 'vue'
import DateBox from './DateBox.vue'
import Field from './Field.vue'
import SelectBox from './SelectBox.vue'
import { t } from '../../i18n'

const props = defineProps({ f: Object, modelValue: [String, Number], id: String, error: String })
const emit = defineEmits(['update:modelValue', 'file'])

const LONG = ['Small Text', 'Text', 'Long Text', 'Text Editor']
const TYPE = { Int: 'number', Float: 'number', Currency: 'number', Date: 'date', Datetime: 'date', Phone: 'tel' }
const isFile = computed(() => props.f.type.startsWith('Attach'))
const type = computed(() => TYPE[props.f.type] || 'text')
// The app plans by the day, so a date and time is edited as a date.
const shown = computed(() => (type.value === 'date' ? String(props.modelValue || '').slice(0, 10) : props.modelValue ?? ''))
const set = (v) => emit('update:modelValue', props.f.type === 'Datetime' && v ? `${v} 00:00:00` : v)
</script>
