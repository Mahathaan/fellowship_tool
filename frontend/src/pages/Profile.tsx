import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Title } from "../components/widgets";
import { LogOut, CalendarCheck } from "lucide-react";
import { call, get, logout } from "../api";
import { useSession } from "../store";
import { setLanguage } from "../i18n";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
];

export default function Profile() {
  const { t, i18n } = useTranslation();
  const session = useSession((s) => s.session)!;
  const [busy, setBusy] = useState(false);

  const signOut = async () => {
    setBusy(true);
    try {
      await logout();
    } finally {
      window.location.href = "/fellowship";
    }
  };

  return (
    <div className="px-4 pb-4 pt-5">
      <Title>Profile</Title>

      <div className="mt-4 rounded-xl border border-line bg-surface p-4">
        <p className="text-lg font-semibold">{session.full_name}</p>
        <p className="text-sm text-ink-soft">{session.user}</p>
        <p className="mt-2 text-sm">
          {t(session.role)}
          {session.state ? ` · ${session.state}` : ""}
        </p>
      </div>

      <GoogleCalendar />

      <h2 className="mb-2 mt-6 text-sm font-semibold">{t("Language")}</h2>
      <div className="flex gap-2" role="radiogroup" aria-label={t("Language")}>
        {LANGUAGES.map((l) => (
          <button
            key={l.code}
            role="radio"
            aria-checked={i18n.language === l.code}
            onClick={() => setLanguage(l.code)}
            className={`min-h-11 rounded-lg border px-4 font-medium ${
              i18n.language === l.code ? "border-green bg-green text-white" : "border-line bg-surface"
            }`}
          >
            {l.label}
          </button>
        ))}
      </div>

      <button
        onClick={signOut}
        disabled={busy}
        className="mt-8 flex min-h-12 w-full items-center justify-center gap-2 rounded-lg border border-line bg-surface font-medium text-danger disabled:opacity-60"
      >
        <LogOut size={18} aria-hidden />
        {t("Sign out")}
      </button>
    </div>
  );
}

interface CalendarStatus {
  can_connect: boolean;
  connected: boolean;
  calendar: string;
  connected_at: string;
}

/** Opt-in, and only for the people who supervise fellows. A fellow's own work is
    already their whole in-app calendar; pushing it into a personal Google account
    would move client-identifying data somewhere nobody controls. */
function GoogleCalendar() {
  const { t } = useTranslation();
  const [status, setStatus] = useState<CalendarStatus | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = () =>
    get<CalendarStatus>("fellowship_tool.nyaaya_fellowship.gcal.google_calendar_status")
      .then(setStatus)
      .catch((e) => setError(e.message));

  useEffect(() => {
    load();
  }, []);

  // The OAuth callback sends the browser back here with the outcome in the URL.
  const outcome = new URLSearchParams(window.location.search).get("google");

  const connect = async () => {
    setBusy(true);
    setError("");
    try {
      const { url } = await call<{ url: string }>(
        "fellowship_tool.nyaaya_fellowship.gcal.connect_google_calendar"
      );
      window.location.href = url;
    } catch (e: any) {
      setError(e.message);
      setBusy(false);
    }
  };

  const disconnect = async () => {
    setBusy(true);
    setError("");
    try {
      await call("fellowship_tool.nyaaya_fellowship.gcal.disconnect_google_calendar");
      await load();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!status?.can_connect) return null;

  return (
    <>
      <h2 className="mb-2 mt-6 text-sm font-semibold">{t("Google Calendar")}</h2>
      <div className="rounded-xl border border-line bg-surface p-4">
        {outcome === "failed" && (
          <p role="alert" className="mb-2 rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
            {t("Google did not complete the connection. Try again.")}
          </p>
        )}
        {status.connected ? (
          <>
            <p className="flex items-center gap-2 font-medium">
              <CalendarCheck size={18} className="text-green" aria-hidden />
              {status.calendar}
            </p>
            <p className="mt-0.5 text-sm text-ink-soft">
              {t("Your fellows' sessions and hearings are copied here.")}
            </p>
            <button
              type="button"
              onClick={disconnect}
              disabled={busy}
              className="mt-3 min-h-12 w-full rounded-lg border border-line bg-surface font-medium text-danger disabled:opacity-60"
            >
              {t("Disconnect")}
            </button>
          </>
        ) : (
          <>
            <p className="text-sm text-ink-soft">
              {t("Optional. Connect your own Google account to see your fellows' sessions and hearings in your normal calendar.")}
            </p>
            <button type="button" onClick={connect} disabled={busy} className="mt-3 min-h-12 w-full">
              {busy ? t("Opening Google…") : t("Connect Google Calendar")}
            </button>
          </>
        )}
        {error && (
          <p role="alert" className="mt-2 text-sm text-danger">
            {error}
          </p>
        )}
      </div>
    </>
  );
}
