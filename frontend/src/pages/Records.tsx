import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { SlidersHorizontal } from "lucide-react";
import { get, getList } from "../api";
import { FORMS } from "../forms/defs";
import { RecordCard, Empty, Title } from "../components/widgets";
import type { RecordRow } from "../types";

interface Filters {
  search: string;
  fellow: string;
  status: string;
  from: string;
  to: string;
}

const EMPTY: Filters = { search: "", fellow: "", status: "", from: "", to: "" };

// Server-side permission scoping decides whose records come back: a fellow
// sees their own, a coordinator their fellows', a manager their state. The
// filters below narrow that, they never widen it.
export default function Records() {
  const { t } = useTranslation();
  const [active, setActive] = useState(FORMS[0]);
  const [rows, setRows] = useState<RecordRow[] | null>(null);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState<Filters>(EMPTY);
  const [open, setOpen] = useState(false);
  const [fellows, setFellows] = useState<string[]>([]);
  const [unread, setUnread] = useState<Record<string, number>>({});

  const fellowField = active.doctype === "Client" ? "first_fellow" : "fellow";
  const dirty = JSON.stringify(filters) !== JSON.stringify(EMPTY);

  // Only the fellows this user can already see, because the query is scoped like
  // every other one. One column, so the payload stays small on a slow line.
  useEffect(() => {
    setFilters(EMPTY);
    getList(active.doctype, { fields: [fellowField], orderBy: `${fellowField} asc`, limit: 500 })
      .then((data) => setFellows([...new Set(data.map((r) => r[fellowField]).filter(Boolean))]))
      .catch(() => setFellows([]));
    get<{ parent_name: string; unread: number }[]>(
      "fellowship_tool.nyaaya_fellowship.pwa.unread_comments",
      { parent_doctype: active.doctype }
    )
      .then((r) => setUnread(Object.fromEntries(r.map((x) => [x.parent_name, x.unread]))))
      .catch(() => setUnread({}));
  }, [active, fellowField]);

  const query = useMemo(() => {
    const f: any[] = [];
    if (filters.search) f.push(["name", "like", `%${filters.search}%`]);
    if (filters.fellow) f.push([fellowField, "=", filters.fellow]);
    if (filters.status && active.statusFilter)
      f.push([active.statusFilter.field, "=", filters.status]);
    if (filters.from) f.push([active.dateField, ">=", filters.from]);
    if (filters.to) f.push([active.dateField, "<=", filters.to]);
    return f;
  }, [filters, active, fellowField]);

  useEffect(() => {
    setRows(null);
    setError("");
    getList(active.doctype, {
      fields: [
        "name",
        active.dateField,
        fellowField,
        "state",
        ...(active.validated === false ? [] : ["validation_status"]),
        ...(active.listFields || []),
      ],
      filters: query.length ? query : undefined,
      orderBy: "modified desc",
      limit: 50,
    })
      .then((data) =>
        setRows(
          data.map((r) => ({
            ...r,
            doctype: active.doctype,
            date: r[active.dateField],
            fellow: r[fellowField],
          }))
        )
      )
      .catch((e) => setError(e.message));
  }, [active, query, fellowField]);

  const set = (key: keyof Filters, value: string) => setFilters((f) => ({ ...f, [key]: value }));

  return (
    <div className="px-4 pb-4 pt-5">
      <Title>Records</Title>

      <div role="tablist" aria-label={t("Record type")} className="-mx-4 mt-3 flex gap-2 overflow-x-auto px-4 pb-1">
        {FORMS.map((f) => (
          <button
            key={f.slug}
            role="tab"
            aria-selected={active.slug === f.slug}
            onClick={() => setActive(f)}
            className={`min-h-10 shrink-0 rounded-full border px-4 text-sm font-medium ${
              active.slug === f.slug
                ? "border-green bg-green text-white"
                : "border-line bg-surface text-ink"
            }`}
          >
            {t(f.title)}
          </button>
        ))}
      </div>

      <div className="mt-3 flex gap-2">
        <input
          type="search"
          aria-label={t("Search by record number")}
          placeholder={t("Search by record number")}
          className="min-h-12 flex-1 rounded-lg border border-line bg-surface px-3"
          value={filters.search}
          onChange={(e) => set("search", e.target.value)}
        />
        <button
          type="button"
          aria-expanded={open}
          aria-label={t("Filters")}
          onClick={() => setOpen(!open)}
          className={`flex h-12 w-12 items-center justify-center rounded-lg border ${
            dirty ? "border-green bg-green text-white" : "border-line bg-surface text-ink"
          }`}
        >
          <SlidersHorizontal size={18} aria-hidden />
        </button>
      </div>

      {open && (
        <div className="mt-2 space-y-3 rounded-xl border border-line bg-surface p-3">
          <Select
            label="Fellow"
            value={filters.fellow}
            options={fellows}
            onChange={(v) => set("fellow", v)}
          />
          {active.statusFilter && (
            <Select
              label="Status"
              value={filters.status}
              options={active.statusFilter.options}
              translate
              onChange={(v) => set("status", v)}
            />
          )}
          <div className="flex gap-2">
            <DateBox label="From" value={filters.from} onChange={(v) => set("from", v)} />
            <DateBox label="To" value={filters.to} onChange={(v) => set("to", v)} />
          </div>
          {dirty && (
            <button
              type="button"
              onClick={() => setFilters(EMPTY)}
              className="min-h-11 w-full rounded-lg border border-line bg-surface font-medium text-ink"
            >
              {t("Clear filters")}
            </button>
          )}
        </div>
      )}

      <div className="mt-4 space-y-2">
        {error && (
          <p role="alert" className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
            {error}
          </p>
        )}
        {rows === null && !error && <p className="text-ink-soft">{t("Loading…")}</p>}
        {rows?.length === 0 && (
          <Empty message={dirty ? "Nothing matches those filters." : emptyFor(active.doctype)} />
        )}
        {rows?.map((r) => (
          <RecordCard key={r.name} row={r} showFellow unread={unread[r.name]} />
        ))}
      </div>
    </div>
  );
}

/** Say what is missing, not that data is. A fellow reading "No data" learns
    nothing; "No sessions yet" tells them which list they are looking at. */
function emptyFor(doctype: string) {
  return (
    {
      "LLP Session": "No sessions yet",
      "Client Counselling": "No counselling recorded yet",
      "New Client Onboarding": "No cases yet",
      "Pre Litigation Support": "No pre-litigation requests yet",
      "Video Documentation": "No videos yet",
      "Ask Nyaaya Question": "No questions assigned yet",
      Client: "No clients yet",
    }[doctype] || "Nothing here yet"
  );
}

function Select({
  label,
  value,
  options,
  translate,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  translate?: boolean;
  onChange: (v: string) => void;
}) {
  const { t } = useTranslation();
  const id = `filter-${label}`;
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {t(label)}
      </label>
      <select
        id={id}
        className="min-h-12 w-full rounded-lg border border-line bg-surface px-3"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">{t("Any")}</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {translate ? t(o) : o}
          </option>
        ))}
      </select>
    </div>
  );
}

function DateBox({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
}) {
  const { t } = useTranslation();
  const id = `filter-${label}`;
  return (
    <div className="flex-1">
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {t(label)}
      </label>
      <input
        id={id}
        type="date"
        className="min-h-12 w-full rounded-lg border border-line bg-surface px-3"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}
