import { createApp } from 'vue'
import '@fontsource/source-serif-4/latin-700.css'
import '@fontsource/source-sans-3/latin-400.css'
import '@fontsource/source-sans-3/latin-600.css'
import '@fontsource/source-sans-3/latin-700.css'
import '@fontsource/poppins/latin-500.css'
import '@knadh/oat/css/00-base.css'
import '@knadh/oat/css/01-theme.css'
import '@knadh/oat/css/button.css'
import '@knadh/oat/css/form.css'
import './theme.css'
import App from './App.vue'
import { router } from './router'
import { cards } from './lib/cards'
import { setupPwa, registerServiceWorker } from './lib/pwa'

setupPwa()
registerServiceWorker()

createApp(App).use(router).directive('cards', cards).mount('#app')
