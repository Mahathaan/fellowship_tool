import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { RecordRow, Hearing, UpcomingEvent, EventKind } from "../types";
import { formByDoctype } from "../forms/defs";

export function Stat({ label, value }: { label: string; value: number | string }) {
  const { t } = useTranslation();
  return (
    <div className="rounded-xl bg-fill px-3 py-3">
      <p className="text-[26px] font-semibold leading-none tracking-tight tabular-nums">{value}</p>
      <p className="mt-1.5 text-xs leading-tight text-ink-soft">{t(label)}</p>
    </div>
  );
}

/** A screen's large title. iOS puts it in the content, not in a bar. */
export function Title({ children, subtitle }: { children: string; subtitle?: string }) {
  const { t } = useTranslation();
  return (
    <header className="mb-1 pt-2">
      <h1 className="text-[28px] font-bold leading-tight tracking-tight">{t(children)}</h1>
      {subtitle && <p className="mt-0.5 text-sm text-ink-soft">{subtitle}</p>}
    </header>
  );
}

/** A grouped list: one card, hairlines between rows, no box per row. */
export function Group({ children }: { children: React.ReactNode }) {
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-surface [&>*+*]:border-t [&>*+*]:border-line">
      {children}
    </div>
  );
}

// Horizontal bars in plain divs; a chart library earns nothing at this size.
export function BarChart({
  data,
  title,
}: {
  data: { label: string; value: number }[];
  title: string;
}) {
  const { t } = useTranslation();
  const max = Math.max(...data.map((d) => d.value), 1);
  return (
    <section className="rounded-xl border border-line bg-surface p-4">
      <h2 className="mb-3 text-sm font-semibold">{t(title)}</h2>
      {data.length === 0 && <p className="text-sm text-ink-soft">{t("Nothing recorded in any state yet")}</p>}
      <ul className="space-y-2">
        {data.map((d) => (
          <li key={d.label}>
            <div className="mb-0.5 flex justify-between text-sm">
              <span>{d.label}</span>
              <span className="tabular-nums text-ink-soft">{d.value}</span>
            </div>
            <div className="h-2.5 rounded-full bg-fill">
              <div
                className="h-2.5 rounded-full bg-green"
                style={{ width: `${(d.value / max) * 100}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

const LAYER_DOT = ["bg-ink-soft", "bg-layer-1", "bg-layer-2", "bg-layer-3", "bg-layer-4"];

export function RecordCard({
  row,
  showFellow,
  unread,
}: {
  row: RecordRow;
  showFellow?: boolean;
  unread?: number;
}) {
  const { t } = useTranslation();
  const def = formByDoctype(row.doctype);
  return (
    <Link
      to={`/records/${encodeURIComponent(row.doctype)}/${encodeURIComponent(row.name)}`}
      className="block rounded-xl border border-line bg-surface p-3 active:bg-fill"
    >
      <div className="flex items-center justify-between gap-2">
        <p className="flex items-center gap-2 font-medium">
          <span
            className={`h-2 w-2 shrink-0 rounded-full ${def ? LAYER_DOT[def.layer] : "bg-ink-soft"}`}
            aria-hidden
          />
          {def ? t(def.title) : row.doctype}
          {unread ? (
            <span className="rounded-full bg-green px-2 py-0.5 text-xs font-semibold text-white">
              {t("{{n}} new", { n: unread })}
            </span>
          ) : null}
        </p>
        {row.status && !row.validation_status ? (
          <span className="rounded-full bg-fill px-2 py-0.5 text-xs text-ink-soft">
            {t(String(row.status))}
          </span>
        ) : row.validation_status === "Pending" ? (
          <span className="rounded-full bg-fill px-2 py-0.5 text-xs text-ink-soft">
            {t("Pending validation")}
          </span>
        ) : row.validation_status === "Validated" ? (
          <span className="rounded-full bg-green/10 px-2 py-0.5 text-xs text-teal-deep">
            {t("Validated")}
          </span>
        ) : null}
      </div>
      {Boolean(row.video_title || row.question) && (
        <p className="mt-0.5 line-clamp-2 text-sm">{String(row.video_title || row.question)}</p>
      )}
      <p className="text-sm text-ink-soft">
        {row.name}
        {row.date ? ` · ${row.date}` : ""}
        {showFellow && row.fellow ? ` · ${row.fellow}` : ""}
      </p>
    </Link>
  );
}

export function HearingCard({ hearing }: { hearing: Hearing }) {
  const { t } = useTranslation();
  const date = new Date(hearing.next_hearing_date + "T00:00:00");
  return (
    <Link
      to={`/records/${encodeURIComponent(hearing.doctype || "New Client Onboarding")}/${encodeURIComponent(hearing.name)}`}
      className="flex items-center gap-3 rounded-xl border border-line bg-surface p-3 active:bg-fill"
    >
      <div className="flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-xl bg-amber/10 text-amber">
        <span className="text-lg font-bold leading-none tabular-nums">{date.getDate()}</span>
        <span className="text-[10px] uppercase">
          {date.toLocaleString(undefined, { month: "short" })}
        </span>
      </div>
      <div className="min-w-0">
        <p className="truncate font-medium">{hearing.court_name || t("Court not recorded")}</p>
        <p className="truncate text-sm text-ink-soft">
          {hearing.case_number || hearing.name}
          {hearing.case_stage ? ` · ${hearing.case_stage}` : ""}
        </p>
      </div>
    </Link>
  );
}

// One hue per kind of work, and the same hue everywhere it appears — the dot on
// a calendar cell, the dot on a row, the swatch in the legend. Six hues, not
// seven: a video and a question are both "something you owe by a date", so they
// share a colour and are told apart by their label.
export const EVENT_COLOR: Record<EventKind, string> = {
  session: "bg-green",
  counselling: "bg-blue",
  prelitigation: "bg-violet",
  hearing: "bg-amber",
  follow_up: "bg-rose",
  video: "bg-slate",
  question: "bg-slate",
};

export const EVENT_LABEL: Record<EventKind, string> = {
  session: "Awareness session",
  counselling: "Counselling",
  prelitigation: "Pre-litigation",
  hearing: "Hearing",
  follow_up: "Follow-up due",
  video: "Video deadline",
  question: "Question deadline",
};

/** What the colours mean. A colour-coded calendar with no key is a puzzle. */
export function EventLegend() {
  const { t } = useTranslation();
  const kinds = Object.keys(EVENT_LABEL) as EventKind[];
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-2 rounded-xl bg-fill p-3">
      {kinds.map((kind) => (
        <li key={kind} className="flex items-center gap-1.5 text-xs text-ink-soft">
          <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${EVENT_COLOR[kind]}`} aria-hidden />
          {t(EVENT_LABEL[kind])}
        </li>
      ))}
    </ul>
  );
}

export function EventRow({ event, showFellow }: { event: UpcomingEvent; showFellow?: boolean }) {
  const { t } = useTranslation();
  const date = new Date(event.date + "T00:00:00");
  return (
    <Link
      to={`/records/${encodeURIComponent(event.doctype)}/${encodeURIComponent(event.name)}`}
      className="flex items-center gap-3 rounded-xl border border-line bg-surface p-3 active:bg-fill"
    >
      <div className="flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-xl bg-fill">
        <span className="text-lg font-bold leading-none tabular-nums">{date.getDate()}</span>
        <span className="text-[10px] uppercase">
          {date.toLocaleString(undefined, { month: "short" })}
        </span>
      </div>
      <div className="min-w-0 flex-1">
        <p className="truncate font-medium">{event.title}</p>
        <p className="truncate text-sm text-ink-soft">
          {t(EVENT_LABEL[event.kind])}
          {event.detail ? ` · ${event.detail}` : ""}
          {showFellow ? ` · ${event.fellow}` : ""}
        </p>
      </div>
      <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${EVENT_COLOR[event.kind]}`} aria-hidden />
    </Link>
  );
}

/** A row in a validation queue. The number that matters is how long the fellow
    has been waiting — a record sitting for eleven days is the reason this queue
    is the first thing a coordinator sees. */
export function ValidationRow({ row }: { row: RecordRow }) {
  const { t } = useTranslation();
  const def = formByDoctype(row.doctype);
  const waiting = daysSince(row.date);
  return (
    <Link
      to={`/records/${encodeURIComponent(row.doctype)}/${encodeURIComponent(row.name)}`}
      className="flex items-center gap-3 rounded-xl border border-line bg-surface p-3 active:bg-fill"
    >
      <div className="min-w-0 flex-1">
        <p className="truncate font-medium">{def ? t(def.title) : row.doctype}</p>
        <p className="truncate text-sm text-ink-soft">
          {row.fellow}
          {row.date ? ` · ${row.date}` : ""}
        </p>
      </div>
      {waiting !== null && (
        <span
          className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold ${
            waiting > 7 ? "bg-danger-soft text-danger" : "bg-fill text-ink-soft"
          }`}
        >
          {t("{{n}} days waiting", { n: waiting })}
        </span>
      )}
    </Link>
  );
}

function daysSince(date?: string) {
  if (!date) return null;
  const then = Date.parse(date + "T00:00:00");
  if (Number.isNaN(then)) return null;
  return Math.max(0, Math.floor((Date.now() - then) / 86400000));
}

export function Empty({ message }: { message: string }) {
  const { t } = useTranslation();
  return (
    <p className="rounded-xl bg-fill px-4 py-8 text-center text-sm text-ink-soft">
      {t(message)}
    </p>
  );
}

/** Reports left the bottom bar when Calendar and Alerts arrived — six tabs is
    already the most a one-handed phone can carry. It is one tap from every
    dashboard and from Profile instead. */
export function ReportsLink() {
  const { t } = useTranslation();
  return (
    <div className="px-4">
      <Link
        to="/reports"
        className="mt-6 flex min-h-14 items-center justify-between rounded-xl border border-line bg-surface px-4 font-medium active:bg-fill"
      >
        {t("Reports")}
        <span aria-hidden>›</span>
      </Link>
    </div>
  );
}

export function SectionTitle({ children }: { children: string }) {
  const { t } = useTranslation();
  return <h2 className="mb-2 mt-6 text-sm font-semibold text-ink">{t(children)}</h2>;
}
