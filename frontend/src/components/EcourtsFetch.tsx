import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Search } from "lucide-react";
import { call } from "../api";

interface Props {
  cnr: string;
  onCnr: (cnr: string) => void;
  onFilled: (fields: Record<string, string>) => void;
}

// CNR lookup fills the court fields below; every field stays editable because
// eCourts has no official API and manual entry is a first-class path.
export default function EcourtsFetch({ cnr, onCnr, onFilled }: Props) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [ok, setOk] = useState(false);

  const fetchCase = async () => {
    setBusy(true);
    setMessage("");
    setOk(false);
    try {
      const data = await call<Record<string, string>>(
        "fellowship_tool.nyaaya_fellowship.pwa.fetch_ecourts_case",
        { cnr: cnr.trim() }
      );
      const filled = Object.fromEntries(Object.entries(data).filter(([, v]) => v));
      onFilled(filled);
      setOk(true);
      setMessage(
        Object.keys(filled).length
          ? t("Case details filled. Check and correct them below.")
          : t("No details came back. Enter the case manually below.")
      );
    } catch (e: any) {
      setMessage(e.message || t("Could not reach eCourts. Enter the case details manually."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mb-5 rounded-lg border border-line bg-surface p-3">
      <label htmlFor="cnr" className="mb-1 block text-sm font-medium">
        {t("CNR number")}
      </label>
      <div className="flex gap-2">
        <input
          id="cnr"
          className="min-h-12 flex-1 rounded-lg border border-line px-3 text-base"
          value={cnr}
          maxLength={16}
          placeholder="MHAU019999992024"
          onChange={(e) => onCnr(e.target.value.toUpperCase())}
        />
        <button
          type="button"
          onClick={fetchCase}
          disabled={busy || cnr.trim().length < 16}
          className="flex min-h-12 items-center gap-1.5 rounded-lg bg-green px-4 font-medium text-white disabled:opacity-50"
        >
          <Search size={18} aria-hidden />
          {busy ? t("Fetching…") : t("Fetch case")}
        </button>
      </div>
      {message && (
        <p role="status" className={`mt-2 text-sm ${ok ? "text-teal-deep" : "text-danger"}`}>
          {message}
        </p>
      )}
    </div>
  );
}
