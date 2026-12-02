<template>
  <Field :label="t('What are you sharing?')" id="kind" required group>
    <Choices v-model="d.kind" name="kind" :options="KINDS" />
  </Field>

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

  <Field :label="t(d.kind === 'Audio' ? 'Link to the audio' : 'Link to the video')" id="link" required :error="t(errors.raw_video_url || '')"
    :hint="t(d.kind === 'Audio' ? 'Up to 5 minutes. Record somewhere quiet.' : 'Up to 5 minutes. Record in landscape if you can.')">
    <input id="link" v-model="d.raw_video_url" class="box" type="url" inputmode="url" autocomplete="off"
      autocapitalize="off" spellcheck="false" placeholder="https://drive.google.com/…" :aria-invalid="!!errors.raw_video_url" />
  </Field>

  <Field v-if="d.kind !== 'Feedback video'" :label="t('Caption suggestion')" id="caption">
    <textarea id="caption" v-model="d.caption_suggestions" class="box"></textarea>
  </Field>

  <p class="callout">
    {{ t(d.kind === 'Audio' ? "Upload the audio to Nyaaya's shared Drive folder first, then paste its link here. Check that Nyaaya's team can open it." : "Upload the video to Nyaaya's shared Drive folder first, then paste its link here. Check that Nyaaya's team can open it.") }}
  </p>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import Icon from '../../components/Icon.vue'
import { KINDS } from './options'
import { formOptions } from '../../lib/formOptions'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
</script>
