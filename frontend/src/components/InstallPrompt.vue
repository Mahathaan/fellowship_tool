<script setup>
import { canInstall, hint, install, dismissInstall } from '../lib/pwa'
import { t } from '../i18n'
</script>

<template>
  <aside v-if="canInstall || hint" class="install" role="region" :aria-label="t('Install the app')">
    <img src="/icon-192.png" alt="" width="40" height="40" />
    <div class="text">
      <strong>{{ t('Install the app') }}</strong>
      <span v-if="canInstall">{{ t('Add it to your home screen. It opens faster and works offline.') }}</span>
      <span v-else-if="hint === 'ios'">{{ t('Tap Share, then "Add to Home Screen".') }}</span>
      <span v-else>{{ t('Open the browser menu, then tap "Install" or "Add to Home screen".') }}</span>
    </div>
    <button v-if="canInstall" class="primary" type="button" @click="install">{{ t('Install') }}</button>
    <button class="link" type="button" @click="dismissInstall">{{ t('Not now') }}</button>
  </aside>
</template>

<style scoped>
.install {
  position: fixed;
  left: 0.75rem;
  right: 0.75rem;
  bottom: calc(0.75rem + env(safe-area-inset-bottom));
  max-width: 28rem;
  margin: 0 auto;
  z-index: 50;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  background: var(--background);
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  box-shadow: 0 6px 24px rgb(33 46 49 / 0.18);
}
.install img { border-radius: 0.5rem; flex: none; width: 2.5rem; height: 2.5rem; }
.text { flex: 1 1 8rem; display: flex; flex-direction: column; font-size: 0.875rem; line-height: 1.3; min-width: 0; }
.text span { color: var(--muted-foreground); }
.install button { flex: none; width: auto; margin: 0; }
.install button.primary { min-height: 2.75rem; padding: 0 1.25rem; font-size: 1rem; }
.install button.link { min-height: 2.75rem; padding: 0 0.5rem; font-size: 0.875rem; }
</style>
