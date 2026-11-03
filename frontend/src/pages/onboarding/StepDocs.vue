<template>
  <Field :label="t('Documents collected')" id="documents" group>
    <Files v-model="d.documents" accept="image/*,application/pdf" :action="t('Add documents')"
      :hint="t('Photos or PDFs of the client\'s papers')" />
  </Field>
  <Field :label="t('Consent form')" id="consent" group>
    <Files v-model="d.consent_form" accept="image/*,application/pdf" :action="t('Add consent form')" :hint="t('Signed by the client')" />
  </Field>
  <Field :label="t('Vakalatnama')" id="vakalatnama" group>
    <Files v-model="d.vakalatnama" accept="image/*,application/pdf" :action="t('Add vakalatnama')" :hint="t('Signed and stamped')" />
  </Field>
  <p class="callout">{{ t('Hearings from this case will appear on your calendar.') }}</p>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Files from '../../components/form/Files.vue'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
</script>
