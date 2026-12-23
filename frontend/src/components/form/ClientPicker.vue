<!-- Choose one of the fellow's clients, or add a new one and come back. -->
<template>
  <div v-if="chosen" class="chosen">
    <span class="text">
      <strong>{{ chosen.client_name }}</strong>
      <span>{{ describe(chosen) || (chosen.name.startsWith('local:') ? t('Waiting to send') : '') }}</span>
    </span>
    <button type="button" class="link" @click="$emit('update:modelValue', '')">{{ t('Change') }}</button>
  </div>

  <div v-else class="pick">
    <input :id="id" v-model="query" class="box" type="search" :placeholder="t('Search by name or phone')"
      :aria-invalid="invalid" autocomplete="off" />
    <ul v-if="matches.length" class="matches">
      <li v-for="c in matches" :key="c.name">
        <button type="button" @click="$emit('update:modelValue', c.name)">
          <strong>{{ c.client_name }}</strong>
          <span>{{ describe(c) }}</span>
        </button>
      </li>
    </ul>
    <p v-else-if="query" class="none">{{ t('No client by that name.') }}</p>
    <RouterLink :to="{ path: '/clients/new', query: { back: $route.fullPath } }" class="add">
      <Icon name="plus" :size="20" />
      {{ t('Add a new client') }}
    </RouterLink>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import Icon from '../Icon.vue'
import { useClients, describe } from '../../lib/clients'
import { t } from '../../i18n'

const props = defineProps({ modelValue: String, id: String, invalid: Boolean })
defineEmits(['update:modelValue'])

const { saved, pending } = useClients()
const all = computed(() => [...pending.value, ...saved.value])
const query = ref('')

const chosen = computed(() =>
  props.modelValue ? all.value.find((c) => c.name === props.modelValue) || { name: props.modelValue, client_name: props.modelValue } : null,
)
const matches = computed(() => {
  const q = query.value.trim().toLowerCase()
  const digits = q.replace(/\D/g, '')
  const hit = (c) => [c.client_name, c.full_name].some((n) => n?.toLowerCase().includes(q)) || (digits && (c.contact_number || '').replace(/\D/g, '').includes(digits))
  const list = q ? all.value.filter(hit) : all.value
  return list.slice(0, 6)
})

defineExpose({ chosen })
</script>

<style scoped src="./picker.css"></style>
