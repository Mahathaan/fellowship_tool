<!-- Where someone is paid. The number is typed twice because a wrong digit pays a stranger. -->
<template>
  <main class="screen">
    <BackButton @back="back" />
    <header>
      <h1>{{ editing ? t('Change bank account') : t('Where should we pay you?') }}</h1>
      <p class="intro">{{ editing ? t('Type the details again. Anything not paid yet will go to the new account.') : t('Every invoice and claim uses this account unless you choose another.') }}</p>
    </header>
    <form @submit.prevent="save">
      <Field :label="t('Name on the account')" id="holder" required :error="errors.account_name">
        <input id="holder" v-model="f.account_name" class="box" autocomplete="off" :aria-invalid="!!errors.account_name" />
      </Field>
      <Field :label="t('Account number')" id="number" required :error="errors.account_number">
        <input id="number" v-model="f.account_number" class="box" inputmode="numeric" autocomplete="off" :aria-invalid="!!errors.account_number" />
      </Field>
      <Field :label="t('Type the account number again')" id="again" required :error="errors.again">
        <input id="again" v-model="f.again" class="box" inputmode="numeric" autocomplete="off" :aria-invalid="!!errors.again" @paste.prevent />
      </Field>
      <Field :label="t('IFSC code')" id="ifsc" required :hint="t('On your cheque book or passbook, like ABCD0123456')" :error="errors.ifsc">
        <input id="ifsc" v-model="f.ifsc" class="box ifsc" maxlength="11" autocomplete="off" autocapitalize="characters" :aria-invalid="!!errors.ifsc" />
      </Field>
      <label v-if="others" class="default"><input v-model="f.is_default" type="checkbox" /> {{ t('Use this account unless I choose another') }}</label>
      <p class="callout">{{ t('Only the finance team sees the full number. The people who approve your claims see the last four digits.') }}</p>
      <p v-if="failure" class="error" role="alert">{{ failure }}</p>
      <button type="submit" class="primary" :disabled="busy">{{ busy ? t('Saving…') : t('Save account') }}</button>
    </form>
  </main>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Field from '../../components/form/Field.vue'
import { finance } from '../../api'
import { money, keep } from '../../lib/finance'
import { t } from '../../i18n'

const route = useRoute()
const router = useRouter()
const old = computed(() => money.accounts.find((a) => a.name === route.query.edit))
const editing = computed(() => !!route.query.edit)
const others = computed(() => money.accounts.length > (editing.value ? 1 : 0))
const f = reactive({ account_name: old.value?.account_name || '', account_number: '', again: '', ifsc: old.value?.ifsc || '', is_default: !!old.value?.is_default })
const errors = ref({})
const failure = ref('')
const busy = ref(false)
const digits = (s) => s.replace(/\s/g, '')

async function save() {
  const e = {}
  if (!f.account_name.trim()) e.account_name = t('Enter the name on the account.')
  if (!/^\d{9,18}$/.test(digits(f.account_number))) e.account_number = t('Check the account number. It has 9 to 18 digits.')
  else if (digits(f.account_number) !== digits(f.again)) e.again = t('The two numbers are not the same.')
  if (!/^[A-Z]{4}0[A-Z0-9]{6}$/.test(f.ifsc.trim().toUpperCase())) e.ifsc = t('Check the IFSC code. It has 11 letters and numbers, like ABCD0123456.')
  errors.value = e
  if (Object.keys(e).length) return
  busy.value = true
  failure.value = ''
  try {
    money.accounts = await finance('save_account', {
      account_name: f.account_name, account_number: digits(f.account_number), ifsc: f.ifsc, name: route.query.edit || null, is_default: f.is_default ? 1 : 0,
    })
    keep()
    back()
  } catch (err) {
    failure.value = err.message
  } finally {
    busy.value = false
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/finance'))
</script>

<style scoped>
form { display: flex; flex-direction: column; gap: 1.5rem; }
.ifsc { text-transform: uppercase; }
.default { display: flex; align-items: center; gap: 0.75rem; min-height: 2.75rem; font-weight: 600; }
.default input { width: 1.5rem; height: 1.5rem; margin: 0; }
</style>
