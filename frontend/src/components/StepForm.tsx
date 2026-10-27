import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { insertDoc, uploadFile } from "../api";
import { useSession } from "../store";
import { ROLES } from "../types";
import type { FormDef, FieldDef } from "../forms/defs";
import Field from "./Field";
import EcourtsFetch from "./EcourtsFetch";

// Index 0 is the fellow's own standing work — videos, questions — which sits
// outside the client journey.
const LAYER_COLOR = ["bg-teal-deep", "bg-layer-1", "bg-layer-2", "bg-layer-3", "bg-layer-4"];

/** Where an unfinished form lives between visits. Per form, per browser — a
    draft is one person's half-written answer, not shared state. */
const draftKey = (slug: string) => `nyaaya.draft.${slug}`;

function readDraft(slug: string): Record<string, string> | null {
  try {
    const raw = localStorage.getItem(draftKey(slug));
    return raw ? JSON.parse(raw) : null;
  } catch {
    // Private windows and blocked site data throw on access, not just on read.
    return null;
  }
}

export default function StepForm({
  def,
  initial,
}: {
  def: FormDef;
  initial?: Record<string, string>;
}) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const session = useSession((s) => s.session)!;
  const isFellow = session.role === ROLES.fellow;

  const [step, setStep] = useState(0);
  // Whichever field the form calls the fellow — `fellow` on a layer record,
  // `first_fellow` on a Client — is the session user by default.
  const [values, setValues] = useState<Record<string, string>>(() => {
    const seed: Record<string, string> = { state: session.state || "" };
    for (const f of def.steps.flatMap((s) => s.fields)) {
      if (f.fellowField) seed[f.name] = session.user;
    }
    // A draft is the fellow's own words and beats every default; `fixed` still
    // wins over it, because a plan is a plan however the draft was started.
    return { ...seed, ...initial, ...readDraft(def.slug), ...def.fixed };
  });
  const [hadDraft] = useState(() => readDraft(def.slug) !== null);
  const [files, setFiles] = useState<Record<string, File | null>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");

  // A fellow logs only their own work, in their own state. Both are pre-filled and
  // locked — unless the account has no state on it, in which case they must pick one
  // or the record saves invisible to their manager.
  const lockedForFellow = (f: FieldDef) =>
    isFellow && (!!f.fellowField || (!!f.stateField && !!session.state));

  const steps = def.steps;
  const current = steps[step];
  const visible = current.fields.filter((f) => isVisible(f, values));

  // Save-and-exit, asked for on 4 September: every keystroke is kept locally, so
  // leaving the form — or losing signal, or a phone dying — does not lose the
  // answers. Cleared the moment the record actually saves.
  useEffect(() => {
    try {
      localStorage.setItem(draftKey(def.slug), JSON.stringify(values));
    } catch {
      // Storage full or blocked. The form still works; the draft just is not kept.
    }
  }, [def.slug, values]);

  const clearDraft = () => {
    try {
      localStorage.removeItem(draftKey(def.slug));
    } catch {
      /* nothing to clear */
    }
  };

  const discard = () => {
    clearDraft();
    navigate("/new", { replace: true });
  };

  const set = (name: string, value: string) => {
    // A district belongs to one state, so changing the state invalidates it.
    const dependents = def.steps
      .flatMap((s) => s.fields)
      .filter((f) => f.link?.filterField === name)
      .map((f) => f.name);
    setValues((v) => ({ ...v, [name]: value, ...Object.fromEntries(dependents.map((d) => [d, ""])) }));
    setErrors((e) => ({ ...e, [name]: "" }));
  };

  const validateStep = () => {
    const missing: Record<string, string> = {};
    for (const f of visible) {
      if (f.required && !values[f.name]?.trim()) missing[f.name] = t("This field is required");
    }
    setErrors(missing);
    return Object.keys(missing).length === 0;
  };

  const save = async () => {
    if (!validateStep()) return;
    setSaving(true);
    setSaveError("");
    try {
      const doc = await insertDoc(def.doctype, values);
      clearDraft();
      // Attachments after insert; a failed upload never loses the record.
      for (const [fieldname, file] of Object.entries(files)) {
        if (file) await uploadFile(file, def.doctype, doc.name, fieldname);
      }
      navigate(`/records/${encodeURIComponent(def.doctype)}/${encodeURIComponent(doc.name)}`, {
        replace: true,
        state: { saved: true },
      });
    } catch (e: any) {
      setSaveError(e.message || t("Could not save. Check your connection and try again."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="px-4 pt-4">
      <header className="mb-4">
        <div className={`mb-3 h-1 w-12 rounded-full ${LAYER_COLOR[def.layer]}`} aria-hidden />
        <h1 className="text-xl font-bold">{t(def.title)}</h1>
        <p className="text-sm text-ink-soft">
          {t("Step {{n}} of {{total}}", { n: step + 1, total: steps.length })} — {t(current.title)}
        </p>
        <div className="mt-2 flex gap-1.5" aria-hidden>
          {steps.map((_, i) => (
            <span
              key={i}
              className={`h-2 w-2 rounded-full ${i <= step ? LAYER_COLOR[def.layer] : "bg-line"}`}
            />
          ))}
        </div>
      </header>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          step === steps.length - 1 ? save() : validateStep() && setStep(step + 1);
        }}
        noValidate
      >
        {def.ecourts && step === steps.length - 1 && (
          <EcourtsFetch
            onFilled={(fetched) => setValues((v) => ({ ...v, ...fetched }))}
            cnr={values.cnr_number || ""}
            onCnr={(cnr) => set("cnr_number", cnr)}
          />
        )}

        {visible.map((f) => (
          <Field
            key={f.name}
            def={f}
            value={values[f.name] || ""}
            file={files[f.name]}
            readOnly={lockedForFellow(f)}
            error={errors[f.name]}
            filterValue={f.link?.filterField ? values[f.link.filterField] : undefined}
            onChange={(v) => set(f.name, v)}
            onFile={(file) => setFiles((fs) => ({ ...fs, [f.name]: file }))}
          />
        ))}

        {saveError && (
          <p role="alert" className="mb-3 rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
            {saveError}
          </p>
        )}

        {hadDraft && (
          <p role="status" className="mb-3 rounded-lg bg-fill px-3 py-2 text-sm text-ink-soft">
            {t("Picked up where you left off.")}{" "}
            <button type="button" className="text-green underline" onClick={discard}>
              {t("Start again")}
            </button>
          </p>
        )}

        <div className="mt-6 flex gap-3">
          {step > 0 && (
            <button
              type="button"
              onClick={() => setStep(step - 1)}
              className="min-h-12 flex-1 rounded-lg border border-line bg-surface font-medium text-ink"
            >
              {t("Back")}
            </button>
          )}
          <button
            type="submit"
            disabled={saving}
            className="min-h-12 flex-1 rounded-lg bg-green font-semibold text-white disabled:opacity-60"
          >
            {saving ? t("Saving…") : step === steps.length - 1 ? t("Save") : t("Next")}
          </button>
        </div>

        {/* Leaving is safe: what is typed is already kept on this phone. */}
        <button
          type="button"
          onClick={() => navigate("/new")}
          className="mt-3 min-h-12 w-full rounded-lg bg-transparent font-medium text-ink-soft"
        >
          {t("Save and exit")}
        </button>
      </form>
    </div>
  );
}

function isVisible(f: FieldDef, values: Record<string, string>) {
  return !f.dependsOn || values[f.dependsOn.field] === f.dependsOn.value;
}
