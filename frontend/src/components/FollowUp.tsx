import { useState } from "react";
import { useTranslation } from "react-i18next";
import { updateDoc, uploadFile } from "../api";
import type { FormDef, FieldDef } from "../forms/defs";
import Field from "./Field";

/** Editing a record after it exists: the post-event half of an LLP session, the
    answer to a question, a video moving down the pipeline.
    Only the fields the form def marks as follow-up are editable here — the rest
    of the record stays as it was recorded. */
export default function FollowUp({
  def,
  doc,
  onSaved,
}: {
  def: FormDef;
  doc: any;
  onSaved: (doc: any) => void;
}) {
  const { t } = useTranslation();
  const fields = def.followUp!.fields;

  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(fields.map((f) => [f.name, doc[f.name] == null ? "" : String(doc[f.name])]))
  );
  const [files, setFiles] = useState<Record<string, File | null>>({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  const visible = fields.filter((f) => isVisible(f, values));

  const save = async () => {
    setSaving(true);
    setError("");
    try {
      // Attachments are their own field on the server; only the typed values go
      // in the update, and an empty box means "unchanged", not "erase this".
      const changed = Object.fromEntries(
        visible
          .filter((f) => f.type !== "attach" && values[f.name] !== String(doc[f.name] ?? ""))
          .map((f) => [f.name, values[f.name]])
      );
      let updated = doc;
      if (Object.keys(changed).length) updated = await updateDoc(def.doctype, doc.name, changed);
      for (const [fieldname, file] of Object.entries(files)) {
        if (file) await uploadFile(file, def.doctype, doc.name, fieldname);
      }
      setDone(true);
      onSaved(updated);
    } catch (e: any) {
      setError(e.message || t("Could not save. Check your connection and try again."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <form
      className="mt-4 rounded-xl border border-line bg-surface p-4"
      onSubmit={(e) => {
        e.preventDefault();
        save();
      }}
      noValidate
    >
      <h2 className="mb-3 font-semibold">{t(def.followUp!.title)}</h2>

      {visible.map((f) => (
        <Field
          key={f.name}
          def={f}
          value={values[f.name] || ""}
          file={files[f.name]}
          onChange={(v) => {
            setDone(false);
            setValues((prev) => ({ ...prev, [f.name]: v }));
          }}
          onFile={(file) => setFiles((fs) => ({ ...fs, [f.name]: file }))}
        />
      ))}

      {error && (
        <p role="alert" className="mb-3 rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
          {error}
        </p>
      )}
      {done && !error && (
        <p role="status" className="mb-3 text-sm text-teal-deep">
          {t("Saved")}
        </p>
      )}

      <button type="submit" disabled={saving} className="min-h-12 w-full">
        {saving ? t("Saving…") : t("Save")}
      </button>
    </form>
  );
}

function isVisible(f: FieldDef, values: Record<string, string>) {
  return !f.dependsOn || values[f.dependsOn.field] === f.dependsOn.value;
}
