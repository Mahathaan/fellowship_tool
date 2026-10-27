import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./i18n";
import "./theme.css";

// The SW is served through pwa.service_worker so it may control /fellowship
// (assets-scoped workers cannot). Registration failure is non-fatal.
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  navigator.serviceWorker
    .register("/api/method/fellowship_tool.nyaaya_fellowship.pwa.service_worker", {
      scope: "/fellowship",
    })
    .catch(() => {});
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter basename="/fellowship">
      <App />
    </BrowserRouter>
  </React.StrictMode>
);
