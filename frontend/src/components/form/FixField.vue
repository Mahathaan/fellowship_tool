<!-- A field the state manager sent back: its current value as an input, marked
     in red, with their note underneath. -->
<template>
  <div class="field fix">
    <label class="label-row" :for="id">
      <span class="label">{{ flag.label }}</span>
      <span v-if="flag.required" class="req">{{ t('Required') }}</span>
      <span class="chip"><Icon name="flag" :size="14" />{{ t('Flagged') }}</span>
    </label>

    <template v-if="!flag.editable">
      <p class="box readonly">{{ display || '—' }}</p>
    </template>
    <textarea v-else-if="LONG.includes(flag.type)" :id="id" class="box" :value="modelValue" aria-invalid="true"
      @input="$emit('update:modelValue', $event.target.value)"></textarea>
    <select v-else-if="flag.type === 'Select'" :id="id" class="box" :value="modelValue" aria-invalid="true"
      @change="$emit('update:modelValue', $event.target.value)">
      <option value="">{{ t('Choose') }}</option>
      <option v-for="o in flag.options" :key="o" :value="o">{{ t(o) }}</option>
    </select>
    <input v-else-if="FILE.includes(flag.type)" :id="id" type="file" class="box" aria-invalid="true"
      @change="$emit('update:file', $event.target.files[0] || null)" />
    <DateBox v-else-if="flag.type === 'Date'" :id="id" :model-value="String(modelValue ?? '')" aria-invalid="true" @update:model-value="$emit('update:modelValue', $event)" />
    <input v-else :id="id" class="box" :type="inputType" :inputmode="NUMBER.includes(flag.type) ? 'decimal' : undefined"
      :value="inputValue" aria-invalid="true" @input="$emit('update:modelValue', fromInput($event.target.value))" />

    <p v-if="FILE.includes(flag.type) && flag.value" class="hint">{{ t('Now: {0}', String(flag.value).split('/').pop()) }}</p>
    <p v-if="flag.link" class="hint">{{ t('Type it exactly as it appears in the list of {0}.', t(flag.link)) }}</p>
    <p v-if="!flag.editable" class="hint">{{ t('This cannot be changed on the phone. Reply in the comments below.') }}</p>
    <p class="note">{{ flag.flagged_by_name ? `${flag.flagged_by_name}: ` : '' }}{{ flag.note || t('Check this field.') }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Icon from '../Icon.vue'
import DateBox from './DateBox.vue'
import { t } from '../../i18n'

const props = defineProps({ flag: Object, modelValue: [String, Number], id: String })
defineEmits(['update:modelValue', 'update:file'])

const LONG = ['Small Text', 'Text', 'Long Text', 'Text Editor']
const NUMBER = ['Int', 'Float', 'Currency']
const FILE = ['Attach', 'Attach Image']
const inputType = computed(() =>
  NUMBER.includes(props.flag.type) ? 'number' : props.flag.type === 'Datetime' ? 'datetime-local' : props.flag.type === 'Phone' ? 'tel' : 'text',
)
// The server writes "2026-11-05 11:00:00"; the browser's control wants "2026-11-05T11:00".
const inputValue = computed(() =>
  props.flag.type === 'Datetime' && props.modelValue ? String(props.modelValue).replace(' ', 'T').slice(0, 16) : props.modelValue ?? '',
)
const fromInput = (v) => (props.flag.type === 'Datetime' && v ? `${v.replace('T', ' ')}:00` : v)
const display = computed(() => props.flag.value ?? '')
</script>

<style scoped>
.field { display: flex; flex-direction: column; gap: 0.5rem; }
.label-row { display: flex; align-items: center; flex-wrap: wrap; gap: 0.5rem; }
.label { font-family: var(--font-label); font-weight: 500; line-height: 1.5; color: var(--danger); }
.req, .hint { font-size: 0.875rem; color: var(--muted-foreground); line-height: 1.4; }
.chip { display: inline-flex; align-items: center; gap: 0.25rem; padding: 1px 0.5rem; border: 1px solid var(--danger); border-radius: 4px; color: var(--danger); font-size: 0.8125rem; font-weight: 600; }
.box { background: #faece9; }
.readonly { margin: 0; border: 2px solid var(--danger); }
.note { color: var(--danger); font-size: 0.875rem; line-height: 1.45; }
</style>
