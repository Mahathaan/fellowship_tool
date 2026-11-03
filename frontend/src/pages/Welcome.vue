<template>
  <main class="screen">
    <div class="done">
      <svg class="tick" viewBox="0 0 96 96" width="96" height="96" aria-hidden="true">
        <circle cx="48" cy="48" r="45" fill="none" stroke="currentColor" stroke-width="4" />
        <path d="M30 49l12 12 24-26" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      <h1>{{ t('Success!') }}</h1>
      <p class="lede">{{ name ? t("You're signed in, {0}.", name) : t("You're signed in.") }}</p>
    </div>
    <div class="bottom">
      <button ref="go" class="primary" @click="router.replace('/')">{{ t('Continue') }}</button>
    </div>
  </main>
</template>

<script setup>
import { t } from '../i18n'
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { session } from '../session'

const router = useRouter()
const go = ref(null)
const name = computed(() => (session.user?.full_name || '').split(' ')[0])
onMounted(() => go.value?.focus())
</script>

<style scoped>
.done { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; gap: 0.5rem; }
.tick { color: var(--success); margin-bottom: 1rem; }
</style>
