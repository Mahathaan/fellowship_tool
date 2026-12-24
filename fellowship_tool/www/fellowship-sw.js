// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: network first, cached copy when offline, so the app opens without signal.
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-1626f3ce8a'
const PRECACHE = ["assets/AccountForm-C0EIxVCY.js","assets/AccountForm-DwvxfnQl.css","assets/ActionForm-BFolcf0J.css","assets/ActionForm-BGkm3TRq.js","assets/AddFellows-BsUgNUnY.css","assets/AddFellows-LZ0rkILy.js","assets/AddNew-B-Vyp9Is.js","assets/AddNew-BujNgroO.css","assets/Alerts-1VEFvDDA.css","assets/Alerts-MMWuHvSz.js","assets/Answers-BJzxqurn.css","assets/Answers-CNO1dA9Y.js","assets/Applications-BIqoHxll.js","assets/Applications-BVP9Bldf.css","assets/Apply-Bl-QjFR2.js","assets/Apply-DpfpO2ob.css","assets/Ask-CGItoWud.js","assets/Ask-YuXHMlNN.css","assets/BackButton-B5YfgbnQ.js","assets/Calendar-Cz0yGBys.css","assets/Calendar-DFSFj5KJ.js","assets/Case-Begw_0MB.css","assets/Case-_F41Fa8e.js","assets/Check-BoREVBOC.js","assets/Check-b2tefWn6.css","assets/Choices-CiOY-aOc.css","assets/Choices-DapC8Ovw.js","assets/Claim-C8Yi-E16.js","assets/Claim-DIpgw5zu.css","assets/Claims-BiN_hyPh.js","assets/Claims-CLVSNbR7.css","assets/ClientPicker-ClbBKRsU.css","assets/ClientPicker-UhUyGwUl.js","assets/Code-Cpvrq_1S.js","assets/Code-DCWlT3Pf.css","assets/Detail-BINorKEg.js","assets/Detail-Cy0vmc-I.css","assets/Done-CZRdxcrd.css","assets/Done-Dvlj9SKI.js","assets/Edit-D2TEcx0x.css","assets/Edit-vkqLw5qJ.js","assets/EditorQueue-BEm0uUxA.js","assets/EditorQueue-D62aqHJO.css","assets/EditorVideo-CspNxdsh.css","assets/EditorVideo-fGlQcp-3.js","assets/Fellow-COnpCwMg.css","assets/Fellow-DxYr0cMH.js","assets/Fellows-BCD0M6gb.js","assets/Fellows-DH87b_A3.css","assets/Field-8dYHNar5.css","assets/Field-DEqfB8jQ.js","assets/Files-CL-_mHZ0.css","assets/Files-CmQIEflp.js","assets/Finance-C0nBquuN.css","assets/Finance-DwLD6r7k.js","assets/Form-5QCQN461.css","assets/Form-B3vZNysq.js","assets/Form-BquJnpN9.js","assets/Form-BtKnl5D5.js","assets/Form-CSr9MRSW.js","assets/Form-CZraPB9B.js","assets/Form-Ce3cWQrM.css","assets/Form-StSWeOcX.js","assets/Form-ZL96WeR5.js","assets/Handover-B-WgfDkE.js","assets/Handover-D29SXwck.css","assets/HearingsDue-BPRfFCjA.js","assets/HearingsDue-LvSgPhTd.css","assets/Home-BF-6NCHK.js","assets/Home-CihPajgW.js","assets/Home-DLfsnHhH.css","assets/Home-Du2VTcZL.css","assets/Icon-D0LzAOBW.js","assets/Inbox-BMEZL4wS.js","assets/Inbox-DduDvDEm.css","assets/InvoiceForm-BXIfd0G8.js","assets/Issues-D0C29b-Q.css","assets/Issues-siSZTL3G.js","assets/List-BGKUYViy.js","assets/List-CBkz7yCC.css","assets/List-CUO6kYH5.css","assets/List-CrwysSsb.js","assets/List-D5rcPWyz.js","assets/List-DLDSn21K.css","assets/Lists-Cx5JmF9U.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-CTJ6grVY.js","assets/Menu-C6u2zk7B.js","assets/Menu-COZziU1_.css","assets/MonthCalendar-PHPYNgHx.js","assets/MonthCalendar-Z8M-zBOl.css","assets/NewClient-DnfSXMEx.css","assets/NewClient-X3x8XOFu.js","assets/Office-BgmpF8mF.js","assets/Office-C0fwLurQ.css","assets/OtpBoxes-CCi_kEXZ.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-BZRuaexR.js","assets/OutboxNotice-DuTo5CK6.css","assets/PartnerEdit-0oUAsMSF.js","assets/PartnerEdit-doy6rgZo.css","assets/PartnerPicker-CL0DPz8f.js","assets/PartnerPicker-DXTFH0kj.css","assets/Partners-DAJtJ7w7.css","assets/Partners-KagZnb2r.js","assets/Profile-Bm76FD69.css","assets/Profile-BxUnZg4z.js","assets/Profile-CJbTQEoS.css","assets/Profile-Ccvoxg6o.js","assets/Question-Bayog4EN.js","assets/Question-Cc8skZAl.css","assets/Queue-2yoasL7R.js","assets/Queue-DpUMM4mO.css","assets/RecordRow-DCvlngUW.js","assets/RecordRow-u9Uct9dT.css","assets/ReimbursementForm-TMLmXs0n.js","assets/ReportForm-D2CVG9MR.js","assets/Reports-B9BFp9r4.js","assets/Reports-CclClMW_.css","assets/Review-C9UrPw-_.js","assets/Review-DTleHnFk.css","assets/Review-Fvv1U2gE.js","assets/SelectBox-Ce9bRpX0.js","assets/ShareResource-Cx2qPDDp.css","assets/ShareResource-DfAc3R0O.js","assets/Soon-vABgSXq4.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-DslEnEe1.js","assets/TabBar-CUT8vONV.js","assets/TabBar-Yk4CxfKE.css","assets/Tabs-Bv-GawU5.js","assets/Tabs-hrnbrkKb.css","assets/Training-C7KQBFU5.css","assets/Training-Ci9X4coz.js","assets/Videos-0Dl13pom.css","assets/Videos-D4A59xXR.js","assets/Welcome-Pm-vvdGF.js","assets/Welcome-_va8WiZc.css","assets/Wizard-D6HZVsGT.js","assets/Wizard-Ju2MfYeO.css","assets/alerts-DrefVMab.js","assets/csv-O2DE0pf4.js","assets/due-BJiTy912.js","assets/finance-Bj_TRAR3.js","assets/formOptions-D7NmW4ch.js","assets/image-DRHh8KuL.js","assets/index-ADuhoGGo.js","assets/index-BR7G3QHm.css","assets/lists-BEJ3c8Cp.js","assets/nav-DbA1x5ky.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-9K5a6IfI.css","assets/options-BTSyNPBQ.js","assets/options-Emew_-Bq.js","assets/outbox-D7yncjNu.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-DZDjxOMi.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/store-BWcmt-Xt.js","icon-192.png","manifest.webmanifest"]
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
