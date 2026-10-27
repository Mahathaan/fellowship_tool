import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { get } from "../api";
import { useSession } from "../store";
import { ROLES, type Dashboard } from "../types";
import { ReportsLink } from "../components/widgets";
import FellowHome from "./dashboards/FellowHome";
import CoordinatorHome from "./dashboards/CoordinatorHome";
import ManagerHome from "./dashboards/ManagerHome";
import CentralHome from "./dashboards/CentralHome";
import AdminHome from "./dashboards/AdminHome";

export default function Home() {
  const { t } = useTranslation();
  const session = useSession((s) => s.session)!;
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    get<Dashboard>("fellowship_tool.nyaaya_fellowship.pwa.dashboard")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error)
    return (
      <p role="alert" className="m-4 rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
        {t("Could not load the dashboard.")} {error}
      </p>
    );
  if (!data) return <p className="m-4 text-ink-soft">{t("Loading…")}</p>;

  const props = { data, session };
  return (
    <>
      {session.role === ROLES.coordinator ? (
        <CoordinatorHome {...props} />
      ) : session.role === ROLES.manager ? (
        <ManagerHome {...props} />
      ) : session.role === ROLES.central ? (
        <CentralHome {...props} />
      ) : session.role === ROLES.it ? (
        <AdminHome {...props} />
      ) : (
        <FellowHome {...props} />
      )}
      <ReportsLink />
    </>
  );
}

export interface HomeProps {
  data: Dashboard;
  session: { user: string; full_name: string; role: string; state: string };
}

export function Greeting({ name, subtitle }: { name: string; subtitle: string }) {
  const { t } = useTranslation();
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  return (
    <header className="px-4 pt-5">
      <h1 className="text-xl font-bold">
        {t(greeting)}, {name}
      </h1>
      <p className="text-sm text-ink-soft">{subtitle}</p>
    </header>
  );
}
