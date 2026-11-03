<!-- Stands in for screens not built yet, so every tab and option leads somewhere honest. -->
<template>
  <main class="screen">
    <BackButton v-if="$route.meta.back" @back="$router.back()" />
    <header>
      <h1>{{ t(title) }}</h1>
      <p class="lede">{{ t('This part of the app is being built. It will appear here in an update.') }}</p>
    </header>
  </main>
</template>

<script setup>
import BackButton from '../components/BackButton.vue'
import { t } from '../i18n'

defineProps({ title: String })
</script>
