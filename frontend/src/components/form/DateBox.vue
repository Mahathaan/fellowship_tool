<!-- A date box that repeats the chosen date in words: a phone's picker can open on
     another month, and 01/12 reads two ways. -->
<template>
  <div class="date-box">
    <div class="with-icon">
      <input v-bind="$attrs" type="date" class="box" :value="modelValue" :aria-describedby="words ? `${$attrs.id}-words` : undefined"
        @input="$emit('update:modelValue', $event.target.value)" />
      <Icon name="calendar" />
    </div>
    <p v-if="words" :id="`${$attrs.id}-words`" class="words" aria-live="polite">{{ words }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Icon from '../Icon.vue'
import { fmt, day } from '../../i18n'

defineOptions({ inheritAttrs: false })
const props = defineProps({ modelValue: String })
defineEmits(['update:modelValue'])
// While a year is being typed it reads 0002, 0020, 0202: wait for the whole of it.
const words = computed(() => (/^[12]\d{3}-/.test(props.modelValue || '')
  ? fmt(day(props.modelValue), { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) : ''))
</script>

<style scoped>
.date-box { display: flex; flex-direction: column; gap: 0.5rem; }
.words { margin: 0; font-weight: 600; line-height: 1.4; }
</style>
