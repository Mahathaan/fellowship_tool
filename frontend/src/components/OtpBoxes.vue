<!-- One real input (so paste and SMS/WhatsApp autofill work), drawn as separate boxes. -->
<template>
  <div class="otp" :class="{ invalid }" :style="{ '--n': length }">
    <input
      ref="input"
      :id="id"
      :value="modelValue"
      type="text"
      inputmode="numeric"
      autocomplete="one-time-code"
      :maxlength="length"
      :aria-invalid="invalid"
      :aria-describedby="describedby"
      @input="onInput"
      @focus="focused = true"
      @blur="focused = false"
    />
    <span
      v-for="i in length"
      :key="i"
      class="box"
      :class="{ active: focused && i - 1 === Math.min(modelValue.length, length - 1) }"
      aria-hidden="true"
    >{{ modelValue[i - 1] || '' }}</span>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  length: { type: Number, default: 6 },
  id: String,
  invalid: Boolean,
  describedby: String,
})
const emit = defineEmits(['update:modelValue', 'complete'])
const input = ref(null)
const focused = ref(false)

function onInput(e) {
  const v = e.target.value.replace(/\D/g, '').slice(0, props.length)
  e.target.value = v
  emit('update:modelValue', v)
  if (v.length === props.length) emit('complete', v)
}

onMounted(() => input.value?.focus())
defineExpose({ focus: () => input.value?.focus() })
</script>

<style scoped>
.otp {
  position: relative;
  display: grid;
  grid-template-columns: repeat(var(--n), 1fr);
  gap: 0.625rem;
}
.otp input {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  margin: 0;
  opacity: 0;
  font-size: 16px; /* stops iOS zooming */
  caret-color: transparent;
}
.box {
  display: grid;
  place-items: center;
  height: 3.5rem;
  border: 1px solid var(--input);
  border-radius: 0.5rem;
  font-size: 1.5rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--foreground);
}
.box.active { border-color: var(--primary); box-shadow: inset 0 0 0 1px var(--primary); }
.invalid .box { border-color: var(--danger); }
</style>
