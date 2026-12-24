import { createRouter, createWebHistory } from 'vue-router'
import { session, loadUser } from './session'
import { updated } from './lib/pwa'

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
      { path: '', component: () => import('./pages/Home.vue') },
      { path: 'records', component: () => import('./pages/records/List.vue') },
      { path: 'calendar', component: () => import('./pages/calendar/Calendar.vue') },
      { path: 'alerts', component: () => import('./pages/alerts/Alerts.vue') },
      { path: 'profile', component: () => import('./pages/Profile.vue') },
    ],
  },
  {
    // Managers, the central team and the finance team, on a computer or a phone.
    path: '/office',
    component: () => import('./layouts/Office.vue'),
    meta: { auth: true, office: true },
    children: [
      { path: '', component: () => import('./pages/office/Home.vue') },
      { path: 'validation', component: () => import('./pages/office/Queue.vue') },
      { path: 'validate/:slug/:name', component: () => import('./pages/validate/Check.vue') },
      { path: 'records', component: () => import('./pages/records/List.vue') },
      { path: 'records/:slug/:name', component: () => import('./pages/records/Detail.vue') },
      { path: 'records/:slug/:name/edit', component: () => import('./pages/records/Edit.vue') },
      { path: 'clients/:name', component: () => import('./pages/clients/Profile.vue') },
      { path: 'cases/:name', component: () => import('./pages/clients/Case.vue') },
      { path: 'fellows', component: () => import('./pages/office/Fellows.vue') },
      { path: 'fellows/add', component: () => import('./pages/office/AddFellows.vue') },
      { path: 'fellows/handover', component: () => import('./pages/office/Handover.vue') },
      { path: 'fellows/of/:user', component: () => import('./pages/office/Fellow.vue') },
      { path: 'hearings-due', component: () => import('./pages/office/HearingsDue.vue') },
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
      { path: 'alerts', component: () => import('./pages/alerts/Alerts.vue') },
      { path: 'menu', component: () => import('./pages/office/Menu.vue') },
      { path: 'finance', component: () => import('./pages/office/Claims.vue') },
      { path: 'finance/:name', component: () => import('./pages/finance/Claim.vue') },
      { path: 'my-finance', component: () => import('./pages/finance/Finance.vue') },
      { path: 'payments', component: () => import('./pages/office/Claims.vue') },
      { path: 'lists', component: () => import('./pages/Lists.vue') },
    ],
  },
  { path: '/records/:slug/:name', component: () => import('./pages/records/Detail.vue'), meta: { auth: true } },
  { path: '/records/:slug/:name/edit', component: () => import('./pages/records/Edit.vue'), meta: { auth: true } },
  { path: '/validate', redirect: '/office/validation' },
  { path: '/validate/:slug/:name', component: () => import('./pages/validate/Check.vue'), meta: { auth: true } },
  { path: '/add', component: () => import('./pages/AddNew.vue'), meta: { auth: true } },
  { path: '/add/awareness', component: () => import('./pages/awareness/Form.vue'), meta: { auth: true } },
  { path: '/add/awareness-report', component: () => import('./pages/awareness/ReportForm.vue'), meta: { auth: true } },
  { path: '/add/counselling', component: () => import('./pages/counselling/Form.vue'), meta: { auth: true } },
  { path: '/add/prelitigation', component: () => import('./pages/prelitigation/Form.vue'), meta: { auth: true } },
  { path: '/add/video', component: () => import('./pages/video/Form.vue'), meta: { auth: true } },
  { path: '/add/activity', component: () => import('./pages/activity/Form.vue'), meta: { auth: true } },
  { path: '/add/onboarding', component: () => import('./pages/onboarding/Form.vue'), meta: { auth: true } },
  { path: '/add/case-update', component: () => import('./pages/caseupdate/Form.vue'), meta: { auth: true } },
  { path: '/add/prelitigation-action', component: () => import('./pages/prelitigation/ActionForm.vue'), meta: { auth: true } },
  { path: '/add/invoice', component: () => import('./pages/finance/InvoiceForm.vue'), meta: { auth: true } },
  { path: '/add/reimbursement', component: () => import('./pages/finance/ReimbursementForm.vue'), meta: { auth: true } },
  { path: '/finance', component: () => import('./pages/finance/Finance.vue'), meta: { auth: true } },
  { path: '/finance/account', component: () => import('./pages/finance/AccountForm.vue'), meta: { auth: true } },
  { path: '/finance/:name', component: () => import('./pages/finance/Claim.vue'), meta: { auth: true } },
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

// Everyone but fellows works in /office, at any width. Links written for the
// phone screens they share with fellows open the same screen inside it.
const OFFICE_ROLES = ['State Manager', 'Coordinator', 'Central Team', 'Central Team IT', 'Project Manager']
const MIRRORED = [/^\/lists$/, /^\/alerts$/, /^\/records(\/|$)/, /^\/validate\/./, /^\/calendar$/, /^\/clients\/(?!new)[^/]+$/, /^\/cases\//, /^\/finance\/(?!account$)/]
const MOVED = { '/': '/office', '/profile': '/office/account', '/finance': '/office/my-finance' }
// These two have one job each and see nothing else.
const ONE_JOB = {
  'Video Editor': { home: '/office/editor', open: /^\/office\/(editor|account)(\/|$)/ },
  'Finance Team': { home: '/office/payments', open: /^\/office\/(payments$|account$|finance\/.)/ },
}

router.beforeEach(async (to) => {
  const user = await loadUser()
  if (to.meta.auth && !user) return '/login'
  if (to.meta.guest && user) return '/'
  if (to.path === '/login/code' && !session.mobile) return '/login'
  const job = ONE_JOB[user?.role]
  if (job) {
    if (to.path === '/profile') return '/office/account'
    if (/^\/finance\/./.test(to.path)) return '/office' + to.path
    if (!job.open.test(to.path)) return job.home
    return
  }
  if (OFFICE_ROLES.includes(user?.role) && !to.path.startsWith('/office')) {
    if (MOVED[to.path]) return { path: MOVED[to.path], query: to.query }
    if (MIRRORED.some((re) => re.test(to.path))) return { path: '/office' + to.path, query: to.query }
  }
})

const reopen = (to) => window.location.assign(router.resolve(to).href)

// Move to a newer build between screens: only on the way to one of the main ones,
// never into or out of a form.
router.beforeEach((to, from) => {
  const main = (r) => ['/', '/office'].includes(r.matched[0]?.path)
  if (updated && main(from) && main(to) && to.path !== from.path) {
    reopen(to)
    return false
  }
})

// A screen of a build the server no longer has: open it afresh, once.
router.onError((e, to) => {
  if (!/dynamically imported module|module script|preload/i.test(e.message)) return
  try {
    if (sessionStorage.getItem('reopened') === to.fullPath) return
    sessionStorage.setItem('reopened', to.fullPath)
  } catch {}
  reopen(to)
})
router.afterEach((to, from, failure) => { if (!failure) try { sessionStorage.removeItem('reopened') } catch {} })
