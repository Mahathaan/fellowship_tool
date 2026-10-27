import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { get, getList } from "../api";
import { Empty, Title } from "../components/widgets";
import type { ReportData } from "../types";

const REPORTS = [
  { key: "engagement_by_state", label: "Engagement by state" },
  { key: "follow_up_conversion", label: "Follow-up conversion" },
  { key: "systemic_issues", label: "Systemic issues log" },
  { key: "hearing_schedule", label: "Hearing schedule" },
];

export default function Reports() {
  const { t } = useTranslation();
  // A State Manager arrives here straight from the "Systemic issues" card on her
  // home, so the report to open comes in the URL.
  const [params] = useSearchParams();
  const [active, setActive] = useState(params.get("report") || REPORTS[0].key);
  const [data, setData] = useState<ReportData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  // One period applies to every report — asked for on 4 September. `state` and
  // `search` are only read by the systemic-issues log; sending them to the others
  // is harmless, and the alternative is a per-report filter shape.
  const [filters, setFilters] = useState({ period: "all", month: "", year: "", state: "", search: "" });
  const [states, setStates] = useState<string[]>([]);

  const run = async (key: string, f = filters) => {
    setActive(key);
    setLoading(true);
    setError("");
    try {
      setData(
        await get<ReportData>("fellowship_tool.nyaaya_fellowship.pwa.report", {
          name: key,
          month: f.period === "month" ? f.month : "",
          year: f.period === "year" ? f.year : "",
          ...(key === "systemic_issues" ? { state: f.state, search: f.search } : {}),
        })
      );
    } catch (e: any) {
      setData(null);
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (params.get("report")) run(params.get("report") as string);
    getList("State", { fields: ["name"], orderBy: "name asc", limit: 50 })
      .then((rows) => setStates(rows.map((r) => r.name)))
      .catch(() => setStates([]));
    // Run-on-mount only; every later run is a tap on a tab or a filter.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const set = (key: string, value: string) => {
    const next = { ...filters, [key]: value };
    setFilters(next);
    run(active, next);
  };

  const thisYear = String(new Date().getFullYear());

  return (
    <div className="px-4 pb-4 pt-5">
      <Title>Reports</Title>

      <div role="tablist" aria-label={t("Report")} className="-mx-4 mt-3 flex gap-2 overflow-x-auto px-4 pb-1">
        {REPORTS.map((r) => (
          <button
            key={r.key}
            role="tab"
            aria-selected={active === r.key && data !== null}
            onClick={() => run(r.key)}
            className={`min-h-10 shrink-0 rounded-full border px-4 text-sm font-medium ${
              active === r.key && data ? "border-green bg-green text-white" : "border-line bg-surface"
            }`}
          >
            {t(r.label)}
          </button>
        ))}
      </div>

      <div className="mt-3 space-y-3 rounded-xl bg-fill p-3">
        <div>
          <label htmlFor="report-period" className="mb-1 block text-sm font-medium">
            {t("Period")}
          </label>
          <div className="flex gap-2">
            <select
              id="report-period"
              className="min-h-12 flex-1 rounded-lg border border-line bg-surface px-3"
              value={filters.period}
              onChange={(e) => set("period", e.target.value)}
            >
              <option value="all">{t("All time")}</option>
              <option value="month">{t("A month")}</option>
              <option value="year">{t("A year")}</option>
            </select>
            {filters.period === "month" && (
              <input
                type="month"
                aria-label={t("Month")}
                className="min-h-12 flex-1 rounded-lg border border-line bg-surface px-3"
                value={filters.month}
                onChange={(e) => set("month", e.target.value)}
              />
            )}
            {filters.period === "year" && (
              <input
                type="number"
                aria-label={t("Year")}
                min="2024"
                max="2100"
                placeholder={thisYear}
                className="min-h-12 flex-1 rounded-lg border border-line bg-surface px-3"
                value={filters.year}
                onChange={(e) => set("year", e.target.value)}
              />
            )}
          </div>
        </div>
      </div>

      {active === "systemic_issues" && (
        <div className="mt-3 space-y-3 rounded-xl bg-fill p-3">
          <div>
            <label htmlFor="issue-state" className="mb-1 block text-sm font-medium">
              {t("State")}
            </label>
            <select
              id="issue-state"
              className="min-h-12 w-full rounded-lg border border-line bg-surface px-3"
              value={filters.state}
              onChange={(e) => set("state", e.target.value)}
            >
              <option value="">{t("All states")}</option>
              {states.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="issue-search" className="mb-1 block text-sm font-medium">
              {t("Search the issues")}
            </label>
            <input
              id="issue-search"
              type="search"
              className="min-h-12 w-full rounded-lg border border-line bg-surface px-3"
              value={filters.search}
              onChange={(e) => set("search", e.target.value)}
            />
            {/* There is no category field on a systemic issue — it is a paragraph a
                fellow wrote. Free text is the honest filter until Nyaaya gives us a
                taxonomy; see the open question in BUILD_LOG. */}
            <p className="mt-1 text-sm text-ink-soft">
              {t("Categories are not recorded yet, so search the fellows' own words.")}
            </p>
          </div>
        </div>
      )}

      <div className="mt-4">
        {loading && <p className="text-ink-soft">{t("Loading…")}</p>}
        {error && (
          <p role="alert" className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
            {error}
          </p>
        )}
        {!data && !loading && !error && <Empty message="Pick a report to run it." />}
        {data && data.rows.length === 0 && <Empty message="Nothing to report for this period." />}
        {data && data.rows.length > 0 && (
          <div className="overflow-x-auto rounded-xl border border-line bg-surface">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left">
                  {data.columns.map((c) => (
                    <th key={c} scope="col" className="whitespace-nowrap px-3 py-2 font-semibold">
                      {t(c)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.rows.map((row, i) => (
                  <tr key={i}>
                    {row.map((cell, j) => (
                      <td key={j} className="px-3 py-2 align-top">
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
