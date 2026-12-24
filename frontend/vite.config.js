import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { readFileSync, writeFileSync, rmSync, mkdirSync, readdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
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

    // Tell the service worker every file of this build, so it can store them all
    // and work offline. woff is left out: every browser we support takes woff2.
    const files = readdirSync(resolve(outDir, 'assets'))
      .filter((f) => !f.endsWith('.woff'))
      .map((f) => `assets/${f}`)
      .concat(['manifest.webmanifest', 'icon-192.png'])
      .sort()
    const version = createHash('sha1').update(files.join('\n')).digest('hex').slice(0, 10)
    const sw = resolve(app, 'fellowship_tool/www/fellowship-sw.js')
    writeFileSync(
      sw,
      readFileSync(sw, 'utf8')
        .replace(/^const VERSION = .*$/m, `const VERSION = 'fellowship-${version}'`)
        .replace(/^const PRECACHE = .*$/m, `const PRECACHE = ${JSON.stringify(files)}`),
    )
  },
}

export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/assets/fellowship_tool/app/' : '/fellowship/',
  plugins: [vue(), frappePage],
  build: {
    outDir,
    emptyOutDir: true,
    rollupOptions: {
      output: {
        // The entry names every file, so it changes with each build. Screens that import
        // from it would change too, and phones would download the whole app again.
        manualChunks: (id) =>
          id.includes('node_modules') || /(preload-helper|export-helper)/.test(id) ? (id.endsWith('.css') ? undefined : 'vendor')
            : /\/src\/(api|i18n|session|lib\/(seen|store))\.js$/.test(id) ? 'core' : undefined,
      },
    },
  },
  server: {
    proxy: Object.fromEntries(
      ['/api', '/files'].map((p) => [
        p,
        { target: process.env.FRAPPE_URL || 'http://samvidhaan.localhost:8000', changeOrigin: true },
      ]),
    ),
  },
}))
