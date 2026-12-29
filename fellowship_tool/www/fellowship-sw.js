// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: the stored copy at once, refreshed behind it, so opening the app never
//   waits for the network. The app asks the server who is signed in (session.js).
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-b31f89fef4'
const PRECACHE = ["assets/AccountForm-B0Or97zp.js","assets/AccountForm-DwvxfnQl.css","assets/ActionForm-CvUeT7mE.css","assets/ActionForm-o1EXyFso.js","assets/AddFellows-BsUgNUnY.css","assets/AddFellows-C96hxPFZ.js","assets/AddNew-88RCLOSm.js","assets/AddNew-BujNgroO.css","assets/Alerts-1VEFvDDA.css","assets/Alerts-CoKojK9s.js","assets/Answers-BJzxqurn.css","assets/Answers-DugF-qGY.js","assets/Applications-BVP9Bldf.css","assets/Applications-CWUvqgz_.js","assets/Apply-6PUANG0S.js","assets/Apply-DpfpO2ob.css","assets/Ask-CTlDbWV5.css","assets/Ask-OnFf6vH8.js","assets/BackButton-8vaMqEDw.js","assets/Calendar-B-GeriBZ.js","assets/Calendar-DqsNW-ew.css","assets/Case-BL_T9sXz.js","assets/Case-rqJaqI_m.css","assets/Check-CNNN_irh.css","assets/Check-D4DIFybh.js","assets/Choices-BvdhUNrb.js","assets/Choices-CiOY-aOc.css","assets/Claim-D4f7_DJ4.css","assets/Claim-DrrHG9oq.js","assets/Claims-CawDOcVk.js","assets/Claims-w9KGjOnq.css","assets/ClientPicker-ClbBKRsU.css","assets/ClientPicker-Cr1dkswn.js","assets/Code-CrU6Zy4O.css","assets/Code-DpPk0Gwk.js","assets/Comments-BDtrbjeg.js","assets/Comments-DXCMSz59.css","assets/DateBox-CGMp5JMM.css","assets/DateBox-DBb7vxig.js","assets/Detail-BbNPewmf.js","assets/Detail-sKcw4L7-.css","assets/Done-CZRdxcrd.css","assets/Done-tV64oRo0.js","assets/Edit-D2TEcx0x.css","assets/Edit-DDO75P6K.js","assets/EditorQueue-BcKzC4E4.js","assets/EditorQueue-D62aqHJO.css","assets/EditorVideo-C_6Nz2m0.js","assets/EditorVideo-CspNxdsh.css","assets/Fellow-BrjCYDIe.css","assets/Fellow-D2lnE3ju.js","assets/Fellows-ClaSI1E9.js","assets/Fellows-yWPPiixZ.css","assets/Field-5db3JzE3.js","assets/Field-8dYHNar5.css","assets/Files-CL-_mHZ0.css","assets/Files-DCuTzhUP.js","assets/Finance-DwinHnI_.css","assets/Finance-YCuevDiA.js","assets/Form-B5wVR2So.js","assets/Form-BTX_oxSA.js","assets/Form-BV-9yrRt.js","assets/Form-CaRrmzRk.js","assets/Form-Ce3cWQrM.css","assets/Form-Cz6Uwz6c.css","assets/Form-DGv5pOce.js","assets/Form-byPEaf3v.js","assets/Form-gRWPvyEj.js","assets/Handover-D29SXwck.css","assets/Handover-RMNCzzf1.js","assets/HearingsDue-B4OAPqwy.js","assets/HearingsDue-DJ9Eu2El.css","assets/Home-B7YKS52f.js","assets/Home-BOGgoHS3.css","assets/Home-B_3uETm7.js","assets/Home-CMaRf4aT.css","assets/Icon-CjwR0jUc.js","assets/Inbox-BYwbqvmZ.js","assets/Inbox-DduDvDEm.css","assets/InvoiceForm-C9y89bOH.js","assets/Issues-D0C29b-Q.css","assets/Issues-DndJfmGW.js","assets/List-Ba_dfioB.css","assets/List-BlYjOMP9.js","assets/List-CBkz7yCC.css","assets/List-CHIg3_CM.js","assets/List-CNOWiNsY.js","assets/List-DyKxjimG.css","assets/Lists-D3Vcaxic.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-BSOEk50E.js","assets/Menu-BuAdX2O8.js","assets/Menu-COZziU1_.css","assets/MonthCalendar-D1aJB_a_.js","assets/MonthCalendar-DkFm7cez.css","assets/NewClient-DQl0kGRA.js","assets/NewClient-DnfSXMEx.css","assets/Office-C0fwLurQ.css","assets/Office-Drl2rTNw.js","assets/OtpBoxes-DQsdgrPH.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-BF6L_zmy.js","assets/OutboxNotice-DuTo5CK6.css","assets/PartnerEdit-CzKREnw2.css","assets/PartnerEdit-DxLFlKoS.js","assets/PartnerPicker-D9ABFaK7.js","assets/PartnerPicker-DXTFH0kj.css","assets/Partners-CfrN57jQ.js","assets/Partners-DAJtJ7w7.css","assets/Profile-CitAuaP-.js","assets/Profile-Clqs_4rV.css","assets/Profile-D1r8J2lZ.css","assets/Profile-n2Ikb2wn.js","assets/Question-Cc8skZAl.css","assets/Question-_CvN-Hc-.js","assets/Queue-B-Bp8CAC.css","assets/Queue-DI-goQMC.js","assets/RecordRow-D6kriR7V.js","assets/RecordRow-u9Uct9dT.css","assets/ReimbursementForm-6pC9tQ7Y.js","assets/ReportForm-B4KFLO2x.js","assets/Reports-CclClMW_.css","assets/Reports-_Z4Wg549.js","assets/Review-B7nsi8KR.js","assets/Review-BT6LF3T1.js","assets/Review-CqADPZJi.css","assets/SelectBox-Bb34zLXR.js","assets/ShareResource-BBR0u7cM.js","assets/ShareResource-Cx2qPDDp.css","assets/Soon-DzPgmURu.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-C2jqLsso.js","assets/TabBar-H8nVoiMV.js","assets/TabBar-Yk4CxfKE.css","assets/Tabs-CeVjPtLs.js","assets/Tabs-hrnbrkKb.css","assets/Training-BpFvEqQH.js","assets/Training-C7KQBFU5.css","assets/Videos-0Dl13pom.css","assets/Videos-ClS2IyIE.js","assets/Welcome-B-wqR5OQ.js","assets/Welcome-_va8WiZc.css","assets/WhatsAppAsk-CCOPUs0K.js","assets/WhatsAppAsk-DlLEjudu.css","assets/Wizard-3COwFyKd.js","assets/Wizard-Ju2MfYeO.css","assets/alerts-h6gx3YvQ.js","assets/core-5J-aR0_c.js","assets/csv-O2DE0pf4.js","assets/due-BJiTy912.js","assets/finance-CBjy1uhC.js","assets/formOptions-B-Cv5xJZ.js","assets/image-DRHh8KuL.js","assets/index-BR7G3QHm.css","assets/index-CLvgf4nN.js","assets/lists-y3XCkP-n.js","assets/nav-DqtP1sDf.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-1eDL47Fb.js","assets/options-BInwjYot.css","assets/options-Emew_-Bq.js","assets/outbox-BrhSes3g.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-DZDjxOMi.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/vendor-sGCSJR01.js","icon-192.png","manifest.webmanifest"]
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
