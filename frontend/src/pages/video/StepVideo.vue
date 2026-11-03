<template>
  <Field :label="t('Title')" id="title" required :error="t(errors.video_title || '')">
    <input id="title" v-model="d.video_title" class="box" :aria-invalid="!!errors.video_title" />
  </Field>

  <Field :label="t('Topic')" id="topic">
    <SelectBox id="topic" v-model="d.topic" :placeholder="t('Choose a topic')" :options="formOptions.video_topic" />
  </Field>

  <Field :label="t('My target date')" id="deadline" required :error="t(errors.deadline || '')">
    <div class="with-icon">
      <input id="deadline" v-model="d.deadline" type="date" class="box" :aria-invalid="!!errors.deadline" />
      <Icon name="calendar" />
    </div>
  </Field>

  <Field :label="t('Link to the video')" id="link" required :error="t(errors.raw_video_url || '')"
    :hint="t('Up to 5 minutes. Record in landscape if you can.')">
    <input id="link" v-model="d.raw_video_url" class="box" type="url" inputmode="url" autocomplete="off"
      autocapitalize="off" spellcheck="false" placeholder="https://drive.google.com/…" :aria-invalid="!!errors.raw_video_url" />
  </Field>

  <Field :label="t('Caption suggestion')" id="caption">
    <textarea id="caption" v-model="d.caption_suggestions" class="box"></textarea>
  </Field>

  <p class="callout">
    {{ t("Upload the video to Nyaaya's shared Drive folder first, then paste its link here. Check that Nyaaya's team can open it.") }}
  </p>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import Icon from '../../components/Icon.vue'
import { formOptions } from '../../lib/formOptions'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
</script>
