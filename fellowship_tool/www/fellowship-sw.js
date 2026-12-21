// Fellowship app service worker (served at /fellowship-sw.js, scope /fellowship).
// - Every built asset is stored on install, so a screen never opened before still
//   opens without signal. The build rewrites VERSION and PRECACHE (vite.config.js),
//   which is what makes the browser install a new worker after each deploy.
// - Built assets (hashed file names): cache first.
// - App page: network first, cached copy when offline, so the app opens without signal.
// - Everything else (API, uploads, other pages): straight to the network, never cached.
const VERSION = 'fellowship-8a41dc1de8'
const PRECACHE = ["assets/ActionForm-BFolcf0J.css","assets/ActionForm-CQtd2QcI.js","assets/AddFellows-BD5KvEmi.js","assets/AddFellows-BWn4B12k.css","assets/AddNew-C5RI5wDH.css","assets/AddNew-Nk5wA-_A.js","assets/Alerts-BxiD1Wuv.js","assets/Alerts-qjIkBL3f.css","assets/Answers-BJzxqurn.css","assets/Answers-D7W_f-Xq.js","assets/Applications-D10XnDmI.js","assets/Applications-Kd0XpUuY.css","assets/Apply-DpfpO2ob.css","assets/Apply-DsnQy2Gr.js","assets/Ask-DFCC2Pbr.css","assets/Ask-ZOUyEBZy.js","assets/BackButton-BLF8XF93.js","assets/Calendar-DgueWuXd.js","assets/Calendar-gl_0HiDj.css","assets/Case-CQ1QF8Qy.js","assets/Case-CfEJ8Ctn.css","assets/Check-Bop-Qev7.js","assets/Check-yVNvlpPf.css","assets/Choices-CiOY-aOc.css","assets/Choices-Dczz6hDn.js","assets/ClientPicker-Dlmdl5pe.css","assets/ClientPicker-wgduMqFo.js","assets/Code-DCWlT3Pf.css","assets/Code-Dsk5jFiy.js","assets/Detail-BxRcAHoE.css","assets/Detail-DnEtgD64.js","assets/Done-BOmraJ5o.js","assets/Done-TLvQfm5n.css","assets/EditorQueue-Cj36FR6W.css","assets/EditorQueue-TkeQjN_X.js","assets/EditorVideo-DUpqoLEE.js","assets/EditorVideo-Dc89Q1ra.css","assets/Fellows-C4aLtNHg.js","assets/Fellows-D7mCcP3R.css","assets/Field-8dYHNar5.css","assets/Field-BHoBQYaQ.js","assets/Files-C4coS9Lt.js","assets/Files-CL-_mHZ0.css","assets/Form-5QCQN461.css","assets/Form-B8kS6ME4.js","assets/Form-BGrQnLTE.js","assets/Form-CCyWLT4Z.js","assets/Form-DTleHnFk.css","assets/Form-DuZcT8Mo.js","assets/Form-LBTiOGde.js","assets/Form-uMH8HKF_.js","assets/Home-Ai6e3ZXP.css","assets/Home-BDYbKUOH.css","assets/Home-BxNXm5Xk.js","assets/Home-C83oNYEq.js","assets/HomeSwitch-VlsFez5m.js","assets/Icon-CdyM03Uk.js","assets/Inbox-BLYQOfkw.js","assets/Inbox-DduDvDEm.css","assets/Issues-87zTJCgg.js","assets/Issues-D7qZYBpz.css","assets/List-BnoL0Xck.js","assets/List-CBkz7yCC.css","assets/List-DEJDCdoX.css","assets/List-DLDSn21K.css","assets/List-Dm3Rwu4H.js","assets/List-qWdWwMxb.js","assets/Lists-ftwUZqdn.js","assets/Lists-vsPdKgr-.css","assets/Login-B-SK4O9A.css","assets/Login-BwKUqAHO.js","assets/ManagerHome-BG3pAJSf.js","assets/ManagerHome-gc8mWEkj.css","assets/NewClient-CSq-csJH.css","assets/NewClient-t00LYqXK.js","assets/Office-CE6Si5AL.css","assets/Office-Cf6WnMCP.js","assets/OtpBoxes-DA_3WQj8.js","assets/OtpBoxes-OjW_On90.css","assets/OutboxNotice-DY8sM0Ui.js","assets/OutboxNotice-DuTo5CK6.css","assets/PartnerEdit-B1jQAkOR.js","assets/PartnerEdit-BWJ38Qvs.css","assets/PartnerPicker-DXTFH0kj.css","assets/PartnerPicker-DaAAW5s5.js","assets/Partners-B-ykUkBC.css","assets/Partners-CTx5j4ET.js","assets/Profile-BbS5bzob.js","assets/Profile-C9NLtGRj.css","assets/Profile-CCohHIdV.js","assets/Profile-DaLK7h2T.css","assets/Question-Cc8skZAl.css","assets/Question-DTOFiKTa.js","assets/Queue-Dm9GovKd.css","assets/Queue-Dq0kD7H0.js","assets/Queue-HljNcHAn.css","assets/Queue-OfCOxMFv.js","assets/RecordRow-CY0TV4dR.js","assets/RecordRow-u9Uct9dT.css","assets/Reports-2WMqfvOE.css","assets/Reports-BeDMvpo7.js","assets/Review-BSWlBnbN.js","assets/SelectBox-CJXgpDoT.js","assets/ShareResource-Cx2qPDDp.css","assets/ShareResource-Dg0PLQmh.js","assets/Soon-DZ3i5Vw9.js","assets/StateBlock-BKR_cekG.css","assets/StateBlock-DDViIIsJ.js","assets/Tabs-BDR989wZ.css","assets/Tabs-yPNFpsPk.js","assets/Training-C7KQBFU5.css","assets/Training-Ckm77gXT.js","assets/Videos-Un6CBIvN.css","assets/Videos-oaLLIaUj.js","assets/Welcome-DEyp0w9B.js","assets/Welcome-_va8WiZc.css","assets/Wizard-Cxvb2SO9.js","assets/Wizard-Ju2MfYeO.css","assets/alerts-BdzGBS-8.js","assets/csv-DaUMFkoV.js","assets/due-BJiTy912.js","assets/formOptions-CJ8q6PZS.js","assets/image-DRHh8KuL.js","assets/index-BPBrHI9U.js","assets/index-BR7G3QHm.css","assets/lists-oin8xDaQ.js","assets/nyaaya-logo-CUnB-NTa.js","assets/nyaaya-logo-DUAmu_Jt.svg","assets/options-Emew_-Bq.js","assets/outbox-DrYcug-H.js","assets/poppins-latin-500-normal-C8OXljZJ.woff2","assets/records-Cat-jgpS.js","assets/source-sans-3-latin-400-normal-D-qvVDfm.woff2","assets/source-sans-3-latin-600-normal-CJIMooLV.woff2","assets/source-sans-3-latin-700-normal--BUlHaoU.woff2","assets/source-serif-4-latin-700-normal-D1OF62d9.woff2","assets/store-BWcmt-Xt.js","icon-192.png","manifest.webmanifest"]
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
