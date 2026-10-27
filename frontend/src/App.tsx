import { useEffect } from "react";
import { Routes, Route } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useSession } from "./store";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Home from "./pages/Home";
import Records from "./pages/Records";
import RecordDetail from "./pages/RecordDetail";
import NewRecord from "./pages/NewRecord";
import FormPage from "./pages/FormPage";
import Calendar from "./pages/Calendar";
import AlertsPage from "./pages/Alerts";
import Reports from "./pages/Reports";
import Profile from "./pages/Profile";

export default function App() {
  const { status, load } = useSession();
  const { t } = useTranslation();

  useEffect(() => {
    load();
  }, [load]);

  if (status === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center text-ink-soft">
        {t("Loading…")}
      </div>
    );
  }
  if (status === "guest") return <Login />;

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="records" element={<Records />} />
        <Route path="records/:doctype/:name" element={<RecordDetail />} />
        <Route path="new" element={<NewRecord />} />
        <Route path="new/:doctype" element={<FormPage />} />
        <Route path="calendar" element={<Calendar />} />
        <Route path="alerts" element={<AlertsPage />} />
        <Route path="reports" element={<Reports />} />
        <Route path="profile" element={<Profile />} />
      </Route>
    </Routes>
  );
}
