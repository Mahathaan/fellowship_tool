<!-- People asking to join as fellows. The State Manager of their state approves
     or rejects; the central team sees every state, read-only. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Fellows') }}</h1>
        <p class="sub">{{ user.state ? tv(user.state) : t('All states') }}</p>
      </div>
    </div>
    <div class="subtabs">
      <RouterLink to="/office/fellows" class="chip">{{ t('Fellows') }}</RouterLink>
      <span class="chip" aria-pressed="true">{{ t('Applications {0}', data?.counts.Waiting ?? '') }}</span>
    </div>

    <div class="filters">
      <button v-for="s in STATUSES" :key="s" type="button" class="chip" :aria-pressed="status === s" @click="status = s; load()">
        {{ t(s) }} {{ data?.counts[s] ?? '' }}
      </button>
      <label v-if="!user.state" class="sr" for="state">{{ t('State') }}</label>
      <select v-if="!user.state" id="state" v-model="state">
        <option value="">{{ t('State: All') }}</option>
        <option v-for="s in stateList" :key="s" :value="s">{{ tv(s) }}</option>
      </select>
    </div>

    <p v-if="data && data.can_decide && status === 'Waiting' && shown.length" class="sub">
      {{ t('Their WhatsApp numbers are verified. Approving creates their login and emails them, if they gave an email.') }}
    </p>
    <p v-if="failure" class="error" role="alert">{{ failure }}</p>

    <div v-if="approved" class="callout joined" role="status">
      <span>{{ t('{0} can log in now. Is another fellow leaving? You can give them that work.', approved.full_name) }}</span>
      <RouterLink :to="{ path: '/office/fellows/handover', query: { to: approved.user } }" class="btn outline small">{{ t('Move work') }}</RouterLink>
    </div>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!data" kind="loading" />
    <StateBlock v-else-if="!shown.length" kind="empty" icon="check" :title="t('No applications here')"
      :message="status === 'Waiting' ? t('New applications appear here.') : ''" />
    <div v-else class="scroll">
      <table v-cards class="table">
        <thead><tr>
          <th>{{ t('Applied') }}</th><th>{{ t('Name') }}</th><th>{{ t('WhatsApp') }}</th><th>{{ t('Bar Council ID') }}</th>
          <th v-if="!user.state">{{ t('State') }}</th><th>{{ t('District') }}</th><th></th>
        </tr></thead>
        <tbody>
          <tr v-for="a in shown" :key="a.name">
            <td>{{ when(a.creation) }}</td>
            <td class="strong">{{ a.full_name }}<span v-if="a.email" class="muted"><br>{{ a.email }}</span></td>
            <td class="nowrap">{{ pretty(a.mobile.slice(-10)) }} <span class="ok" :title="t('Verified')">✓</span></td>
            <td>{{ a.bar_council_id || '—' }}</td>
            <td v-if="!user.state">{{ tv(a.state) }}</td>
            <td>{{ tv(a.district) || '—' }}</td>
            <td>
              <div v-if="data.can_decide && a.status === 'Waiting'" class="acts">
                <button type="button" class="btn solid small" :disabled="busy" @click="approve(a)">{{ t('Approve') }}</button>
                <button type="button" class="btn outline small bad" :disabled="busy" @click="rejecting = a; reason = ''">{{ t('Reject') }}</button>
              </div>
              <span v-else-if="a.status === 'Waiting'" class="tag">{{ t('Waiting for State Manager') }}</span>
              <span v-else :class="['tag', a.status === 'Approved' ? 'good' : 'bad']" :title="a.reason || ''">{{ t(a.status) }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="rejecting" class="scrim" @click.self="rejecting = null">
      <form class="dialog" role="dialog" aria-modal="true" aria-labelledby="reject-title" @submit.prevent="reject">
        <h2 id="reject-title">{{ t('Reject {0}’s application?', rejecting.full_name) }}</h2>
        <label for="reason">{{ t('Tell them why. They see this when they try to log in.') }}</label>
        <textarea id="reason" v-model="reason" rows="4" required></textarea>
        <div class="acts">
          <button class="btn danger" :disabled="busy || !reason.trim()">{{ t('Reject application') }}</button>
          <button type="button" class="btn outline" @click="rejecting = null">{{ t('Cancel') }}</button>
        </div>
        <p class="foot">{{ t('The number stays free, so they can apply again.') }}</p>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { applications } from '../../api'
import { session, pretty } from '../../session'
import { loadAlerts } from '../../lib/alerts'
import { t, tv, fmt } from '../../i18n'

const STATUSES = ['Waiting', 'Approved', 'Rejected']
const user = session.user
const data = ref(null)
const status = ref('Waiting')
const state = ref('')
const error = ref('')
const failure = ref('')
const busy = ref(false)
const rejecting = ref(null)
const approved = ref(null)
const reason = ref('')

const stateList = computed(() => [...new Set((data.value?.rows || []).map((r) => r.state))].sort())
const shown = computed(() => (data.value?.rows || []).filter((r) => !state.value || r.state === state.value))
const when = (iso) => fmt(new Date(String(iso).replace(' ', 'T')), { day: 'numeric', month: 'short' })

async function load() {
  error.value = ''
  try {
    data.value = await applications('queue', { status: status.value })
  } catch (e) {
    error.value = e.message
  }
}

async function act(method, args) {
  busy.value = true
  failure.value = ''
  try {
    const done = await applications(method, args)
    rejecting.value = null
    await load()
    loadAlerts().catch(() => {})
    return done
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
async function approve(a) {
  const done = await act('approve', { name: a.name })
  if (done) approved.value = { full_name: a.full_name, user: done.user }
}
const reject = () => act('reject', { name: rejecting.value.name, reason: reason.value })

onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.subtabs { display: flex; gap: 0.625rem; margin-top: -1rem; }
.subtabs .chip { display: inline-flex; align-items: center; text-decoration: none; }
.acts { display: flex; gap: 0.5rem; flex-wrap: wrap; }
.btn.small { min-height: 2.25rem; padding: 0 0.75rem; font-size: 0.875rem; }
.btn.bad { border-color: var(--danger); color: var(--danger); }
.btn.danger { border: 1px solid var(--danger); background: var(--danger); color: #fff; }
.muted { color: var(--muted-foreground); font-weight: 400; font-size: 0.875rem; }
.nowrap { white-space: nowrap; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.joined { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem; }
.ok { color: var(--primary); font-weight: 700; }
.scrim { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.35); display: grid; place-items: center; padding: 1rem; z-index: 10; }
.dialog { width: min(32rem, 100%); background: var(--background); border-radius: 0.75rem; padding: 1.75rem; display: flex; flex-direction: column; gap: 1rem; }
.dialog h2 { font-size: 1.375rem; }
.dialog textarea { width: 100%; font: inherit; }
</style>
