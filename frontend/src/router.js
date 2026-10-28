import { createRouter, createWebHistory } from 'vue-router'
import { session, loadUser } from './session'

const routes = [
  { path: '/', component: () => import('./pages/Home.vue'), meta: { auth: true } },
  { path: '/welcome', component: () => import('./pages/Welcome.vue'), meta: { auth: true } },
  { path: '/login', component: () => import('./pages/Login.vue'), meta: { guest: true } },
  { path: '/login/code', component: () => import('./pages/Code.vue'), meta: { guest: true } },
  { path: '/:rest(.*)*', redirect: '/' },
]

export const router = createRouter({ history: createWebHistory('/fellowship/'), routes })

router.beforeEach(async (to) => {
  const user = await loadUser()
  if (to.meta.auth && !user) return '/login'
  if (to.meta.guest && user) return '/'
  if (to.path === '/login/code' && !session.mobile) return '/login'
})
