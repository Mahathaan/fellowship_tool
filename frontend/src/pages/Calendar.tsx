import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { get } from "../api";
import { EVENT_COLOR, EventLegend, EventRow, Empty, Title } from "../components/widgets";
import type { UpcomingEvent } from "../types";

// Native Date only. A calendar library is 40 kB to draw a 7-column grid, and
// this one loads on 2G.
const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const startOfWeek = (d: Date) => addDays(d, -d.getDay());

/** Local calendar date, not UTC. `toISOString` would report the day before for
    every user east of Greenwich — India is +5:30, so local midnight is 18:30 the
    previous day in UTC and every date on this screen would be off by one. */
function iso(d: Date) {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** The days a grid has to draw: whole weeks covering the month, or one week. */
function gridDays(anchor: Date, view: "month" | "week") {
  const first =
    view === "week" ? anchor : new Date(anchor.getFullYear(), anchor.getMonth(), 1);
  const last =
    view === "week" ? anchor : new Date(anchor.getFullYear(), anchor.getMonth() + 1, 0);
  const from = startOfWeek(first);
  const to = addDays(startOfWeek(last), 6);
  const count = Math.round((to.getTime() - from.getTime()) / 86400000) + 1;
  return Array.from({ length: count }, (_, i) => addDays(from, i));
}

export default function Calendar() {
  const { t, i18n } = useTranslation();
  const today = iso(new Date());
  const [anchor, setAnchor] = useState(new Date());
  const [view, setView] = useState<"month" | "week">("month");
  const [selected, setSelected] = useState(today);
  const [events, setEvents] = useState<UpcomingEvent[] | null>(null);
  const [error, setError] = useState("");

  const days = useMemo(() => gridDays(anchor, view), [anchor, view]);
  const from = iso(days[0]);
  const to = iso(days[days.length - 1]);

  useEffect(() => {
    setEvents(null);
    setError("");
    get<UpcomingEvent[]>("fellowship_tool.nyaaya_fellowship.pwa.calendar", {
      from_date: from,
      to_date: to,
    })
      .then(setEvents)
      .catch((e) => setError(e.message));
  }, [from, to]);

  const byDay = useMemo(() => {
    const map = new Map<string, UpcomingEvent[]>();
    for (const e of events || []) map.set(e.date, [...(map.get(e.date) || []), e]);
    return map;
  }, [events]);

  const step = (n: number) =>
    setAnchor(
      view === "week"
        ? addDays(anchor, 7 * n)
        : new Date(anchor.getFullYear(), anchor.getMonth() + n, 1)
    );

  const title =
    view === "week"
      ? `${days[0].toLocaleDateString(i18n.language, { day: "numeric", month: "short" })} – ${days[6].toLocaleDateString(i18n.language, { day: "numeric", month: "short" })}`
      : anchor.toLocaleDateString(i18n.language, { month: "long", year: "numeric" });

  return (
    <div className="px-4 pb-4 pt-5">
      <Title>Calendar</Title>

      <div className="mt-3 flex items-center gap-2">
        <button
          type="button"
          aria-label={t("Previous")}
          onClick={() => step(-1)}
          className="flex h-11 w-11 items-center justify-center rounded-lg border border-line bg-surface"
        >
          <ChevronLeft size={18} aria-hidden />
        </button>
        <p className="flex-1 text-center font-semibold">{title}</p>
        <button
          type="button"
          aria-label={t("Next")}
          onClick={() => step(1)}
          className="flex h-11 w-11 items-center justify-center rounded-lg border border-line bg-surface"
        >
          <ChevronRight size={18} aria-hidden />
        </button>
      </div>

      <div role="tablist" aria-label={t("Calendar view")} className="mt-3 flex gap-2">
        {(["month", "week"] as const).map((v) => (
          <button
            key={v}
            role="tab"
            aria-selected={view === v}
            onClick={() => setView(v)}
            className={`min-h-10 flex-1 rounded-full border text-sm font-medium ${
              view === v ? "border-green bg-green text-white" : "border-line bg-surface text-ink"
            }`}
          >
            {t(v === "month" ? "Month" : "Week")}
          </button>
        ))}
      </div>

      <div className="mt-3 grid grid-cols-7 gap-1 text-center text-[11px] text-ink-soft">
        {days.slice(0, 7).map((d) => (
          <span key={d.getDay()}>{d.toLocaleDateString(i18n.language, { weekday: "narrow" })}</span>
        ))}
      </div>

      <div className="mt-1 grid grid-cols-7 gap-1">
        {days.map((d) => {
          const key = iso(d);
          const dayEvents = byDay.get(key) || [];
          const outside = view === "month" && d.getMonth() !== anchor.getMonth();
          return (
            <button
              key={key}
              type="button"
              aria-current={key === today ? "date" : undefined}
              aria-pressed={key === selected}
              onClick={() => setSelected(key)}
              className={`flex min-h-12 flex-col items-center justify-center rounded-lg border text-sm ${
                key === selected ? "border-green bg-green/10 font-semibold" : "border-transparent"
              } ${key === today ? "ring-1 ring-green" : ""} ${outside ? "text-ink-soft/50" : "text-ink"}`}
            >
              <span className="tabular-nums">{d.getDate()}</span>
              <span className="mt-0.5 flex h-1.5 gap-0.5">
                {[...new Set(dayEvents.map((e) => e.kind))].map((kind) => (
                  <span key={kind} className={`h-1.5 w-1.5 rounded-full ${EVENT_COLOR[kind]}`} />
                ))}
              </span>
            </button>
          );
        })}
      </div>

      <div className="mt-4">
        <EventLegend />
      </div>

      <h2 className="mb-2 mt-6 text-sm font-semibold">
        {new Date(selected + "T00:00:00").toLocaleDateString(i18n.language, {
          weekday: "long",
          day: "numeric",
          month: "long",
        })}
      </h2>
      {error && (
        <p role="alert" className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
          {error}
        </p>
      )}
      {events === null && !error && <p className="text-ink-soft">{t("Loading…")}</p>}
      {events !== null && (byDay.get(selected) || []).length === 0 && (
        <Empty message="Nothing on this day." />
      )}
      <div className="space-y-2">
        {(byDay.get(selected) || []).map((e) => (
          <EventRow key={`${e.kind}-${e.name}`} event={e} showFellow />
        ))}
      </div>
    </div>
  );
}
