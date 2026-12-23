// Where each role can go: the sidebar on a computer, the Menu tab on a phone.
import { attention } from './alerts'

const NATIONAL = ['Central Team', 'Central Team IT', 'Project Manager']
const only = (roles, item) => (user) => (roles.includes(user.role) ? item() : null)

const ITEMS = [
  only(['Video Editor'], () => ({ to: '/office/editor', label: 'Videos to edit' })),
  only(['Finance Team'], () => ({ to: '/office/payments', label: 'Payments', also: '/office/finance' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office', label: 'Home', exact: true })),
  only(['State Manager', 'Coordinator', 'Central Team', 'Central Team IT'], () => ({ to: '/office/validation', label: 'Validation', badge: attention.validations, also: '/office/validate' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/records', label: 'Records' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/fellows', label: 'Fellows', badge: attention.applications })),
  only(['State Manager', 'Central Team IT', 'Project Manager'], () => ({ to: '/office/partners', label: 'Partner organisations', badge: attention.partners })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/calendar', label: 'Calendar' })),
  only(['State Manager', ...NATIONAL], () => ({ to: '/office/finance', label: 'Finance', badge: attention.finance.to_approve, also: '/office/my-finance' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/issues', label: 'Systemic issues' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/reports', label: 'Reports' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/ask', label: 'Ask Nyaaya' })),
  only(['State Manager', 'Coordinator', ...NATIONAL], () => ({ to: '/office/videos', label: 'Videos' })),
  only(['State Manager', 'Central Team IT', 'Project Manager'], () => ({ to: '/office/lists', label: 'Lists' })),
]
export const navItems = (user) => ITEMS.map((f) => f(user)).filter(Boolean)

export const ROLE = {
  'State Manager': 'State manager', Coordinator: 'Coordinator', 'Central Team': 'Central team', 'Central Team IT': 'Central team IT',
  'Project Manager': 'Programme manager', 'Video Editor': 'Video editor', 'Finance Team': 'Finance team',
}

const TABS = [
  { to: '/office', icon: 'home', label: 'Home', exact: true },
  { to: '/office/records', icon: 'records', label: 'Records' },
  { to: '/office/calendar', icon: 'calendar', label: 'Calendar' },
  { to: '/office/alerts', icon: 'alerts', label: 'Alerts' },
  { to: '/office/menu', icon: 'menu', label: 'Menu' },
]
const ACCOUNT = { to: '/office/account', icon: 'profile', label: 'Profile' }
export const phoneTabs = (user) =>
  user.role === 'Finance Team' ? [{ to: '/office/payments', icon: 'records', label: 'Payments' }, ACCOUNT]
    : user.role === 'Video Editor' ? [{ to: '/office/editor', icon: 'video', label: 'Videos' }, ACCOUNT]
      : TABS
