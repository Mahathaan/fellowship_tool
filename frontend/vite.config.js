import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { readFileSync, writeFileSync, rmSync, mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

// The built app is served by Frappe:
//   assets -> fellowship_tool/public/app   (at /assets/fellowship_tool/app/)
//   page   -> fellowship_tool/www/fellowship.html (at /fellowship, CSRF token injected)
const app = process.env.APP_ROOT || resolve(__dirname, '..')
const outDir = resolve(app, 'fellowship_tool/public/app')

const frappePage = {
  name: 'frappe-page',
  apply: 'build',
  closeBundle() {
    const index = resolve(outDir, 'index.html')
    const html = readFileSync(index, 'utf8').replace(
      '</head>',
      "<script>window.csrf_token = '{{ csrf_token }}'</script></head>",
    )
    mkdirSync(resolve(app, 'fellowship_tool/www'), { recursive: true })
    writeFileSync(resolve(app, 'fellowship_tool/www/fellowship.html'), html)
    rmSync(index)
  },
}

export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/assets/fellowship_tool/app/' : '/fellowship/',
  plugins: [vue(), frappePage],
  build: { outDir, emptyOutDir: true },
  server: {
    proxy: Object.fromEntries(
      ['/api', '/files'].map((p) => [
        p,
        { target: process.env.FRAPPE_URL || 'http://samvidhaan.localhost:8000', changeOrigin: true },
      ]),
    ),
  },
}))
