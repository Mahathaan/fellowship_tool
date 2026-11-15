<!-- A native select drawn as the design's dropdown box. Native keeps it light and accessible. -->
<template>
  <div class="with-icon">
    <select :id="id" class="box" :value="modelValue" :aria-invalid="invalid" :disabled="disabled"
      @change="$emit('update:modelValue', $event.target.value)">
      <option v-if="!noBlank" value="">{{ placeholder || t('Choose one') }}</option>
      <option v-for="o in options" :key="o.value" :value="o.value">{{ t(o.label) }}</option>
    </select>
    <Icon name="down" />
  </div>
</template>

<script setup>
import Icon from '../Icon.vue'
import { t } from '../../i18n'

defineProps({ modelValue: String, options: Array, id: String, invalid: Boolean, placeholder: String, disabled: Boolean, noBlank: Boolean })
defineEmits(['update:modelValue'])
</script>
