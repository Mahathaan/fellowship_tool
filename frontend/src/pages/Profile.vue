<template>
  <main class="screen">
    <header>
      <h1>{{ user.full_name }}</h1>
      <p class="intro">{{ [user.role, user.state].filter(Boolean).join(' · ') }}</p>
    </header>
    <div class="bottom">
      <button class="primary outline" :disabled="busy" @click="out">{{ busy ? t('Logging out…') : t('Log out') }}</button>
    </div>
  </main>
</template>

<script setup>
import { ref } from 'vue'
import { logout } from '../api'
import { session } from '../session'
import { t } from '../i18n'

const user = session.user
const busy = ref(false)

async function out() {
  busy.value = true
  await logout().catch(() => {})
  window.location.replace('/fellowship/login')
}
</script>

<style scoped>
.screen { min-height: calc(100dvh - 4.5rem); }
</style>
