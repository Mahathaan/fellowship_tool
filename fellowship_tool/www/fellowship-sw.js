// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: network first, cached copy when offline, so the app opens without signal.
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-659d0bac22'
const PRECACHE = ["assets/AccountForm-DwvxfnQl.css","assets/AccountForm-NZQqlda-.js","assets/ActionForm-BFolcf0J.css","assets/ActionForm-CrWGetp8.js","assets/AddFellows-BsUgNUnY.css","assets/AddFellows-jq4anVq9.js","assets/AddNew-BujNgroO.css","assets/AddNew-Fap6lkHg.js","assets/Alerts-1VEFvDDA.css","assets/Alerts-BHXRYc4U.js","assets/Answers-B6xOwsg4.js","assets/Answers-BJzxqurn.css","assets/Applications-2xS3oPmf.js","assets/Applications-BVP9Bldf.css","assets/Apply-BDAHgKos.js","assets/Apply-DpfpO2ob.css","assets/Ask-CKMHvpUF.js","assets/Ask-YuXHMlNN.css","assets/BackButton-C4QHn8wa.js","assets/Calendar-CDOlFY9G.js","assets/Calendar-gl_0HiDj.css","assets/Case-Bq4tTwD4.css","assets/Case-PkCulz7c.js","assets/Check-CWUIYC2Z.js","assets/Check-b2tefWn6.css","assets/Choices-CUkC0OXW.js","assets/Choices-CiOY-aOc.css","assets/Claim-D4qT9fYq.js","assets/Claim-DIpgw5zu.css","assets/Claims-B6MFKRXC.js","assets/Claims-CLVSNbR7.css","assets/ClientPicker-CfAbdSeM.js","assets/ClientPicker-ClbBKRsU.css","assets/Code-BplD4dnm.js","assets/Code-DCWlT3Pf.css","assets/Detail-Cm6xSQ2R.js","assets/Detail-Cy0vmc-I.css","assets/Done-CZRdxcrd.css","assets/Done-CwYQ0auZ.js","assets/Edit-B6KP8CIW.js","assets/Edit-D2TEcx0x.css","assets/EditorQueue-CiNk9v-G.js","assets/EditorQueue-D62aqHJO.css","assets/EditorVideo-Cl57fYDK.js","assets/EditorVideo-CspNxdsh.css","assets/Fellows-C8P6XKZ9.js","assets/Fellows-DLaTQTKT.css","assets/Field-8dYHNar5.css","assets/Field-Bt5LeW76.js","assets/Files-CL-_mHZ0.css","assets/Files-DPVKP9Zm.js","assets/Finance-C0nBquuN.css","assets/Finance-zpkn7stN.js","assets/Form-5QCQN461.css","assets/Form-BATwRzza.js","assets/Form-BEqjOWrG.js","assets/Form-C8pN6NoH.js","assets/Form-C9S4oDxY.js","assets/Form-Ce3cWQrM.css","assets/Form-DHjIyDj4.js","assets/Form-DQ5h22RT.js","assets/Form-DksUfIXv.js","assets/Handover-B9E7Z6IE.js","assets/Handover-D29SXwck.css","assets/HearingsDue-BrTVhiwq.js","assets/HearingsDue-BuAAdh-t.css","assets/Home-BXEoMz_O.css","assets/Home-D0y7wX0n.js","assets/Home-D3j671y-.js","assets/Home-DLfsnHhH.css","assets/Icon-BJ-ES6fJ.js","assets/Inbox-DDXGBGo9.js","assets/Inbox-DduDvDEm.css","assets/InvoiceForm-BkhKheO2.js","assets/Issues-B-7HfPzF.js","assets/Issues-D0C29b-Q.css","assets/List-C4FJmsHK.js","assets/List-CBkz7yCC.css","assets/List-CUO6kYH5.css","assets/List-CwqLdhBx.js","assets/List-CxSdORrs.js","assets/List-DLDSn21K.css","assets/Lists-Dsd7J6eX.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-KZwIG0dE.js","assets/Menu-COZziU1_.css","assets/Menu-DaqNJPkL.js","assets/NewClient-BYcJ4GoU.js","assets/NewClient-DnfSXMEx.css","assets/Office-C0fwLurQ.css","assets/Office-D2iAOC6v.js","assets/OtpBoxes-BqTGL6ys.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-DuTo5CK6.css","assets/OutboxNotice-HORvbnNs.js","assets/PartnerEdit-doy6rgZo.css","assets/PartnerEdit-nPxTXVNl.js","assets/PartnerPicker-DXTFH0kj.css","assets/PartnerPicker-dRO3clZZ.js","assets/Partners-Cuf67b1-.js","assets/Partners-DAJtJ7w7.css","assets/Profile-Bm76FD69.css","assets/Profile-BvKHzZ3G.js","assets/Profile-CJbTQEoS.css","assets/Profile-gPKzDVZJ.js","assets/Question-Cc8skZAl.css","assets/Question-D7SO9W1t.js","assets/Queue-_SHcxHNJ.css","assets/Queue-acXs5wVz.js","assets/RecordRow-7mfNpaIJ.js","assets/RecordRow-u9Uct9dT.css","assets/ReimbursementForm-ko1getyJ.js","assets/ReportForm-CtVnqtEm.js","assets/Reports-CclClMW_.css","assets/Reports-DeV5zHWR.js","assets/Review-BXrhnxSj.js","assets/Review-C31I0miN.js","assets/Review-DTleHnFk.css","assets/SelectBox-Bk9w04ZT.js","assets/ShareResource-Cx2qPDDp.css","assets/ShareResource-jybBtVWA.js","assets/Soon-BHFD1OC6.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-BacguwKG.js","assets/TabBar-CLZW_lN1.js","assets/TabBar-Yk4CxfKE.css","assets/Tabs-C5A-Yo22.js","assets/Tabs-hrnbrkKb.css","assets/Training-B6Kz41ft.js","assets/Training-C7KQBFU5.css","assets/Videos-0Dl13pom.css","assets/Videos-Cm40XUxf.js","assets/Welcome-BNkGpI_h.js","assets/Welcome-_va8WiZc.css","assets/Wizard-B330Ln8v.js","assets/Wizard-Ju2MfYeO.css","assets/alerts-6yglCt5i.js","assets/csv-O2DE0pf4.js","assets/due-BJiTy912.js","assets/finance-BuTd3vZ1.js","assets/formOptions-BiaYuPAK.js","assets/image-DRHh8KuL.js","assets/index-BKHDUShA.js","assets/index-BR7G3QHm.css","assets/lists-C5gsV4o0.js","assets/nav-DBMrOX64.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-9K5a6IfI.css","assets/options-CohfPw7h.js","assets/options-Emew_-Bq.js","assets/outbox-DA5hM7AV.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-DZDjxOMi.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/store-BWcmt-Xt.js","icon-192.png","manifest.webmanifest"]
const ASSETS = '/assets/fellowship_tool/app/'
const SHELL = '/fellowship'

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(VERSION)
      .then((cache) =>
        // One file failing must not stop the rest, or the worker never installs.
        Promise.all([
          ...PRECACHE.map((f) => cache.add(ASSETS + f).catch(() => {})),
          fetch(SHELL, { credentials: 'include' })
            .then((res) => res.ok && cache.put(SHELL, res))
            .catch(() => {}),
        ]),
      )
      .then(() => self.skipWaiting()),
  )
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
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
      caches.open(VERSION).then(async (cache) => {
        const hit = await cache.match(req)
        if (hit) return hit
        const res = await fetch(req)
        if (res.ok) cache.put(req, res.clone())
        return res
      }),
    )
    return
  }

  if (req.mode === 'navigate' && (url.pathname === SHELL || url.pathname.startsWith(SHELL + '/'))) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) caches.open(VERSION).then((c) => c.put(SHELL, res.clone()))
          return res
        })
        .catch(async () => (await caches.match(SHELL)) || Response.error()),
    )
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
