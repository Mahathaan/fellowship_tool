<!-- One partner organisation's full profile: who it is, who to speak to, who at
     Nyaaya looks after it, and where to find it online. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <RouterLink to="/office/partners" class="back">← {{ t('Partner organisations') }}</RouterLink>
        <h1>{{ name ? name : t('Add a partner organisation') }}</h1>
      </div>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!form" kind="loading" />

    <form v-else class="card" novalidate @submit.prevent="save">
      <p v-if="failure" class="error" role="alert">{{ failure }}</p>

      <h2 class="section-title">{{ t('The organisation') }}</h2>
      <div class="grid">
        <Field v-if="!name" :label="t('Organisation name')" id="organisation_name" required :error="errors.organisation_name">
          <input id="organisation_name" v-model="form.organisation_name" class="box" autocomplete="off" />
        </Field>
        <Field :label="t('Type')" id="organisation_type" required>
          <SelectBox id="organisation_type" v-model="form.organisation_type" no-blank :options="TYPES" />
        </Field>
        <Field v-if="!name && !stateFixed" :label="t('State')" id="state" required :error="errors.state">
          <SelectBox id="state" v-model="form.state" :options="states" @update:model-value="form.district = ''" />
        </Field>
        <Field :label="t('District')" id="district">
          <SelectBox id="district" v-model="form.district" :options="districts" />
        </Field>
        <Field :label="t('Place or area')" id="place">
          <input id="place" v-model="form.place" class="box" autocomplete="off" />
        </Field>
        <Field :label="t('Working together since')" id="partnership_since">
          <DateBox id="partnership_since" v-model="form.partnership_since" />
        </Field>
      </div>
      <Field :label="t('Address')" id="contact_address">
        <textarea id="contact_address" v-model="form.contact_address" class="box"></textarea>
      </Field>
      <Field :label="t('Focus area')" id="focus_area">
        <textarea id="focus_area" v-model="form.focus_area" class="box"></textarea>
      </Field>

      <h2 class="section-title">{{ t('Who to speak to') }}</h2>
      <div class="grid">
        <Field :label="t('Name')" id="contact_person">
          <input id="contact_person" v-model="form.contact_person" class="box" autocomplete="off" />
        </Field>
        <Field :label="t('Their role at the organisation')" id="contact_designation">
          <input id="contact_designation" v-model="form.contact_designation" class="box" autocomplete="off" />
        </Field>
        <Field :label="t('Phone number')" id="contact_number">
          <input id="contact_number" v-model="form.contact_number" class="box" inputmode="tel" autocomplete="off" />
        </Field>
        <Field :label="t('Email')" id="contact_email">
          <input id="contact_email" v-model="form.contact_email" class="box" type="email" autocomplete="off" />
        </Field>
        <Field :label="t('Nyaaya point of contact')" id="nyaaya_poc">
          <input id="nyaaya_poc" v-model="form.nyaaya_poc" class="box" autocomplete="off" />
        </Field>
      </div>

      <h2 class="section-title">{{ t('Website and social media') }}</h2>
      <div v-for="(s, i) in form.socials" :key="i" class="link-row">
        <label class="sr" :for="`p-${i}`">{{ t('Platform') }}</label>
        <SelectBox :id="`p-${i}`" v-model="s.platform" no-blank :options="PLATFORMS" />
        <label class="sr" :for="`u-${i}`">{{ t('Link') }}</label>
        <input :id="`u-${i}`" v-model="s.url" class="box" type="url" placeholder="https://" autocomplete="off" />
        <button type="button" class="btn outline" @click="form.socials.splice(i, 1)">{{ t('Remove') }}</button>
      </div>
      <div><button type="button" class="btn outline" @click="form.socials.push({ platform: 'Website', url: '' })">+ {{ t('Add a link') }}</button></div>

      <div class="row">
        <button type="submit" class="btn solid" :disabled="busy">{{ busy ? t('Saving…') : t('Save') }}</button>
        <RouterLink to="/office/partners" class="btn outline">{{ t('Cancel') }}</RouterLink>
      </div>
    </form>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Field from '../../components/form/Field.vue'
import DateBox from '../../components/form/DateBox.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import StateBlock from '../../components/StateBlock.vue'
import { partners, getList } from '../../api'
import { session } from '../../session'
import { t } from '../../i18n'

const route = useRoute()
const router = useRouter()
const name = computed(() => route.params.name || '')
const stateFixed = !!session.user.state
const form = ref(null)
const states = ref([])
const allDistricts = ref([])
const error = ref('')
const failure = ref('')
const errors = ref({})
const busy = ref(false)

const option = (v) => ({ value: v, label: v })
const TYPES = ['NGO', 'CBO', 'School', 'College', 'Government', 'Legal Aid Clinic', 'Other'].map(option)
const PLATFORMS = ['Website', 'Facebook', 'Instagram', 'X', 'LinkedIn', 'YouTube', 'WhatsApp', 'Other'].map(option)
const districts = computed(() =>
  allDistricts.value.filter((d) => d.state === form.value?.state).map((d) => ({ value: d.name, label: d.district_name })),
)

const blank = () => ({
  organisation_name: '', organisation_type: 'NGO', state: session.user.state || '', district: '', place: '',
  partnership_since: '', contact_address: '', focus_area: '', contact_person: '', contact_designation: '',
  contact_number: '', contact_email: '', nyaaya_poc: '', socials: [],
})

async function load() {
  error.value = ''
  try {
    const [d, s] = await Promise.all([getList('District', ['name', 'district_name', 'state']), session.user.state ? [] : getList('State', ['name'])])
    allDistricts.value = d
    states.value = s.map((r) => option(r.name))
    form.value = name.value ? await partners('detail', { name: name.value }) : blank()
  } catch (e) {
    error.value = e.message
  }
}

async function save() {
  errors.value = {}
  failure.value = ''
  if (!name.value && !form.value.organisation_name.trim()) errors.value.organisation_name = t('Enter the organisation’s name.')
  if (!name.value && !form.value.state) errors.value.state = t('Choose a state.')
  if (Object.keys(errors.value).length) return
  busy.value = true
  try {
    const { organisation_name, ...rest } = form.value
    await partners('save', { values: { ...rest, ...(name.value ? {} : { organisation_name }) }, name: name.value || undefined })
    router.push('/office/partners')
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}

onMounted(load)
watch(name, load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.card { display: flex; flex-direction: column; gap: 1.25rem; padding: 1.5rem; border: 1px solid var(--border); border-radius: 6px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: 1.25rem; }
.link-row { display: grid; grid-template-columns: 10rem 1fr auto; gap: 0.75rem; align-items: center; }
.row { display: flex; gap: 0.75rem; flex-wrap: wrap; }
.back { color: var(--primary); font-weight: 600; text-underline-offset: 3px; }
@media (max-width: 700px) { .link-row { grid-template-columns: 1fr; } }
</style>
