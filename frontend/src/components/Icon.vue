<!-- Icons from the Nyaaya Figma file, drawn in currentColor so state colours them. -->
<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" :stroke-width="width"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path v-for="d in paths[name]" :key="d" :d="d" />
  </svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ name: String, size: { type: Number, default: 24 } })

const paths = {
  home: ['M3 10.5L12 3L21 10.5V20C21 20.2652 20.8946 20.5196 20.7071 20.7071C20.5196 20.8946 20.2652 21 20 21H15V15H9V21H4C3.73478 21 3.48043 20.8946 3.29289 20.7071C3.10536 20.5196 3 20.2652 3 20V10.5Z'],
  records: ['M8 6H20M8 12H20M8 18H20M4 6H4.01M4 12H4.01M4 18H4.01'],
  calendar: [
    'M19 5H5C3.89543 5 3 5.89543 3 7V19C3 20.1046 3.89543 21 5 21H19C20.1046 21 21 20.1046 21 19V7C21 5.89543 20.1046 5 19 5Z',
    'M3 10H21M8 3V7M16 3V7',
  ],
  alerts: ['M10.3 21C10.4674 21.3044 10.7134 21.5583 11.0125 21.7352C11.3115 21.912 11.6526 22.0053 12 22.0053C12.3474 22.0053 12.6885 21.912 12.9875 21.7352C13.2866 21.5583 13.5326 21.3044 13.7 21M6 8C6 6.4087 6.63214 4.88258 7.75736 3.75736C8.88258 2.63214 10.4087 2 12 2C13.5913 2 15.1174 2.63214 16.2426 3.75736C17.3679 4.88258 18 6.4087 18 8C18 15 21 17 21 17H3C3 17 6 15 6 8Z'],
  profile: [
    'M12 12C14.2091 12 16 10.2091 16 8C16 5.79086 14.2091 4 12 4C9.79086 4 8 5.79086 8 8C8 10.2091 9.79086 12 12 12Z',
    'M4 21C4 18.8783 4.84285 16.8434 6.34315 15.3431C7.84344 13.8429 9.87827 13 12 13C14.1217 13 16.1566 13.8429 17.6569 15.3431C19.1571 16.8434 20 18.8783 20 21',
  ],
  plus: ['M12 5V19M5 12H19'],
  back: ['M17 16L13 12L17 8M11 16L7 12L11 8'],
  chevron: ['M9 18L15 12L9 6'],
  down: ['M6 9L12 15L18 9'],
  upload: ['M12 16V4M17 9L12 4L7 9M4 20H20'],
  search: ['M11 19C15.4183 19 19 15.4183 19 11C19 6.58172 15.4183 3 11 3C6.58172 3 3 6.58172 3 11C3 15.4183 6.58172 19 11 19Z', 'M21 21L16.65 16.65'],
  file: [
    'M14 3H7C6.46957 3 5.96086 3.21071 5.58579 3.58579C5.21071 3.96086 5 4.46957 5 5V19C5 19.5304 5.21071 20.0391 5.58579 20.4142C5.96086 20.7893 6.46957 21 7 21H17C17.5304 21 18.0391 20.7893 18.4142 20.4142C18.7893 20.0391 19 19.5304 19 19V8L14 3Z',
    'M14 3V8H19',
  ],
}

// Nav icons are drawn at 1.8 in the design, action icons at 2 and 2.2.
const width = computed(() => ({ plus: 2.2, back: 2, chevron: 2, down: 2, search: 2 })[props.name] || 1.8)
</script>
