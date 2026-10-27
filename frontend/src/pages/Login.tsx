import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Scale } from "lucide-react";
import { login, sendOtp, verifyOtp } from "../api";
import { setLanguage } from "../i18n";

// SMS OTP over MSG91 is the way in. Email and password stays behind a link
// for the users who have no mobile_no on their account yet.
type Step = "phone" | "code" | "email";

const digits = (v: string) => v.replace(/\D/g, "");
const pretty = (ten: string) => `+91 ${ten.slice(0, 5)} ${ten.slice(5)}`;

export default function Login() {
  const { t, i18n } = useTranslation();
  const [step, setStep] = useState<Step>("phone");
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [otpLength, setOtpLength] = useState(6);
  const [resendIn, setResendIn] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [usr, setUsr] = useState("");
  const [pwd, setPwd] = useState("");
  const codeInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (resendIn <= 0) return;
    const id = setInterval(() => setResendIn((s) => s - 1), 1000);
    return () => clearInterval(id);
  }, [resendIn]);

  useEffect(() => {
    if (step === "code") codeInput.current?.focus();
  }, [step]);

  // Server messages are already plain sentences; t() turns the known ones
  // into the user's language and leaves anything unexpected as it came.
  const fail = (e: unknown) => {
    const msg = e instanceof Error && e.message ? e.message : "";
    setError(msg ? t(msg) : t("Something went wrong. Try again."));
    setBusy(false);
  };

  const requestCode = async (e?: React.FormEvent) => {
    e?.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await sendOtp(phone);
      setOtpLength(res.otp_length);
      setResendIn(res.resend_after);
      setCode("");
      setStep("code");
      setBusy(false);
    } catch (err) {
      fail(err);
    }
  };

  const submitCode = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await verifyOtp(phone, code);
      // Full reload: the page comes back with the logged-in CSRF token and
      // the role dashboard behind it.
      window.location.href = "/fellowship";
    } catch (err) {
      fail(err);
    }
  };

  const submitEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(usr.trim(), pwd);
      window.location.href = "/fellowship";
    } catch {
      setError(t("Wrong email or password. Try again."));
      setBusy(false);
    }
  };

  const field = "min-h-12 w-full rounded-lg border border-line bg-surface px-3 text-base";
  const primary = "min-h-12 w-full rounded-lg bg-green font-semibold text-white disabled:opacity-60";

  return (
    <div className="mx-auto flex min-h-screen max-w-lg flex-col justify-center bg-fill px-6">
      <div className="mb-8 text-center">
        <span className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-green text-white">
          <Scale size={32} aria-hidden />
        </span>
        <h1 className="text-2xl font-bold">{t("Welcome to Nyaaya")}</h1>
        <p className="mt-1 text-ink-soft">{t("Samvidhaan Fellowship field tool")}</p>
      </div>

      {step === "phone" && (
        <form onSubmit={requestCode} className="space-y-4">
          <div>
            <label htmlFor="phone" className="mb-1 block text-sm font-medium">
              {t("Mobile number")}
            </label>
            <div className="flex items-stretch gap-2">
              <span className="flex min-h-12 items-center rounded-lg border border-line bg-surface px-3 text-base text-ink-soft">
                +91
              </span>
              <input
                id="phone"
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                autoFocus
                maxLength={10}
                placeholder="98765 43210"
                className={field}
                value={phone}
                onChange={(e) => setPhone(digits(e.target.value).slice(0, 10))}
              />
            </div>
          </div>
          {error && <Alert>{error}</Alert>}
          <button type="submit" disabled={busy || phone.length !== 10} className={primary}>
            {busy ? t("Sending…") : t("Send code")}
          </button>
        </form>
      )}

      {step === "code" && (
        <form onSubmit={submitCode} className="space-y-4">
          <p className="text-ink-soft">{t("We sent a code to {{number}}", { number: pretty(phone) })}</p>
          <div>
            <label htmlFor="code" className="mb-1 block text-sm font-medium">
              {t("Enter the code")}
            </label>
            <input
              id="code"
              ref={codeInput}
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={otpLength}
              className={`${field} tracking-[0.4em]`}
              value={code}
              onChange={(e) => setCode(digits(e.target.value).slice(0, otpLength))}
            />
          </div>
          {error && <Alert>{error}</Alert>}
          <button type="submit" disabled={busy || code.length !== otpLength} className={primary}>
            {busy ? t("Verifying…") : t("Verify")}
          </button>
          <div className="flex items-center justify-between text-sm">
            <button
              type="button"
              className="ghost text-ink-soft"
              onClick={() => {
                setStep("phone");
                setCode("");
                setError("");
              }}
            >
              {t("Change number")}
            </button>
            {resendIn > 0 ? (
              <span className="text-ink-soft">
                {t("Resend code in {{seconds}}s", { seconds: resendIn })}
              </span>
            ) : (
              <button
                type="button"
                disabled={busy}
                className="ghost font-semibold text-green disabled:opacity-60"
                onClick={() => requestCode()}
              >
                {t("Resend code")}
              </button>
            )}
          </div>
        </form>
      )}

      {step === "email" && (
        <form onSubmit={submitEmail} className="space-y-4">
          <div>
            <label htmlFor="usr" className="mb-1 block text-sm font-medium">
              {t("Email")}
            </label>
            <input
              id="usr"
              type="email"
              autoComplete="username"
              required
              className={field}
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
              className={field}
              value={pwd}
              onChange={(e) => setPwd(e.target.value)}
            />
          </div>
          {error && <Alert>{error}</Alert>}
          <button type="submit" disabled={busy} className={primary}>
            {busy ? t("Signing in…") : t("Sign in")}
          </button>
        </form>
      )}

      <div className="mt-6 text-center text-sm">
        <button
          type="button"
          className="ghost text-ink-soft underline"
          onClick={() => {
            setStep(step === "email" ? "phone" : "email");
            setError("");
          }}
        >
          {step === "email" ? t("Sign in with your phone instead") : t("Sign in with email instead")}
        </button>
      </div>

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

function Alert({ children }: { children: React.ReactNode }) {
  return (
    <p role="alert" className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
      {children}
    </p>
  );
}
