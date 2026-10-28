<!-- Placeholder until the fellow and manager home screens are built. -->
<template>
  <main class="screen">
    <header>
      <h1>Namaste, {{ first }}</h1>
      <p class="lede">{{ [user.role, user.state].filter(Boolean).join(' · ') }}</p>
    </header>
    <p>Your home screen is on its way.</p>
    <div class="bottom">
      <button class="primary outline" :disabled="busy" @click="out">{{ busy ? 'Logging out…' : 'Log out' }}</button>
    </div>
  </main>
</template>

<script setup>
import { ref, computed } from 'vue'
import { logout } from '../api'
import { session } from '../session'

const user = session.user
const busy = ref(false)
const first = computed(() => (user.full_name || '').split(' ')[0] || 'there')

async function out() {
  busy.value = true
  await logout().catch(() => {})
  window.location.replace('/fellowship/login')
}
</script>
