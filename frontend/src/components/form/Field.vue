<!-- Label row, control, hint and error: the one shape every form field takes. -->
<template>
  <component :is="group ? 'fieldset' : 'div'" class="field" :class="{ invalid: error }">
    <component :is="group ? 'legend' : 'label'" class="label-row" :for="group ? undefined : id">
      <span class="label">{{ label }}</span>
      <span v-if="required" class="req">{{ t('Required') }}</span>
    </component>
    <slot />
    <p v-if="hint" class="hint">{{ hint }}</p>
    <p v-if="error" :id="`${id}-error`" class="field-error" role="alert">{{ error }}</p>
  </component>
</template>

<script setup>
import { t } from '../../i18n'

defineProps({ label: String, id: String, required: Boolean, hint: String, error: String, group: Boolean })
</script>

<style scoped>
.field { display: flex; flex-direction: column; gap: 0.5rem; margin: 0; padding: 0; border: 0; min-width: 0; }
fieldset.field { gap: 0.625rem; }
.label-row { display: flex; align-items: baseline; flex-wrap: wrap; column-gap: 0.5rem; padding: 0; }
.label { font-family: var(--font-label); font-weight: 500; line-height: 1.5; color: var(--primary); }
.req, .hint { font-size: 0.875rem; color: var(--muted-foreground); line-height: 1.4; }
.field-error { color: var(--danger); font-weight: 600; }
.invalid .label { color: var(--danger); }
</style>
