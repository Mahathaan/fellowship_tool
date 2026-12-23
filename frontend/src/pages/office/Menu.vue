<!-- Everything the sidebar holds on a computer, for a phone. -->
<template>
  <main class="screen menu">
    <header>
      <h1>{{ t('Menu') }}</h1>
      <p class="intro">{{ [user.full_name, t(ROLE[user.role] || user.role), tv(user.state)].filter(Boolean).join(' · ') }}</p>
    </header>
    <ul class="links">
      <li v-for="i in items" :key="i.to">
        <RouterLink :to="i.to">
          <span>{{ t(i.label) }}</span>
          <b v-if="i.badge" class="badge">{{ i.badge }}</b>
          <Icon name="chevron" :size="20" />
        </RouterLink>
      </li>
    </ul>
    <ul class="links">
      <li><RouterLink to="/office/account"><span>{{ t('My account') }}</span><Icon name="chevron" :size="20" /></RouterLink></li>
    </ul>
  </main>
</template>

<script setup>
import { computed } from 'vue'
import Icon from '../../components/Icon.vue'
import { navItems, phoneTabs, ROLE } from '../../lib/nav'
import { session } from '../../session'
import { t, tv } from '../../i18n'

const user = session.user
// What the tabs already hold is not repeated here.
const tabs = phoneTabs(user).map((x) => x.to)
const items = computed(() => navItems(user).filter((i) => !tabs.includes(i.to)))
</script>

<style scoped>
.links { list-style: none; margin: 0; padding: 0; border: 1px solid var(--border); border-radius: 0.5rem; overflow: hidden; }
.links li + li { border-top: 1px solid var(--border); }
.links a { display: flex; align-items: center; gap: 0.75rem; min-height: 3.5rem; padding: 0 1rem; color: var(--foreground); font-weight: 600; text-decoration: none; }
.links span { flex: 1; }
.links svg { color: var(--muted-foreground); }
.badge { min-width: 1.5rem; height: 1.5rem; padding: 0 0.4rem; border-radius: 999px; background: var(--primary); color: var(--primary-foreground); font-size: 0.8125rem; display: grid; place-items: center; }
</style>
