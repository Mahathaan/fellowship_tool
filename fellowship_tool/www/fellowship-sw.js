// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: the stored copy at once, refreshed behind it, so opening the app never
//   waits for the network. The app asks the server who is signed in (session.js).
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-1b16eb6bae'
const PRECACHE = ["assets/AccountForm-D1XfZzWq.js","assets/AccountForm-DwvxfnQl.css","assets/ActionForm-BFolcf0J.css","assets/ActionForm-cMi4gbhv.js","assets/AddFellows-BkojuU48.js","assets/AddFellows-BsUgNUnY.css","assets/AddNew-BujNgroO.css","assets/AddNew-DTAXmtao.js","assets/Alerts-1VEFvDDA.css","assets/Alerts-CI6SgK96.js","assets/Answers-BJzxqurn.css","assets/Answers-DWzezUkA.js","assets/Applications-BVP9Bldf.css","assets/Applications-CLAlM972.js","assets/Apply-CmKNOFPQ.js","assets/Apply-DpfpO2ob.css","assets/Ask-DAERtPpq.js","assets/Ask-YuXHMlNN.css","assets/BackButton-VyU6b1AP.js","assets/Calendar-DqsNW-ew.css","assets/Calendar-N0y4aF2i.js","assets/Case-CY1tGFFl.css","assets/Case-DMBF0NqC.js","assets/Check-C470HE0r.js","assets/Check-b2tefWn6.css","assets/Choices-CiOY-aOc.css","assets/Choices-DyIsZRQV.js","assets/Claim-BXLO9Hs8.css","assets/Claim-CJWzUkMq.js","assets/Claims-B5z8nm9h.css","assets/Claims-BitaK3fz.js","assets/ClientPicker-ClbBKRsU.css","assets/ClientPicker-CzGM3xDH.js","assets/Code-CHRa4Jtj.js","assets/Code-CrU6Zy4O.css","assets/Detail-BmkiJcla.css","assets/Detail-BrT-LXJp.js","assets/Done-CZRdxcrd.css","assets/Done-VZFzZsM8.js","assets/Edit-CQJU2L6N.js","assets/Edit-D2TEcx0x.css","assets/EditorQueue-CiOYd-Fv.js","assets/EditorQueue-D62aqHJO.css","assets/EditorVideo-CspNxdsh.css","assets/EditorVideo-D0TwWeeE.js","assets/Fellow-BrjCYDIe.css","assets/Fellow-CqId-Qed.js","assets/Fellows-D89B-SX8.js","assets/Fellows-yWPPiixZ.css","assets/Field-8dYHNar5.css","assets/Field-BCvwx6Rg.js","assets/Files-8It9zTyP.js","assets/Files-CL-_mHZ0.css","assets/Finance-BiR2mJ9L.js","assets/Finance-DwinHnI_.css","assets/Form-5QCQN461.css","assets/Form-Ce3cWQrM.css","assets/Form-CiRGSSff.js","assets/Form-CnKGM_-N.js","assets/Form-Cnx6n0wz.js","assets/Form-D4cQuvml.js","assets/Form-D8VA5clV.js","assets/Form-PUa-9adK.js","assets/Form-bQHiXNin.js","assets/Handover-BVsY2t3q.js","assets/Handover-D29SXwck.css","assets/HearingsDue-DJ9Eu2El.css","assets/HearingsDue-DvovpFvR.js","assets/Home-DUE2Ysyl.css","assets/Home-RHNevDtj.js","assets/Home-aScPRUuT.js","assets/Home-bRQvMOaq.css","assets/Icon-BuuXr1aH.js","assets/Inbox-BDIrLqOl.js","assets/Inbox-DduDvDEm.css","assets/InvoiceForm-DilddhTE.js","assets/Issues-CUNWqcyT.js","assets/Issues-D0C29b-Q.css","assets/List-1ctEhA03.js","assets/List-B2N0I7KX.js","assets/List-Ba_dfioB.css","assets/List-CBkz7yCC.css","assets/List-Dgmnlmcq.js","assets/List-DyKxjimG.css","assets/Lists-D2E3BaRy.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-B5pwMDHc.js","assets/Menu-COZziU1_.css","assets/Menu-xAUfxpOt.js","assets/MonthCalendar-89qTWkiT.js","assets/MonthCalendar-DkFm7cez.css","assets/NewClient-Dk_71Pf3.js","assets/NewClient-DnfSXMEx.css","assets/Office-5XeTdP6k.js","assets/Office-C0fwLurQ.css","assets/OtpBoxes-DuuIaAVL.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-BbCI7pgc.js","assets/OutboxNotice-DuTo5CK6.css","assets/PartnerEdit-BtEpTd0l.js","assets/PartnerEdit-doy6rgZo.css","assets/PartnerPicker-CLm4kQG-.js","assets/PartnerPicker-DXTFH0kj.css","assets/Partners-CGenfTF2.js","assets/Partners-DAJtJ7w7.css","assets/Profile-BKjgfBPw.js","assets/Profile-Clqs_4rV.css","assets/Profile-DaGX2hb_.css","assets/Profile-Z4lXSJ1N.js","assets/Question-BqJryZAz.js","assets/Question-Cc8skZAl.css","assets/Queue-Dj397PwF.css","assets/Queue-phmEFzNy.js","assets/RecordRow-Dsozwu8j.js","assets/RecordRow-u9Uct9dT.css","assets/ReimbursementForm-CDHT8Bd-.js","assets/ReportForm-Ct7b1m02.js","assets/Reports-CclClMW_.css","assets/Reports-D-gDGwHs.js","assets/Review-BssdB5fa.js","assets/Review-DTleHnFk.css","assets/Review-QecZ7dfX.js","assets/SelectBox-C5mq0_6u.js","assets/ShareResource-Cx2qPDDp.css","assets/ShareResource-CzLuHo_l.js","assets/Soon-BEsOCQrM.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-Cu3UQIyB.js","assets/TabBar-B9uvlgEM.js","assets/TabBar-Yk4CxfKE.css","assets/Tabs-DnRIc85Z.js","assets/Tabs-hrnbrkKb.css","assets/Training-BCWFAoy1.js","assets/Training-C7KQBFU5.css","assets/Videos-0Dl13pom.css","assets/Videos-BVI7SDmn.js","assets/Welcome-BPBJU287.js","assets/Welcome-_va8WiZc.css","assets/Wizard-Ju2MfYeO.css","assets/Wizard-iIUgND4j.js","assets/alerts-CXN-ledM.js","assets/core-DpRj02Z-.js","assets/csv-O2DE0pf4.js","assets/due-BJiTy912.js","assets/finance-CP94cbtw.js","assets/formOptions-BJX6jh3b.js","assets/image-DRHh8KuL.js","assets/index-BR7G3QHm.css","assets/index-D7DbpAN4.js","assets/lists-t99xToJV.js","assets/nav-BP8bihb5.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-BInwjYot.css","assets/options-C18g_ZCe.js","assets/options-Emew_-Bq.js","assets/outbox-CRszXP49.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-DZDjxOMi.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/vendor-BTfJ6fiu.js","icon-192.png","manifest.webmanifest"]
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
