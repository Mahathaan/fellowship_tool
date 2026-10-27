import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Users, ShieldCheck, Database, ExternalLink } from "lucide-react";
import { get } from "../../api";
import { Greeting, type HomeProps } from "../Home";
import { Stat, BarChart, SectionTitle } from "../../components/widgets";

// User management stays in the Frappe desk — no point rebuilding it here.
const SHORTCUTS = [
  { href: "/app/user", icon: Users, label: "Manage users" },
  { href: "/app/role", icon: ShieldCheck, label: "Manage roles" },
  { href: "/app/llp-session", icon: Database, label: "Open desk records" },
];

export default function AdminHome({ data, session }: HomeProps) {
  const { t } = useTranslation();
  const [ping, setPing] = useState<"ok" | "down" | "checking">("checking");

  useEffect(() => {
    get("frappe.ping")
      .then(() => setPing("ok"))
      .catch(() => setPing("down"));
  }, []);

  return (
    <div className="px-4 pb-4">
      <Greeting name={session.full_name} subtitle={t("IT / Super Admin")} />

      <SectionTitle>System</SectionTitle>
      <div className="grid grid-cols-2 gap-2">
        <Stat
          label="Backend status"
          value={ping === "checking" ? "…" : ping === "ok" ? t("Online") : t("Down")}
        />
        <Stat label="Open cases" value={data.stats.cases_open} />
        <Stat label="Sessions held" value={data.stats.sessions_this_month} />
        <Stat label="Hearings this week" value={data.stats.hearings_this_week} />
      </div>

      <SectionTitle>Administration</SectionTitle>
      <div className="space-y-2">
        {SHORTCUTS.map(({ href, icon: Icon, label }) => (
          <a
            key={href}
            href={href}
            className="flex min-h-12 items-center gap-3 rounded-lg border border-line bg-surface px-3"
          >
            <Icon size={20} className="text-green" aria-hidden />
            <span className="flex-1 font-medium">{t(label)}</span>
            <ExternalLink size={16} className="text-ink-soft" aria-hidden />
          </a>
        ))}
      </div>

      {data.by_state && (
        <div className="mt-4">
          <BarChart
            title="Sessions by state"
            data={data.by_state.map((s) => ({ label: s.state, value: s.sessions }))}
          />
        </div>
      )}
    </div>
  );
}
