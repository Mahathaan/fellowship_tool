<!-- Choose any case in the state: the fellow's own first, colleagues' when searched for. -->
<template>
  <div v-if="chosen" class="chosen">
    <span class="text">
      <strong>{{ chosen.client_name }}</strong>
      <span>{{ describe(chosen) }}</span>
    </span>
    <button type="button" class="link" @click="$emit('update:modelValue', '')">{{ t('Change') }}</button>
  </div>
  <div v-else class="pick">
    <input :id="id" v-model="query" class="box" type="search" :placeholder="t('Search by client or case number')"
      :aria-invalid="invalid" autocomplete="off" />
    <ul v-if="matches.length" class="matches">
      <li v-for="c in matches" :key="c.name">
        <button type="button" @click="$emit('update:modelValue', c.name)">
          <strong>{{ c.client_name }}</strong>
          <span>{{ describe(c) }}</span>
        </button>
      </li>
    </ul>
    <p v-else class="none">{{ query ? t('No case matches.') : t('Search for a colleague’s case, if you stood in for them.') }}</p>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { t } from '../../i18n'

const props = defineProps({ modelValue: String, cases: Array, id: String, invalid: Boolean })
defineEmits(['update:modelValue'])

const query = ref('')
const chosen = computed(() => props.modelValue
  ? props.cases.find((c) => c.name === props.modelValue) || { name: props.modelValue, client_name: props.modelValue, mine: true }
  : null)
const matches = computed(() => {
  const q = query.value.trim().toLowerCase()
  return props.cases
    .filter((c) => (q ? [c.client_name, c.case_number, c.name].some((x) => x.toLowerCase().includes(q)) : c.mine))
    .slice(0, 6)
})
const describe = (c) => [c.case_number, c.court, !c.mine && c.fellow].filter(Boolean).join(' · ')
</script>

<style scoped src="./picker.css"></style>
