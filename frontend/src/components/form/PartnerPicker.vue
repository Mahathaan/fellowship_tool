<!-- The partner organisations of the fellow's state, plus a way to type one that
     is not there. A typed name is saved with the record and a State Manager
     decides what becomes of it. -->
<template>
  <div class="picker">
    <SelectBox :id="id" :model-value="adding ? NEW : modelValue" :placeholder="placeholder"
      :options="[...options.map((p) => ({ value: p, label: p })), { value: NEW, label: t('Not in the list? Add it') }]"
      @update:model-value="pick" />
    <template v-if="adding">
      <input :id="`${id}-new`" class="box" :value="modelValue" maxlength="140" autocomplete="off"
        :aria-label="t('Name of the organisation')" :placeholder="t('Name of the organisation')"
        @input="$emit('update:modelValue', $event.target.value)" />
      <p class="note">{{ t('Your state manager checks a new name before it joins the list.') }}</p>
    </template>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import SelectBox from './SelectBox.vue'
import { t } from '../../i18n'

const NEW = '__new'
const props = defineProps({ modelValue: String, options: { type: Array, default: () => [] }, id: String, placeholder: String })
const emit = defineEmits(['update:modelValue'])

// A saved draft can hold a name that is not in the list: show it as typed.
const typing = ref(false)
const adding = computed(() => typing.value || (!!props.modelValue && !!props.options.length && !props.options.includes(props.modelValue)))

function pick(v) {
  typing.value = v === NEW
  emit('update:modelValue', v === NEW ? '' : v)
}
</script>

<style scoped>
.picker { display: flex; flex-direction: column; gap: 0.5rem; }
.note { margin: 0; font-size: 0.875rem; color: var(--muted-foreground); }
</style>
