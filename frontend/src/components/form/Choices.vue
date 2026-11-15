<!-- Radio choices drawn as large cards. `pair` lays two short answers side by side. -->
<template>
  <div class="choices" :class="{ pair }">
    <label v-for="o in options" :key="o.value" class="choice" :class="{ on: modelValue === o.value }">
      <input type="radio" :name="name" :value="o.value" :checked="modelValue === o.value"
        @change="$emit('update:modelValue', o.value)" />
      <span v-if="!pair" class="dot" aria-hidden="true"></span>
      {{ t(o.label) }}
    </label>
  </div>
</template>

<script setup>
import { t } from '../../i18n'
defineProps({ modelValue: [String, Number], options: Array, name: String, pair: Boolean })
defineEmits(['update:modelValue'])
</script>

<style scoped>
.choices { display: flex; flex-direction: column; gap: 0.625rem; }
.choices.pair { flex-direction: row; gap: 1rem; }
.choice {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.875rem;
  min-height: 3.5rem;
  padding: 0.875rem 1rem;
  border: 1px solid #969999;
  border-radius: 5px;
  background: var(--background);
  line-height: 1.4;
  cursor: pointer;
}
.choice.on { padding: calc(0.875rem - 1px) calc(1rem - 1px); border: 2px solid var(--primary); background: #e7f1f2; font-weight: 600; }
.pair .choice { flex: 1; justify-content: center; font-size: 1.125rem; font-weight: 600; }
.pair .choice.on { font-weight: 700; color: var(--primary); }
.choice:has(input:focus-visible) { outline: 2px solid var(--ring); outline-offset: 2px; }
input { position: absolute; opacity: 0; pointer-events: none; }

/* The design's radio: a ring, filled at the centre when chosen. */
.dot { flex-shrink: 0; width: 24px; height: 24px; display: grid; place-items: center; }
.dot::before { content: ''; width: 18px; height: 18px; border-radius: 50%; border: 1.8px solid var(--muted-foreground); box-sizing: border-box; }
.on .dot::before { border: 2px solid var(--primary); background: radial-gradient(var(--primary) 0 5px, transparent 5.5px); }
</style>
