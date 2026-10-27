import { Outlet, NavLink } from "react-router-dom";
import { Home, FolderOpen, Plus, CalendarDays, Bell, User } from "lucide-react";
import { get } from "../api";
import { useTranslation } from "react-i18next";
import { useEffect, useState } from "react";

const TABS = [
  { to: "/", icon: Home, label: "Home" },
  { to: "/records", icon: FolderOpen, label: "Records" },
  { to: "/new", icon: Plus, label: "Add" },
  { to: "/calendar", icon: CalendarDays, label: "Calendar" },
  { to: "/alerts", icon: Bell, label: "Alerts" },
  { to: "/profile", icon: User, label: "Profile" },
];

export default function Layout() {
  const { t } = useTranslation();
  const online = useOnline();
  const alerts = useAlertCount();

  return (
    <div className="mx-auto flex min-h-screen max-w-lg flex-col bg-fill">
      {!online && (
        <div role="status" className="bg-ink px-4 py-2 text-center text-sm text-white">
          {t("You are offline. Saving needs a connection.")}
        </div>
      )}
      <main className="flex-1 pb-24">
        <Outlet />
      </main>
      {/* iOS tab bar: hairline on top, translucent white, six items, labels at
          10px so six fit a 360px screen without truncating. */}
      <nav
        aria-label={t("Main navigation")}
        className="fixed inset-x-0 bottom-0 z-10 mx-auto max-w-lg border-t border-line bg-surface/95 backdrop-blur pb-[env(safe-area-inset-bottom)]"
      >
        <ul className="flex">
          {TABS.map(({ to, icon: Icon, label }) => (
            <li key={to} className="flex-1">
              <NavLink
                to={to}
                end={to === "/"}
                className={({ isActive }) =>
                  `flex min-h-14 flex-col items-center justify-center gap-1 text-[10px] leading-none ${
                    isActive ? "font-semibold text-green" : "text-ink-soft"
                  }`
                }
              >
                {to === "/new" ? (
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-green text-white">
                    <Icon size={18} aria-hidden />
                  </span>
                ) : (
                  <span className="relative">
                    <Icon size={22} aria-hidden />
                    {to === "/alerts" && alerts > 0 && (
                      <span
                        className="absolute -right-2 -top-1 min-w-4 rounded-full bg-danger px-1 text-[10px] font-bold leading-4 text-white"
                        aria-label={t("{{n}} unread", { n: alerts })}
                      >
                        {alerts > 9 ? "9+" : alerts}
                      </span>
                    )}
                  </span>
                )}
                <span>{t(label)}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}

function useOnline() {
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => {
    const up = () => setOnline(true);
    const down = () => setOnline(false);
    window.addEventListener("online", up);
    window.addEventListener("offline", down);
    return () => {
      window.removeEventListener("online", up);
      window.removeEventListener("offline", down);
    };
  }, []);
  return online;
}

/** The number on the Alerts tab. One call per app load: a badge that polls on a
    2G connection costs more than it tells anyone. */
function useAlertCount() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    get<{ count: number }>("fellowship_tool.nyaaya_fellowship.pwa.alerts")
      .then((a) => setCount(a.count))
      .catch(() => setCount(0));
  }, []);
  return count;
}
