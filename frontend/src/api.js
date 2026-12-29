// Frappe's REST API. Same origin in production (served by Frappe) and in dev (Vite proxy).

import { forgetSeen } from './lib/seen'

export class ApiError extends Error {
  constructor(message, { offline = false, status = 0 } = {}) {
    super(message)
    this.offline = offline
    this.status = status
  }
}

const NO_SIGNAL = 'No connection. Check your signal and try again.'
export const isOffline = (e) => e instanceof ApiError && e.offline

function csrf() {
  const t = window.csrf_token
  return t && !t.startsWith('{{') ? t : ''
}

// Frappe puts user-facing errors in _server_messages: a JSON list of JSON strings.
function message(body) {
  try {
    const first = JSON.parse(JSON.parse(body._server_messages)[0])
    // Frappe wraps names in <strong>; show the words, never markup.
    return new DOMParser().parseFromString(first.message, 'text/html').body.textContent
  } catch {
    return ''
  }
}

// The page is opened from the phone's own copy, so its token can belong to an earlier
// login. The server then refuses once; ask for the current token and send again.
const badToken = (body) => body.exc_type === 'CSRFTokenError'
async function renewToken() {
  window.csrf_token = (await whoAmI()).csrf_token
}

export async function call(method, args, { get = false, retried = false } = {}) {
  let res
  // A FormData body (a file) carries its own content type, boundary included.
  const upload = args instanceof FormData
  try {
    res = await fetch(`/api/method/${method}${get && args ? `?${new URLSearchParams(args)}` : ''}`, {
      method: get ? 'GET' : 'POST',
      headers: {
        Accept: 'application/json',
        ...(get || upload ? {} : { 'Content-Type': 'application/json' }),
        ...(csrf() ? { 'X-Frappe-CSRF-Token': csrf() } : {}),
      },
      body: get ? undefined : upload ? args : JSON.stringify(args || {}),
    })
  } catch {
    throw new ApiError(NO_SIGNAL, { offline: true })
  }
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    if (badToken(body) && !retried) {
      await renewToken()
      return call(method, args, { get, retried: true })
    }
    throw new ApiError(
      message(body) ||
        (res.status === 429 ? 'Too many tries. Wait a minute and try again.' : 'Something went wrong. Try again.'),
      { status: res.status },
    )
  }
  return body.message
}

const OTP = 'fellowship_tool.nyaaya_fellowship.otp'
export const sendCode = (mobile) => call(`${OTP}.send_otp`, { mobile })
export const verifyCode = (mobile, otp) => call(`${OTP}.verify_otp`, { mobile, otp })
const PWA = 'fellowship_tool.nyaaya_fellowship.pwa'
export const whoAmI = (have) => call(`${PWA}.bootstrap`, have ? { have } : null, { get: true })
export const dashboard = () => call(`${PWA}.dashboard`, null, { get: true })
export const alerts = () => call(`${PWA}.alerts`, null, { get: true })
export const markApprovalSeen = (name) => call(`${PWA}.mark_approval_seen`, { name })
export const chooseWhatsapp = (on) => call('fellowship_tool.nyaaya_fellowship.whatsapp.choose', { on: on ? 1 : 0 })
export const logout = () => call('logout')

// After a change, what the phone remembers of the lists is out of date.
const change = (method, args) => call(method, args).finally(forgetSeen)

export const insertDoc = (doc) => change('frappe.client.insert', { doc })
export const setValue = (doctype, name, fieldname) => change('frappe.client.set_value', { doctype, name, fieldname })
export const getList = (doctype, fields, filters, limit = 500) =>
  call('frappe.client.get_list', { doctype, fields, filters, limit_page_length: limit })

// XHR rather than fetch: only XHR reports upload progress.
export function uploadFile(blob, filename, doctype, docname, fieldname, onProgress, retried = false) {
  const form = new FormData()
  form.append('file', blob, filename)
  form.append('is_private', '1')
  form.append('doctype', doctype)
  form.append('docname', docname)
  form.append('fieldname', fieldname)
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/method/upload_file')
    xhr.setRequestHeader('Accept', 'application/json')
    if (csrf()) xhr.setRequestHeader('X-Frappe-CSRF-Token', csrf())
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress?.(e.loaded / e.total)
    xhr.onerror = () => reject(new ApiError(NO_SIGNAL, { offline: true }))
    xhr.onload = () => {
      const body = JSON.parse(xhr.responseText || '{}')
      if (xhr.status >= 200 && xhr.status < 300) resolve(body.message)
      else if (badToken(body) && !retried)
        renewToken().then(() => uploadFile(blob, filename, doctype, docname, fieldname, onProgress, true)).then(resolve, reject)
      else reject(new ApiError(message(body) || 'The file could not be uploaded. Try again.'))
    }
    xhr.send(form)
  })
}

const RECORDS = 'fellowship_tool.nyaaya_fellowship.records'
export const listRecords = (args) => call(`${RECORDS}.records`, args)
export const getRecord = (slug, name) => call(`${RECORDS}.record`, { slug, name })
const EDITING = 'fellowship_tool.nyaaya_fellowship.editing'
export const recordForm = (slug, name) => call(`${EDITING}.form`, { slug, name })
export const saveRecord = (slug, name, values, modified) => change(`${EDITING}.save`, { slug, name, values, modified })
export const deleteRecord = (slug, name) => change(`${RECORDS}.delete_record`, { slug, name })
export const getComments = (parent_doctype, parent_name) => call(`${PWA}.get_comments`, { parent_doctype, parent_name })
export const addComment = (parent_doctype, parent_name, comment_text, parent_comment) =>
  call(`${PWA}.add_comment`, { parent_doctype, parent_name, comment_text, parent_comment })
export const calendar = (from_date, to_date, fellow) => call(`${PWA}.calendar`, { from_date, to_date, fellow })
const VALIDATION = 'fellowship_tool.nyaaya_fellowship.validation'
export const decide = (slug, name, decision, fields, feedback) => change(`${VALIDATION}.decide`, { slug, name, decision, fields, feedback })
export const reopen = (slug, name) => change(`${VALIDATION}.reopen`, { slug, name })
export const resubmit = (slug, name, values) => change(`${VALIDATION}.resubmit`, { slug, name, values })
const CLIENTS = 'fellowship_tool.nyaaya_fellowship.clients'
export const listClients = (args) => call(`${CLIENTS}.clients`, args)
export const getClient = (name) => call(`${CLIENTS}.client`, { name })
export const hideClientName = (name, hide) => change(`${CLIENTS}.hide_name`, { name, hide: hide ? 1 : 0 })
export const caseUpdates = (method) => call(`fellowship_tool.nyaaya_fellowship.case_updates.${method}`)
export const handover = (method, args) => (method === 'move' ? change : call)(`fellowship_tool.nyaaya_fellowship.handover.${method}`, args)
export const getCase = (name) => call(`${CLIENTS}.case`, { name })
const VIDEOS = 'fellowship_tool.nyaaya_fellowship.videos'
export const myVideos = () => call(`${VIDEOS}.my_videos`)
export const submitVideoLink = (name, url) => call(`${VIDEOS}.submit_link`, { name, url })
const OFFICE = 'fellowship_tool.nyaaya_fellowship.office'
export const office = (method, args) => call(`${OFFICE}.${method}`, args)
export const editor = (method, args) => call(`fellowship_tool.nyaaya_fellowship.editor.${method}`, args)
const FINANCE = 'fellowship_tool.nyaaya_fellowship.finance'
export const finance = (method, args) => call(`${FINANCE}.${method}`, args)
export async function financeZip(args) {
  const res = await fetch(`/api/method/${FINANCE}.download?${new URLSearchParams(args)}`).catch(() => {
    throw new ApiError(NO_SIGNAL, { offline: true })
  })
  if (!res.ok) throw new ApiError(message(await res.json().catch(() => ({}))) || 'Something went wrong. Try again.')
  return res.blob()
}
const APPLY = 'fellowship_tool.nyaaya_fellowship.applications'
export const applyOptions = () => call(`${APPLY}.options`, null, { get: true })
export const applySendCode = (mobile) => call(`${APPLY}.send_code`, { mobile })
export const applyVerifyCode = (mobile, otp_code) => call(`${APPLY}.verify_code`, { mobile, otp_code })
export const applySubmit = (form) => call(`${APPLY}.submit`, form)
export const applications = (method, args) => (method === 'queue' ? call : change)(`${APPLY}.${method}`, args)
const FELLOWS = 'fellowship_tool.nyaaya_fellowship.fellow_import'
export const checkFellowsFile = (file) => {
  const form = new FormData()
  form.append('file', file)
  return call(`${FELLOWS}.check`, form)
}
export const recheckFellows = (rows) => call(`${FELLOWS}.recheck`, { rows: JSON.stringify(rows) })
export const addFellows = (rows) => change(`${FELLOWS}.add`, { rows: JSON.stringify(rows) })
export const fellowsTemplateUrl = (fmt) => `/api/method/${FELLOWS}.template?fmt=${fmt}`
export const partners = (method, args) => call(`fellowship_tool.nyaaya_fellowship.partners.${method}`, args)
const TRAINING = 'fellowship_tool.nyaaya_fellowship.training'
export const trainingMaterials = () => call(`${TRAINING}.materials`)
export const shareResource = (args) => call(`${TRAINING}.share`, args)
export const unshareResource = (name) => call(`${TRAINING}.unshare`, { name })
const ASK = 'fellowship_tool.nyaaya_fellowship.ask'
export const myQuestions = () => call(`${ASK}.my_questions`)
export const getQuestion = (name) => call(`${ASK}.question`, { name })
export const saveAnswer = (name, answer, submit) => call(`${ASK}.save_answer`, { name, answer, submit: submit ? 1 : 0 })
