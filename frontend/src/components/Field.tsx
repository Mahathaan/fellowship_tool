import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { getList } from "../api";
import type { FieldDef } from "../forms/defs";

interface Props {
  def: FieldDef;
  value: string;
  file?: File | null;
  readOnly?: boolean;
  error?: string;
  /** Value of `def.link.filterField`, for link fields narrowed by another answer. */
  filterValue?: string;
  onChange: (value: string) => void;
  onFile?: (file: File | null) => void;
}

interface Option {
  value: string;
  label: string;
}

// One control per DocType field type. Native inputs only: date pickers, number
// keyboards and file capture all come free from the platform.
export default function Field({
  def,
  value,
  file,
  readOnly,
  error,
  filterValue,
  onChange,
  onFile,
}: Props) {
  const { t } = useTranslation();
  const id = `field-${def.name}`;
  const { link } = def;
  const waitingOnFilter = !!link?.filterField && !filterValue;

  const [linkOptions, setLinkOptions] = useState<Option[]>([]);
  const [linkFailed, setLinkFailed] = useState(false);

  useEffect(() => {
    if (!link || waitingOnFilter) {
      setLinkOptions([]);
      return;
    }
    let live = true;
    setLinkFailed(false);
    getList(link.doctype, {
      fields: ["name", link.labelField],
      filters: link.filterField ? [[link.filterField, "=", filterValue]] : undefined,
      orderBy: `${link.labelField} asc`,
      limit: 500,
    })
      .then((rows) => {
        if (live) setLinkOptions(rows.map((r) => ({ value: r.name, label: r[link.labelField] })));
      })
      .catch(() => {
        if (live) setLinkFailed(true);
      });
    return () => {
      live = false;
    };
  }, [link?.doctype, link?.labelField, link?.filterField, filterValue, waitingOnFilter]);

  const options: Option[] =
    def.type === "link" ? linkOptions : (def.options || []).map((o) => ({ value: o, label: t(o) }));
  const base =
    "w-full min-h-12 rounded-lg border bg-surface px-3 py-2.5 text-base text-ink " +
    (error ? "border-danger" : "border-line");

  return (
    <div className="mb-4">
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-ink">
        {t(def.label)}
        {def.required && (
          <span className="text-danger" aria-hidden>
            {" "}*
          </span>
        )}
      </label>
      {def.type === "select" || def.type === "link" ? (
        <select
          id={id}
          className={base}
          value={value}
          disabled={readOnly || waitingOnFilter}
          required={def.required}
          onChange={(e) => onChange(e.target.value)}
        >
          <option value="">{waitingOnFilter ? t("Choose a state first") : t("Select…")}</option>
          {options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      ) : def.type === "text" ? (
        <textarea
          id={id}
          className={`${base} min-h-24`}
          value={value}
          readOnly={readOnly}
          required={def.required}
          onChange={(e) => onChange(e.target.value)}
        />
      ) : def.type === "check" ? (
        <label className="flex min-h-12 items-center gap-3">
          <input
            id={id}
            type="checkbox"
            className="h-6 w-6 rounded border-line"
            checked={value === "1"}
            disabled={readOnly}
            onChange={(e) => onChange(e.target.checked ? "1" : "0")}
          />
          <span className="text-base">{t("Yes")}</span>
        </label>
      ) : def.type === "attach" ? (
        <input
          id={id}
          type="file"
          className="block w-full text-sm text-ink-soft file:mr-3 file:min-h-11 file:rounded-lg file:border-0 file:bg-green file:px-4 file:text-white"
          onChange={(e) => onFile?.(e.target.files?.[0] || null)}
          aria-describedby={file ? `${id}-chosen` : undefined}
        />
      ) : (
        <input
          id={id}
          type={
            def.type === "date"
              ? "date"
              : def.type === "datetime"
                ? "datetime-local"
                : def.type === "int"
                  ? "number"
                  : "text"
          }
          inputMode={def.type === "int" ? "numeric" : undefined}
          className={base}
          value={def.type === "datetime" ? value.replace(" ", "T").slice(0, 16) : value}
          readOnly={readOnly}
          required={def.required}
          // Frappe stores a Datetime as "YYYY-MM-DD HH:mm:ss"; the native control
          // speaks "YYYY-MM-DDTHH:mm". Translate here, once, rather than in every
          // caller that touches a datetime field.
          onChange={(e) =>
            onChange(def.type === "datetime" ? e.target.value.replace("T", " ") : e.target.value)
          }
        />
      )}
      {file && (
        <p id={`${id}-chosen`} className="mt-1 text-sm text-ink-soft">
          {file.name}
        </p>
      )}
      {def.hint && (
        <p className="mt-1 text-sm text-ink-soft">
          <Link className="text-green underline" to={def.hint.to}>
            {t(def.hint.text)}
          </Link>
        </p>
      )}
      {linkFailed && (
        <p role="alert" className="mt-1 text-sm text-danger">
          {t("Could not load the list. Check your connection and try again.")}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-1 text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
