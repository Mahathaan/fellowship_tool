// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: the stored copy at once, refreshed behind it, so opening the app never
//   waits for the network. The app asks the server who is signed in (session.js).
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-203f14d6ae'
const PRECACHE = ["assets/AccountForm-C2oodASL.js","assets/AccountForm-DwvxfnQl.css","assets/ActionForm-2ZNRTsIP.js","assets/ActionForm-BFolcf0J.css","assets/AddFellows-BsUgNUnY.css","assets/AddFellows-DFDm6d7V.js","assets/AddNew-BujNgroO.css","assets/AddNew-C62ZQ3w3.js","assets/Alerts-1VEFvDDA.css","assets/Alerts-D3xrhQa6.js","assets/Answers-BJzxqurn.css","assets/Answers-BtnoZhly.js","assets/Applications-B6zWbUnC.js","assets/Applications-BVP9Bldf.css","assets/Apply-BnflufL-.js","assets/Apply-DpfpO2ob.css","assets/Ask-B7-2hVPz.js","assets/Ask-YuXHMlNN.css","assets/BackButton-w958xIok.js","assets/Calendar-CNxGauC_.js","assets/Calendar-DqsNW-ew.css","assets/Case-CEeHYSdO.js","assets/Case-CY1tGFFl.css","assets/Check-694eFnWC.js","assets/Check-b2tefWn6.css","assets/Choices-Bp7i4YmN.js","assets/Choices-CiOY-aOc.css","assets/Claim-BXLO9Hs8.css","assets/Claim-DkXkxug9.js","assets/Claims-B5z8nm9h.css","assets/Claims-oitMWRfC.js","assets/ClientPicker-ClbBKRsU.css","assets/ClientPicker-DySNLf8-.js","assets/Code-BleixJXI.js","assets/Code-CrU6Zy4O.css","assets/Detail-BmkiJcla.css","assets/Detail-Cf9lRHa0.js","assets/Done-Br3mF6RC.js","assets/Done-CZRdxcrd.css","assets/Edit-BC9DPEUg.js","assets/Edit-D2TEcx0x.css","assets/EditorQueue-D62aqHJO.css","assets/EditorQueue-HpKm0plG.js","assets/EditorVideo-Bt5K1_wi.js","assets/EditorVideo-CspNxdsh.css","assets/Fellow-BrjCYDIe.css","assets/Fellow-CQEq5I_V.js","assets/Fellows-BFeUry-D.js","assets/Fellows-yWPPiixZ.css","assets/Field-8dYHNar5.css","assets/Field-DeNvufw2.js","assets/Files-BXpaWLfS.js","assets/Files-CL-_mHZ0.css","assets/Finance-BTKFOcUF.js","assets/Finance-DwinHnI_.css","assets/Form-5QCQN461.css","assets/Form-Bhd1Q3FO.js","assets/Form-BjtjaFUT.js","assets/Form-CcZtrdHU.js","assets/Form-Ce3cWQrM.css","assets/Form-DXyNg0xH.js","assets/Form-DdwoLbgM.js","assets/Form-Dyu3kfgJ.js","assets/Form-aZ5gYJOY.js","assets/Handover-BGU4MmEH.js","assets/Handover-D29SXwck.css","assets/HearingsDue-DJ9Eu2El.css","assets/HearingsDue-Dld9hny0.js","assets/Home-BOGgoHS3.css","assets/Home-Bm9kro4k.js","assets/Home-CMaRf4aT.css","assets/Home-De4p--wh.js","assets/Icon-BuuXr1aH.js","assets/Inbox-DbQ0pqSb.js","assets/Inbox-DduDvDEm.css","assets/InvoiceForm-BZuZsFBJ.js","assets/Issues-D0C29b-Q.css","assets/Issues-tCMsZGW8.js","assets/List-B7rD3P4g.js","assets/List-Ba_dfioB.css","assets/List-CBkz7yCC.css","assets/List-CYWxusdt.js","assets/List-DyKxjimG.css","assets/List-g4gPlM6X.js","assets/Lists-XHV8JL4q.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-rXiEdEnv.js","assets/Menu-COZziU1_.css","assets/Menu-DO-oeX6I.js","assets/MonthCalendar-DW9fUA81.js","assets/MonthCalendar-DkFm7cez.css","assets/NewClient-BfRaheGQ.js","assets/NewClient-DnfSXMEx.css","assets/Office-BMyM7ibQ.js","assets/Office-C0fwLurQ.css","assets/OtpBoxes-DuuIaAVL.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-DORxGU4z.js","assets/OutboxNotice-DuTo5CK6.css","assets/PartnerEdit-8HaWUriy.js","assets/PartnerEdit-doy6rgZo.css","assets/PartnerPicker-DI0HQ4K-.js","assets/PartnerPicker-DXTFH0kj.css","assets/Partners-DAJtJ7w7.css","assets/Partners-DZ1b2zVS.js","assets/Profile-BGg3m05d.js","assets/Profile-Clqs_4rV.css","assets/Profile-D0K73EB0.js","assets/Profile-dU64-akX.css","assets/Question-Cc8skZAl.css","assets/Question-DAJJoPA8.js","assets/Queue-Dj397PwF.css","assets/Queue-ixpwMKVX.js","assets/RecordRow-CaNdgYue.js","assets/RecordRow-u9Uct9dT.css","assets/ReimbursementForm-Dlf0L0MB.js","assets/ReportForm-DRerhxcO.js","assets/Reports-CclClMW_.css","assets/Reports-ROdXzBkh.js","assets/Review-B3XCGEmn.js","assets/Review-DTleHnFk.css","assets/Review-EZfigyKD.js","assets/SelectBox-B0ailrUf.js","assets/ShareResource-Bz7ubQaV.js","assets/ShareResource-Cx2qPDDp.css","assets/Soon-B_lzL_V3.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-Bu6YB6SY.js","assets/TabBar-BKrEOqCX.js","assets/TabBar-Yk4CxfKE.css","assets/Tabs-Dli9U1XZ.js","assets/Tabs-hrnbrkKb.css","assets/Training-B0u2WEaw.js","assets/Training-C7KQBFU5.css","assets/Videos-0Dl13pom.css","assets/Videos-C4H8CNl5.js","assets/Welcome-BreYow-Q.js","assets/Welcome-_va8WiZc.css","assets/WhatsAppAsk-CRu54xao.js","assets/WhatsAppAsk-DlLEjudu.css","assets/Wizard-CogX0Y9X.js","assets/Wizard-Ju2MfYeO.css","assets/alerts-DNtNOOzJ.js","assets/core-V3mBXhHB.js","assets/csv-O2DE0pf4.js","assets/due-BJiTy912.js","assets/finance-BGun1Pda.js","assets/formOptions-66VquFAq.js","assets/image-DRHh8KuL.js","assets/index-BR7G3QHm.css","assets/index-Doropsv3.js","assets/lists-Dp6axAbT.js","assets/nav-r8OMI8VH.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-BInwjYot.css","assets/options-Emew_-Bq.js","assets/options-X2lRUGsE.js","assets/outbox-DSB9GnuI.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-DZDjxOMi.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/vendor-BTfJ6fiu.js","icon-192.png","manifest.webmanifest"]
const ASSETS = '/assets/fellowship_tool/app/'
const SHELL = '/fellowship'

const ENTRY = PRECACHE.find((f) => /^assets\/index-.*\.js$/.test(f))

// The page, kept only if it belongs to this build: a newer one names files not stored here.
async function storePage() {
  const res = await fetch(SHELL, { credentials: 'include' })
  if (res.ok && (await res.clone().text()).includes(ENTRY)) await (await caches.open(VERSION)).put(SHELL, res)
}

// Most files are the same from one build to the next: those are copied, not downloaded.
// Four at a time, so the screen being opened gets the rest of a slow line.
async function storeAssets() {
  const cache = await caches.open(VERSION)
  const todo = [...PRECACHE]
  const next = async () => {
    for (let f = todo.shift(); f; f = todo.shift()) {
      const had = await caches.match(ASSETS + f)
      // One file failing must not stop the rest, or the worker never installs.
      await (had ? cache.put(ASSETS + f, had) : cache.add(ASSETS + f)).catch(() => {})
    }
  }
  await Promise.all([next(), next(), next(), next()])
}

self.addEventListener('install', (event) => {
  event.waitUntil(Promise.all([storePage().catch(() => {}), storeAssets()]).then(() => self.skipWaiting()))
})

// The build before this one stays: a page still open on it has screens it has not loaded yet.
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).slice(0, -1).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (event) => {
  const req = event.request
  if (req.method !== 'GET') return
  const url = new URL(req.url)
  if (url.origin !== location.origin) return

  if (url.pathname.startsWith(ASSETS)) {
    event.respondWith(
      caches.match(req).then(async (hit) => {
        if (hit) return hit
        const res = await fetch(req)
        if (res.ok) (await caches.open(VERSION)).put(req, res.clone())
        return res
      }),
    )
    return
  }

  if (req.mode === 'navigate' && (url.pathname === SHELL || url.pathname.startsWith(SHELL + '/'))) {
    const kept = caches.open(VERSION).then((cache) => cache.match(SHELL))
    event.respondWith(kept.then((page) => page || fetch(req)))
    event.waitUntil(storePage().catch(() => {}))
  }
})

// Push: the payload is {title, body, url}; it never names a client.
self.addEventListener('push', (event) => {
  let data = {}
  try {
    data = event.data ? event.data.json() : {}
  } catch {}
  event.waitUntil(
    self.registration.showNotification(data.title || 'Nyaaya Fellowship', {
      body: data.body || '',
      icon: '/assets/fellowship_tool/app/icon-192.png',
      tag: data.url,
      data: { url: data.url || SHELL },
    }),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = event.notification.data.url
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((wins) => {
      const open = wins.find((w) => w.url.startsWith(location.origin + SHELL))
      return open ? open.navigate(url).then((w) => w && w.focus()) : self.clients.openWindow(url)
    }),
  )
})
