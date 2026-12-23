<!-- A fellow's or State Manager's own money: send an invoice, claim a
     reimbursement, follow both, and say which account to pay into. -->
<template>
  <main class="screen finance">
    <BackButton v-if="!manager" @back="$router.push('/profile')" />
    <header>
      <h1>{{ manager ? t('My invoices and claims') : t('Finance') }}</h1>
    </header>

    <div v-if="money.accounts.length" class="add">
      <RouterLink to="/add/invoice" class="button solid">{{ t('Add invoice') }}</RouterLink>
      <RouterLink to="/add/reimbursement" class="button">{{ t('Claim a reimbursement') }}</RouterLink>
    </div>
    <div v-else-if="money.fresh" class="callout first">
      <strong>{{ t('First, tell us where to pay you') }}</strong>
      <p>{{ t('You fill this once. Then you can send invoices and claims.') }}</p>
      <RouterLink to="/finance/account" class="button solid">{{ t('Add bank account') }}</RouterLink>
    </div>

    <OutboxNotice />
    <p v-if="error" class="error" role="alert">{{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button></p>

    <section>
      <h2 class="section-title">{{ t('Your submissions') }}</h2>
      <div v-if="money.claims.length" class="chips" role="group" :aria-label="t('Status')">
        <button v-for="s in STATUSES" :key="s" type="button" :aria-pressed="show === s" @click="show = s">{{ t(s || 'All') }}</button>
      </div>
      <ul v-if="shown.length" class="rows">
        <li v-for="c in shown" :key="c.name">
          <RecordRow :to="`/finance/${encodeURIComponent(c.name)}`" :title="[kindOf(c), rupees(c.amount)].filter(Boolean).join(' · ')"
            :sub="[aboutOf(c), c.status === 'Paid' ? t('paid {0}', on(c.paid_on)) : t('sent {0}', on(c.submitted_on))].join(' · ')"
            :note="c.status === 'Sent back' ? c.reason : ''" :status="{ label: c.status, tone: TONE[c.status] }" />
        </li>
      </ul>
      <p v-else-if="money.fresh" class="empty">{{ money.claims.length ? t('Nothing with this status.') : t('Nothing sent yet.') }}</p>
      <p v-else-if="!error" class="empty" aria-busy="true">{{ t('Loading…') }}</p>
    </section>

    <section v-if="money.accounts.length">
      <h2 class="section-title">{{ t('Bank accounts') }}</h2>
      <ul class="rows">
        <li v-for="a in money.accounts" :key="a.name" class="account">
          <span><strong>{{ accountLabel(a) }}</strong><small>{{ a.ifsc }}{{ a.is_default ? ` · ${t('Used unless you choose another')}` : '' }}</small></span>
          <RouterLink :to="{ path: '/finance/account', query: { edit: a.name } }">{{ t('Change') }}</RouterLink>
        </li>
      </ul>
      <RouterLink to="/finance/account" class="more">{{ t('Add another account') }}</RouterLink>
    </section>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import BackButton from '../../components/BackButton.vue'
import OutboxNotice from '../../components/OutboxNotice.vue'
import RecordRow from '../../components/RecordRow.vue'
import { money, loadMine, rupees, on, kindOf, aboutOf, accountLabel, TONE } from '../../lib/finance'
import { session } from '../../session'
import { t } from '../../i18n'

const STATUSES = ['', 'Submitted', 'Sent back', 'Approved', 'Paid']
const manager = session.user.role === 'State Manager'
const show = ref('')
const error = ref('')
const shown = computed(() => money.claims.filter((c) => !show.value || c.status === show.value))

async function load() {
  error.value = ''
  try {
    await loadMine()
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped>
.finance { gap: 1.75rem; }
.add, .first { display: flex; flex-direction: column; gap: 0.75rem; }
.first { color: var(--foreground); background: #e7f1f2; }
.button { display: flex; align-items: center; justify-content: center; min-height: 3.5rem; border: 1px solid var(--primary); border-radius: 0.625rem; background: var(--background); color: var(--primary); font-size: 1rem; font-weight: 700; text-decoration: none; }
.button.solid { background: var(--primary); color: var(--primary-foreground); }
section { display: flex; flex-direction: column; gap: 0.5rem; }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.25rem 0; }
.chips button { width: auto; min-height: 2.75rem; padding: 0 0.875rem; border: 1px solid var(--border); border-radius: 999px; background: var(--background); color: var(--foreground); font-size: 0.9375rem; font-weight: 600; }
.chips button[aria-pressed='true'] { border-color: var(--primary); background: #e7f1f2; color: var(--primary); }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.account { display: flex; align-items: center; gap: 1rem; padding: 0.875rem 0; }
.account span { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; overflow-wrap: anywhere; }
.account strong { font-weight: 600; }
.account small { color: var(--muted-foreground); font-size: 0.875rem; }
.account a, .more { color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.625rem 0; }
.empty { color: var(--muted-foreground); }
</style>
