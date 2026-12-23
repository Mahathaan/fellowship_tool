// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: network first, cached copy when offline, so the app opens without signal.
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-c6a44f5167'
const PRECACHE = ["assets/AccountForm-DwvxfnQl.css","assets/AccountForm-nyxHvTA7.js","assets/ActionForm-BFolcf0J.css","assets/ActionForm-DYByFxva.js","assets/AddFellows-D4acnq7T.css","assets/AddFellows-EcBw_Qig.js","assets/AddNew-C5RI5wDH.css","assets/AddNew-DvU_WOji.js","assets/Alerts-CD9n8r7h.css","assets/Alerts-jhwKSS6g.js","assets/Answers-BJzxqurn.css","assets/Answers-DL-U8Cmu.js","assets/Applications-BOrMtItc.css","assets/Applications-D_UbcZf7.js","assets/Apply-BDvtakD0.js","assets/Apply-DpfpO2ob.css","assets/Ask-BhDfkd33.css","assets/Ask-DjQGMnKO.js","assets/BackButton-CxZTevcC.js","assets/Calendar-DXAQpt9b.js","assets/Calendar-gl_0HiDj.css","assets/Case-Bi9fLchN.js","assets/Case-CfEJ8Ctn.css","assets/Check-D-s2Bw8D.js","assets/Check-yVNvlpPf.css","assets/Choices-CBTTDUrH.js","assets/Choices-CiOY-aOc.css","assets/Claim-BMCUbuTW.js","assets/Claim-DIpgw5zu.css","assets/Claims-BBqSInN6.css","assets/Claims-CZAZnNXX.js","assets/ClientPicker-BEHnH7WR.js","assets/ClientPicker-Dlmdl5pe.css","assets/Code-C6eEVhS8.js","assets/Code-DCWlT3Pf.css","assets/Detail-BAN9ka-x.js","assets/Detail-DBhc5Pry.css","assets/Done-2INaUUpm.css","assets/Done-DBpFBWfU.js","assets/Edit-BtF1_-Db.js","assets/Edit-Do-DKxBM.css","assets/EditorQueue-D31nmFRi.js","assets/EditorQueue-SQCTzAX7.css","assets/EditorVideo-BoyryPcH.css","assets/EditorVideo-CeIwq1k9.js","assets/Fellows-B9jvrv6h.css","assets/Fellows-BQFhs5My.js","assets/Field-8dYHNar5.css","assets/Field-CoYDRGMu.js","assets/Files-BMl8sVM1.js","assets/Files-CL-_mHZ0.css","assets/Finance-C0nBquuN.css","assets/Finance-D4mczaMc.js","assets/Form-5QCQN461.css","assets/Form-9Eu3vVWH.js","assets/Form-BfIw9bJC.js","assets/Form-DUB5BuiN.js","assets/Form-DYGBq6oX.js","assets/Form-DeFV56sB.js","assets/Form-DzXCIGm1.js","assets/Home-BXEoMz_O.css","assets/Home-CAhbA3-0.js","assets/Home-CGPHWwsu.js","assets/Home-CNyxzFST.css","assets/Icon-DvnZqqvC.js","assets/Inbox-DduDvDEm.css","assets/Inbox-FHiQlF4j.js","assets/InvoiceForm-Rav2rDpk.js","assets/Issues-CfD4xLE7.js","assets/Issues-DZZIRV8o.css","assets/List-C3P2vtNc.js","assets/List-CBkz7yCC.css","assets/List-CUO6kYH5.css","assets/List-D6t4z41W.js","assets/List-DLDSn21K.css","assets/List-l3B03H1m.js","assets/Lists-DcWO-YYt.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-DsCBbvU_.js","assets/Menu-COZziU1_.css","assets/Menu-Cawk6B5n.js","assets/NewClient-CK_IMHDq.js","assets/NewClient-CSq-csJH.css","assets/Office-BkuTPOvg.js","assets/Office-CNTD9OiV.css","assets/OtpBoxes-CqRYl9lJ.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-DR8W5w7C.js","assets/OutboxNotice-DuTo5CK6.css","assets/PartnerEdit-IAPFxD0R.js","assets/PartnerEdit-jHBOc_lm.css","assets/PartnerPicker-DXTFH0kj.css","assets/PartnerPicker-QViF9knT.js","assets/Partners-BUfH0prw.css","assets/Partners-DksKSDES.js","assets/Profile-C9NLtGRj.css","assets/Profile-CJbTQEoS.css","assets/Profile-DhvSmRZ_.js","assets/Profile-DoOTLjoB.js","assets/Question-Bx-NuABv.js","assets/Question-Cc8skZAl.css","assets/Queue-B4FPw7_q.css","assets/Queue-CN6IwulB.js","assets/RecordRow-C3y5R8XC.js","assets/RecordRow-u9Uct9dT.css","assets/ReimbursementForm-BkTXoTSb.js","assets/ReportForm-SlByKoz2.js","assets/Reports-B4qWiwfe.js","assets/Reports-DX_TV3Gy.css","assets/Review-CT28kItD.js","assets/Review-DOV4hEwz.js","assets/Review-DTleHnFk.css","assets/SelectBox-CtkOKqMH.js","assets/ShareResource-BnhgvSmf.js","assets/ShareResource-Cx2qPDDp.css","assets/Soon-topNadqk.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-BVDVHi7v.js","assets/TabBar-CddRAD87.js","assets/TabBar-Yk4CxfKE.css","assets/Tabs-CUMqb_lA.js","assets/Tabs-hrnbrkKb.css","assets/Training-B7Rr6WUj.js","assets/Training-C7KQBFU5.css","assets/Videos-DgYgNc6i.js","assets/Videos-Iqz8zfsH.css","assets/Welcome-D4MF9sVo.js","assets/Welcome-_va8WiZc.css","assets/Wizard-BdHTpy61.js","assets/Wizard-Ju2MfYeO.css","assets/alerts-Q2k00Klq.js","assets/csv-O2DE0pf4.js","assets/due-BJiTy912.js","assets/finance-Bm6n8Ftl.js","assets/formOptions-xoxxlCQf.js","assets/image-DRHh8KuL.js","assets/index-6-0YjdrR.js","assets/index-BR7G3QHm.css","assets/lists-BNyJw3CU.js","assets/nav-ClXFCxNM.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-9K5a6IfI.css","assets/options-D7GxTdUB.js","assets/options-Emew_-Bq.js","assets/outbox-BjCx2ucx.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-BzGqvm-C.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/store-BWcmt-Xt.js","icon-192.png","manifest.webmanifest"]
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
