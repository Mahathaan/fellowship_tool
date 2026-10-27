import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Scale } from "lucide-react";
import { login } from "../api";
import { setLanguage } from "../i18n";

// Plain Frappe username/password for now; the WhatsApp OTP flow replaces this
// once the client's Meta billing issue clears.
export default function Login() {
  const { t, i18n } = useTranslation();
  const [usr, setUsr] = useState("");
  const [pwd, setPwd] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(usr.trim(), pwd);
      // Full reload: the page re-renders with the logged-in CSRF token.
      window.location.href = "/fellowship";
    } catch {
      setError(t("Wrong email or password. Try again."));
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-screen max-w-lg flex-col justify-center bg-fill px-6">
      <div className="mb-8 text-center">
        <span className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-green text-white">
          <Scale size={32} aria-hidden />
        </span>
        <h1 className="text-2xl font-bold">{t("Welcome to Nyaaya")}</h1>
        <p className="mt-1 text-ink-soft">{t("Samvidhaan Fellowship field tool")}</p>
      </div>

      <form onSubmit={submit} className="space-y-4">
        <div>
          <label htmlFor="usr" className="mb-1 block text-sm font-medium">
            {t("Email")}
          </label>
          <input
            id="usr"
            type="email"
            autoComplete="username"
            required
            className="min-h-12 w-full rounded-lg border border-line bg-surface px-3 text-base"
            value={usr}
            onChange={(e) => setUsr(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="pwd" className="mb-1 block text-sm font-medium">
            {t("Password")}
          </label>
          <input
            id="pwd"
            type="password"
            autoComplete="current-password"
            required
            className="min-h-12 w-full rounded-lg border border-line bg-surface px-3 text-base"
            value={pwd}
            onChange={(e) => setPwd(e.target.value)}
          />
        </div>
        {error && (
          <p role="alert" className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={busy}
          className="min-h-12 w-full rounded-lg bg-green font-semibold text-white disabled:opacity-60"
        >
          {busy ? t("Signing in…") : t("Sign in")}
        </button>
      </form>

      <div className="mt-8 flex justify-center gap-4 text-sm">
        <button
          className={`ghost ${i18n.language === "en" ? "font-semibold text-green" : "text-ink-soft"}`}
          onClick={() => setLanguage("en")}
        >
          English
        </button>
        <button
          className={`ghost ${i18n.language === "hi" ? "font-semibold text-green" : "text-ink-soft"}`}
          onClick={() => setLanguage("hi")}
        >
          हिन्दी
        </button>
      </div>
    </div>
  );
}
