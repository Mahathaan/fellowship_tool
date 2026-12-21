import { createRouter, createWebHistory } from 'vue-router'
import { session, loadUser } from './session'

const FORMS = {
  awareness: 'Awareness session',
  counselling: 'Client counselling',
  prelitigation: 'Pre-litigation support',
  onboarding: 'New client onboarding',
  activity: 'Additional activity',
  video: 'Upload a video',
  client: 'New client',
}

const soon = (title) => ({ component: () => import('./pages/Soon.vue'), props: { title } })

const routes = [
  {
    path: '/',
    component: () => import('./layouts/Tabs.vue'),
    meta: { auth: true },
    children: [
      { path: '', component: () => import('./pages/HomeSwitch.vue') },
      { path: 'records', component: () => import('./pages/records/List.vue') },
      { path: 'calendar', component: () => import('./pages/calendar/Calendar.vue') },
      { path: 'alerts', component: () => import('./pages/alerts/Alerts.vue') },
      { path: 'profile', component: () => import('./pages/Profile.vue') },
    ],
  },
  {
    // Desktop screens for managers and the central team.
    path: '/office',
    component: () => import('./layouts/Office.vue'),
    meta: { auth: true, office: true },
    children: [
      { path: '', component: () => import('./pages/office/Home.vue') },
      { path: 'validation', component: () => import('./pages/office/Queue.vue') },
      { path: 'validate/:slug/:name', component: () => import('./pages/validate/Check.vue') },
      { path: 'records', component: () => import('./pages/records/List.vue') },
      { path: 'records/:slug/:name', component: () => import('./pages/records/Detail.vue') },
      { path: 'clients/:name', component: () => import('./pages/clients/Profile.vue') },
      { path: 'cases/:name', component: () => import('./pages/clients/Case.vue') },
      { path: 'fellows', component: () => import('./pages/office/Fellows.vue') },
      { path: 'fellows/add', component: () => import('./pages/office/AddFellows.vue') },
      { path: 'fellows/applications', component: () => import('./pages/office/Applications.vue') },
      { path: 'partners', component: () => import('./pages/office/Partners.vue') },
      { path: 'partners/new', component: () => import('./pages/office/PartnerEdit.vue') },
      { path: 'partners/:name', component: () => import('./pages/office/PartnerEdit.vue') },
      { path: 'calendar', component: () => import('./pages/calendar/Calendar.vue') },
      { path: 'issues', component: () => import('./pages/office/Issues.vue') },
      { path: 'reports', component: () => import('./pages/office/Reports.vue') },
      { path: 'ask', component: () => import('./pages/office/Ask.vue') },
      { path: 'videos', component: () => import('./pages/office/Videos.vue') },
      { path: 'editor', component: () => import('./pages/office/EditorQueue.vue') },
      { path: 'editor/:name', component: () => import('./pages/office/EditorVideo.vue') },
      { path: 'account', component: () => import('./pages/Profile.vue') },
      { path: 'lists', component: () => import('./pages/Lists.vue') },
    ],
  },
  { path: '/records/:slug/:name', component: () => import('./pages/records/Detail.vue'), meta: { auth: true } },
  { path: '/validate', component: () => import('./pages/validate/Queue.vue'), meta: { auth: true } },
  { path: '/validate/:slug/:name', component: () => import('./pages/validate/Check.vue'), meta: { auth: true } },
  { path: '/add', component: () => import('./pages/AddNew.vue'), meta: { auth: true } },
  { path: '/add/awareness', component: () => import('./pages/awareness/Form.vue'), meta: { auth: true } },
  { path: '/add/counselling', component: () => import('./pages/counselling/Form.vue'), meta: { auth: true } },
  { path: '/add/prelitigation', component: () => import('./pages/prelitigation/Form.vue'), meta: { auth: true } },
  { path: '/add/video', component: () => import('./pages/video/Form.vue'), meta: { auth: true } },
  { path: '/add/activity', component: () => import('./pages/activity/Form.vue'), meta: { auth: true } },
  { path: '/add/onboarding', component: () => import('./pages/onboarding/Form.vue'), meta: { auth: true } },
  { path: '/add/prelitigation-action', component: () => import('./pages/prelitigation/ActionForm.vue'), meta: { auth: true } },
  { path: '/add/:kind/done', component: () => import('./pages/Done.vue'), meta: { auth: true } },
  { path: '/clients/new', component: () => import('./pages/clients/NewClient.vue'), meta: { auth: true } },
  { path: '/clients', component: () => import('./pages/clients/List.vue'), meta: { auth: true } },
  { path: '/clients/:name', component: () => import('./pages/clients/Profile.vue'), meta: { auth: true } },
  { path: '/videos', component: () => import('./pages/videos/List.vue'), meta: { auth: true } },
  { path: '/cases/:name', component: () => import('./pages/clients/Case.vue'), meta: { auth: true } },
  { path: '/add/client', redirect: '/clients/new' },
  {
    path: '/add/:kind',
    component: () => import('./pages/Soon.vue'),
    props: (route) => ({ title: FORMS[route.params.kind] || 'Add new' }),
    meta: { auth: true, back: true },
  },
  { path: '/lists', component: () => import('./pages/Lists.vue'), meta: { auth: true } },
  { path: '/training', component: () => import('./pages/Training.vue'), meta: { auth: true } },
  { path: '/training/share', component: () => import('./pages/ShareResource.vue'), meta: { auth: true } },
  { path: '/ask', component: () => import('./pages/ask/Inbox.vue'), meta: { auth: true } },
  { path: '/ask/:name', component: () => import('./pages/ask/Question.vue'), meta: { auth: true } },
  { path: '/welcome', component: () => import('./pages/Welcome.vue'), meta: { auth: true } },
  { path: '/login', component: () => import('./pages/Login.vue'), meta: { guest: true } },
  { path: '/login/code', component: () => import('./pages/Code.vue'), meta: { guest: true } },
  { path: '/apply', component: () => import('./pages/Apply.vue'), meta: { guest: true } },
  { path: '/:rest(.*)*', redirect: '/' },
]

export const router = createRouter({
  history: createWebHistory('/fellowship/'),
  routes,
  scrollBehavior: (to, from, saved) => saved || { top: 0 },
})

// Managers and the central team on a wide screen work in /office; the phone
// screens they share with fellows open inside it.
const OFFICE_ROLES = ['State Manager', 'Coordinator', 'Central Team', 'Central Team IT', 'Project Manager']
const wide = () => typeof window !== 'undefined' && window.matchMedia('(min-width: 1024px)').matches
const MIRRORED = [/^\/lists$/, /^\/records(\/|$)/, /^\/validate\/./, /^\/calendar$/, /^\/clients\/(?!new)[^/]+$/, /^\/cases\//, /^\/profile$/]

router.beforeEach(async (to) => {
  const user = await loadUser()
  if (to.meta.auth && !user) return '/login'
  if (to.meta.guest && user) return '/'
  if (to.path === '/login/code' && !session.mobile) return '/login'
  // The video editor has one job, on a computer: the videos sent for editing.
  if (user?.role === 'Video Editor') {
    if (to.path === '/profile') return '/office/account'
    if (!/^\/office\/(editor|account)(\/|$)/.test(to.path)) return '/office/editor'
    return
  }
  // The central team has no phone home of its own, so it always works here.
  const national = ['Central Team', 'Central Team IT', 'Project Manager'].includes(user?.role)
  if (user && OFFICE_ROLES.includes(user.role) && (wide() || national) && !to.path.startsWith('/office')) {
    if (to.path === '/') return '/office'
    if (to.path === '/validate') return { path: '/office/validation', query: to.query }
    if (to.path === '/profile') return { path: '/office/account', query: to.query }
    if (MIRRORED.some((re) => re.test(to.path))) return { path: '/office' + to.path, query: to.query }
  }
})
