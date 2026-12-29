<!-- One invoice or claim: how far it has got, its files, and the next step for
     whoever is looking — fix it, approve it or pay it. -->
<template>
  <div class="claim-page">
    <main class="screen">
      <BackButton @back="back" />
      <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
      <StateBlock v-else-if="!c" kind="loading" />
      <template v-else>
        <header>
          <p class="section-title">{{ kindOf(c) }}</p>
          <h1>{{ [c.own ? '' : c.person_name, rupees(c.amount)].filter(Boolean).join(' · ') || t('Your invoice') }}</h1>
          <p class="intro">{{ [aboutOf(c), c.own ? '' : tv(c.state)].filter(Boolean).join(' · ') }}</p>
        </header>

        <div v-if="c.status === 'Sent back'" class="callout back" role="status">
          <strong>{{ c.own ? t('This needs a fix') : t('Sent back') }}</strong>
          <p>{{ c.decided_by_name }}: {{ c.reason }}</p>
        </div>
        <ol v-else class="steps">
          <li v-for="s in steps" :key="s.label" :class="{ done: s.when }">
            <strong>{{ t(s.label) }}</strong>
            <span>{{ s.when ? [on(s.when), s.by].filter(Boolean).join(' · ') : t(s.wait) }}</span>
          </li>
        </ol>

        <section v-if="!c.own">
          <h2 class="section-title">{{ t('Pay into') }}</h2>
          <p v-if="c.account.changed" class="callout warn">{{ t('The bank account was changed after this was approved. Check with them before you pay.') }}</p>
          <p v-if="!c.account.name" class="empty">{{ t('No bank account added yet.') }}</p>
          <dl v-else class="card">
            <div><dt>{{ t('Name on the account') }}</dt><dd>{{ c.account.account_name }}</dd></div>
            <div><dt>{{ t('Account number') }}</dt><dd>{{ c.account.account_number || `···· ${c.account.last_four}` }}</dd></div>
            <div><dt>{{ t('IFSC code') }}</dt><dd>{{ c.account.ifsc }}</dd></div>
          </dl>
          <button v-if="c.account.account_number" type="button" class="link" @click="copy">{{ copied ? t('Copied') : t('Copy account details') }}</button>
        </section>

        <section>
          <h2 class="section-title">{{ c.claim_type === 'Invoice' ? t('Invoice') : t('Bills') }}</h2>
          <ul v-if="c.files.length" class="files">
            <li v-for="f in c.files" :key="f.url">
              <span>{{ f.name }}<small>{{ size(f.size || 0) }}</small></span>
              <a :href="f.url" target="_blank" rel="noopener">{{ t('View') }}</a>
            </li>
          </ul>
          <p v-else class="empty">{{ t('The files are still being sent.') }}</p>
          <button v-if="view && c.files.length" type="button" class="link" :disabled="busy" @click="save">{{ t('Download') }}</button>
          <RouterLink v-if="c.record_link" :to="c.record_link" class="more">{{ t('Open the record') }}</RouterLink>
        </section>

        <button v-if="c.can_change && !changing" type="button" class="link" @click="changing = true">{{ t('Something wrong? Change it') }}</button>
        <template v-if="c.can_fix || changing">
          <Field v-if="c.claim_type === 'Invoice'" :label="t('Invoice date')" id="fix-date"><DateBox id="fix-date" v-model="fix.invoice_date" /></Field>
          <Field v-else :label="t('Total of the bills, in rupees')" id="fix-amount"><input id="fix-amount" v-model="fix.amount" type="number" min="1" step="0.01" class="box" /></Field>
          <Field :label="t('Add a new file')" id="fix-files" group>
            <Files v-model="fix.files" accept="image/*,application/pdf" :action="t('Take a photo or choose a file')" :hint="t('The files already sent stay with it.')" />
          </Field>
          <Field v-if="money.accounts.length" :label="t('Pay into')" id="fix-account"><SelectBox id="fix-account" v-model="fix.account" no-blank :options="accountOptions()" /></Field>
        </template>

        <Field v-if="returning" :label="t('What needs fixing?')" id="reason" required :hint="t('They see this with the claim.')">
          <textarea id="reason" ref="reasonBox" v-model="reason" class="box"></textarea>
        </Field>
        <p v-if="failure" class="error" role="alert">{{ failure }}</p>
      </template>
    </main>

    <footer v-if="c?.can_decide" class="actions">
      <template v-if="returning">
        <button type="button" class="primary outline" :disabled="busy" @click="returning = false">{{ t('Cancel') }}</button>
        <button type="button" class="primary" :disabled="busy || !reason.trim()" @click="act('send_back', { name: c.name, reason })">{{ t('Send back') }}</button>
      </template>
      <template v-else>
        <button type="button" class="primary outline" :disabled="busy" @click="startReturn">{{ t('Send back') }}</button>
        <button type="button" class="primary" :disabled="busy" @click="act('approve', { names: [c.name], seen: { [c.name]: c.modified } })">{{ t('Approve') }}</button>
      </template>
    </footer>
    <footer v-else-if="c?.can_pay" class="actions">
      <button type="button" class="primary" :disabled="busy" @click="act('mark_paid', { names: [c.name] })">{{ t('Mark as paid') }}</button>
    </footer>
    <footer v-else-if="changing" class="actions">
      <button type="button" class="primary outline" :disabled="busy" @click="load">{{ t('Cancel') }}</button>
      <button type="button" class="primary" :disabled="busy" @click="again">{{ busy ? t('Saving…') : t('Save changes') }}</button>
    </footer>
    <footer v-else-if="c?.can_fix" class="actions">
      <button type="button" class="primary" :disabled="busy" @click="again">{{ busy ? t('Sending…') : t('Send again') }}</button>
    </footer>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import StateBlock from '../../components/StateBlock.vue'
import Field from '../../components/form/Field.vue'
import DateBox from '../../components/form/DateBox.vue'
import Files from '../../components/form/Files.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import { finance, financeZip, uploadFile } from '../../api'
import { saveBlob } from '../../lib/csv'
import { size } from '../../lib/image'
import * as store from '../../lib/store'
import { loadAlerts } from '../../lib/alerts'
import { money, loadMine, accountOptions, rupees, on, kindOf, aboutOf } from '../../lib/finance'
import { session } from '../../session'
import { t, tv } from '../../i18n'

const route = useRoute()
const router = useRouter()
const c = ref(null)
const error = ref('')
const failure = ref('')
const busy = ref(false)
const returning = ref(false)
const changing = ref(false)
const reason = ref('')
const reasonBox = ref(null)
const copied = ref(false)
const fix = reactive({ amount: '', invoice_date: '', account: '', files: [] })
const payer = session.user.role === 'Finance Team'
// The list this claim is downloaded from; its owner has the files already.
const view = computed(() => (c.value.own ? '' : payer ? (c.value.status === 'Paid' ? 'paid' : 'pay') : 'all'))

const steps = computed(() => [
  { label: 'Submitted', when: c.value.submitted_on },
  { label: 'Approved', when: ['Approved', 'Paid'].includes(c.value.status) && c.value.decided_on, by: c.value.decided_by_name,
    wait: c.value.from_manager ? 'Waiting for the central team' : 'Waiting for the state manager' },
  { label: 'Paid', when: c.value.status === 'Paid' && c.value.paid_on, by: c.value.paid_by_name, wait: 'Waiting for the finance team' },
])

async function load() {
  error.value = ''
  try {
    c.value = await finance('claim', { name: route.params.name })
    changing.value = false
    Object.assign(fix, { amount: c.value.amount, invoice_date: c.value.invoice_date, account: c.value.account.name })
    if (c.value.can_fix || c.value.can_change) loadMine().catch(() => {})
  } catch (e) {
    error.value = e.message
  }
}

async function run(work) {
  busy.value = true
  failure.value = ''
  try {
    await work()
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
const act = (method, args) => run(async () => {
  await finance(method, args)
  returning.value = false
  await load()
  if (!payer) loadAlerts().catch(() => {})
})
const again = () => run(async () => {
  while (fix.files.length) {
    const f = fix.files[0]
    await uploadFile(await store.get(f.key), f.name, 'Finance Claim', c.value.name, 'bills')
    await store.del(f.key)
    fix.files = fix.files.slice(1)
  }
  const invoice = c.value.claim_type === 'Invoice'
  await finance('send_again', { name: c.value.name, account: fix.account, ...(invoice ? { invoice_date: fix.invoice_date } : { amount: fix.amount }) })
  await load()
})
const save = () => run(async () => saveBlob(`${c.value.name}.zip`, await financeZip({ view: view.value, names: JSON.stringify([c.value.name]) })))

async function startReturn() {
  returning.value = true
  await nextTick()
  reasonBox.value?.focus()
}
async function copy() {
  const a = c.value.account
  try {
    await navigator.clipboard.writeText(`${a.account_name}\n${a.account_number}\n${a.ifsc}`)
    copied.value = true
    setTimeout(() => (copied.value = false), 2000)
  } catch {
    failure.value = t('This browser did not allow copying. Select the number instead.')
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace(payer ? '/office/payments' : c.value?.own ? '/finance' : '/office/finance'))
onMounted(load)
</script>

<style scoped>
.claim-page { min-height: 100dvh; display: flex; flex-direction: column; }
.screen { flex: 1; min-height: 0; padding-bottom: 2.5rem; }
.callout.back { background: #faece9; color: var(--foreground); }
.callout.back strong { color: var(--danger); }
.warn { color: var(--warning); font-weight: 600; }
/* A line joins the steps; a filled dot is a step that has happened. */
.steps { list-style: none; margin: 0; padding: 0; }
.steps li { position: relative; display: flex; flex-direction: column; padding: 0 0 1.25rem 1.75rem; color: var(--muted-foreground); line-height: 1.4; }
.steps li::before { content: ''; position: absolute; left: 0; top: 0.25rem; width: 0.875rem; height: 0.875rem; border-radius: 50%; background: var(--border); }
.steps li:not(:last-child)::after { content: ''; position: absolute; left: calc(0.4375rem - 1px); top: 1.375rem; bottom: 0; width: 2px; background: var(--border); }
.steps li.done::before { background: var(--success); }
.steps li.done strong { color: var(--foreground); }
.steps li:last-child { padding-bottom: 0; }
.steps span { font-size: 0.875rem; }
section { display: flex; flex-direction: column; gap: 0.5rem; }
.card { margin: 0; padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.75rem; }
.card dt { color: var(--muted-foreground); font-size: 0.875rem; }
.card dd { margin: 0; font-weight: 600; overflow-wrap: anywhere; }
.files { list-style: none; margin: 0; padding: 0; border: 1px solid var(--border); border-radius: 5px; }
.files li { display: flex; align-items: center; gap: 1rem; padding: 0.75rem 1rem; }
.files li + li { border-top: 1px solid var(--border); }
.files span { flex: 1; min-width: 0; font-weight: 600; overflow-wrap: anywhere; }
.files small { display: block; color: var(--muted-foreground); font-weight: 400; }
.files a, .more { color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.5rem 0; }
button.link, .more { align-self: flex-start; }
.empty { color: var(--muted-foreground); }
.actions { position: sticky; bottom: 0; z-index: 1; display: flex; gap: 0.75rem; width: 100%; max-width: 28rem; margin: 0 auto; padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border); background: var(--background); }
.actions .primary { flex: 1; min-height: 3.5rem; }
</style>
<style>
.office .claim-page { min-height: 0; max-width: 40rem; }
@media (min-width: 1024px) { .office .claim-page .actions { position: static; margin: 0; max-width: none; padding: 1.5rem 0 0; border: 0; } }
</style>
