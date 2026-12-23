<!-- Partner organisations: new names fellows typed wait here for a decision, above
     the list fellows pick from. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Partner organisations') }}</h1>
        <p class="sub">{{ t('Fellows pick from this list when they record a session or a client.') }}</p>
      </div>
      <div class="actions"><RouterLink to="/office/partners/new" class="btn solid">+ {{ t('Add a partner organisation') }}</RouterLink></div>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!data" kind="loading" />
    <template v-else>
      <p v-if="failure" class="error" role="alert">{{ failure }}</p>

      <section class="block">
        <h2 class="section-title">{{ t('Waiting for you') }}<span v-if="data.pending.length" class="n">{{ data.pending.length }}</span></h2>
        <div v-if="data.pending.length" class="scroll"><table v-cards class="table">
          <thead><tr><th>{{ t('Name a fellow typed') }}</th><th>{{ t('Added by') }}</th><th>{{ t('State') }}</th><th>{{ t('Records') }}</th><th>{{ t('What to do') }}</th></tr></thead>
          <tbody>
            <tr v-for="p in data.pending" :key="p.name">
              <td class="strong">{{ p.name }}</td>
              <td>{{ p.added_by_name || '—' }}</td>
              <td>{{ tv(p.state) }}</td>
              <td>{{ p.used }}</td>
              <td>
                <div class="acts">
                  <button type="button" class="btn solid" :disabled="busy" @click="act('approve', { name: p.name })">{{ t('Add to the list') }}</button>
                  <label class="sr" :for="`m-${p.name}`">{{ t('Merge into') }}</label>
                  <select :id="`m-${p.name}`" v-model="into[p.name]">
                    <option value="">{{ t('Merge into…') }}</option>
                    <option v-for="a in same(p)" :key="a.name" :value="a.name">{{ a.name }}</option>
                  </select>
                  <button type="button" class="btn outline" :disabled="busy || !into[p.name]" @click="act('merge', { name: p.name, into: into[p.name] })">{{ t('Merge') }}</button>
                  <button type="button" class="btn outline" :disabled="busy || p.used > 0" :title="p.used ? t('It is on records. Merge it instead.') : ''" @click="act('remove', { name: p.name })">{{ t('Remove') }}</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table></div>
        <StateBlock v-else kind="empty" icon="check" :title="t('Nothing waiting')" :message="t('New names fellows type appear here.')" />
      </section>

      <section class="block">
        <h2 class="section-title">{{ t('On the list') }}<span class="n">{{ data.approved.length }}</span></h2>
        <div v-if="data.approved.length" class="scroll"><table v-cards class="table">
          <thead><tr><th>{{ t('Organisation') }}</th><th>{{ t('Type') }}</th><th>{{ t('State') }}</th><th>{{ t('District') }}</th><th>{{ t('Records') }}</th></tr></thead>
          <tbody>
            <tr v-for="p in data.approved" :key="p.name">
              <td class="strong"><RouterLink :to="`/office/partners/${encodeURIComponent(p.name)}`">{{ p.name }}</RouterLink></td>
              <td>{{ t(p.organisation_type) }}</td>
              <td>{{ tv(p.state) }}</td>
              <td>{{ tv(p.district) || '—' }}</td>
              <td>{{ p.used }}</td>
            </tr>
          </tbody>
        </table></div>
        <StateBlock v-else kind="empty" :title="t('No partners in your state yet')" :message="t('Add one with the button above, or fellows can type them in a form.')" />
      </section>
    </template>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { partners } from '../../api'
import { loadAlerts } from '../../lib/alerts'
import { t, tv } from '../../i18n'

const data = ref(null)
const error = ref('')
const failure = ref('')
const busy = ref(false)
const into = reactive({})

const same = (p) => data.value.approved.filter((a) => a.state === p.state)

async function load() {
  error.value = ''
  try {
    const res = await partners('queue')
    for (const p of res.pending) into[p.name] ??= ''
    data.value = res
  } catch (e) {
    error.value = e.message
  }
}

async function act(method, args) {
  failure.value = ''
  busy.value = true
  try {
    await partners(method, args)
    await load()
    loadAlerts().catch(() => {})
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.n { margin-left: 0.5rem; font-weight: 400; opacity: 0.7; }
.acts { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
.acts select { max-width: 14rem; }
</style>
