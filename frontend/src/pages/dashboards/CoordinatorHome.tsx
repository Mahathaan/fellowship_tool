import { useTranslation } from "react-i18next";
import { Greeting, type HomeProps } from "../Home";
import { Stat, RecordCard, EventRow, ValidationRow, Empty, SectionTitle } from "../../components/widgets";

export default function CoordinatorHome({ data, session }: HomeProps) {
  const { t } = useTranslation();

  // Group the week by date so it reads at a glance.
  const byDate = new Map<string, typeof data.upcoming>();
  for (const e of data.upcoming) {
    const list = byDate.get(e.date) || [];
    list.push(e);
    byDate.set(e.date, list);
  }

  return (
    <div className="px-4 pb-4">
      <Greeting name={session.full_name} subtitle={t("Coordinator")} />

      <div className="mt-4 grid grid-cols-2 gap-2">
        <Stat label="Hearings this week" value={data.stats.hearings_this_week} />
        <Stat label="Pending validations" value={data.pending_validations?.length ?? 0} />
        <Stat label="Sessions held" value={data.stats.sessions_this_month} />
        <Stat label="Open cases" value={data.stats.cases_open} />
      </div>

      <SectionTitle>Waiting on you</SectionTitle>
      {!data.pending_validations?.length ? (
        <Empty message="Nothing waiting on validation." />
      ) : (
        <div className="space-y-2">
          {data.pending_validations.map((r) => (
            <ValidationRow key={`${r.doctype}-${r.name}`} row={r} />
          ))}
        </div>
      )}

      <SectionTitle>Your fellows' week</SectionTitle>
      {data.upcoming.length === 0 ? (
        <Empty message="No sessions or hearings for your fellows this week." />
      ) : (
        [...byDate.entries()].map(([date, list]) => (
          <div key={date} className="mb-3">
            <p className="mb-1.5 text-xs font-semibold uppercase text-ink-soft">{date}</p>
            <div className="space-y-2">
              {list.map((e) => (
                <EventRow key={`${e.kind}-${e.name}`} event={e} showFellow />
              ))}
            </div>
          </div>
        ))
      )}

      <SectionTitle>Recent work by your fellows</SectionTitle>
      {data.recent.length === 0 ? (
        <Empty message="No records from your fellows yet." />
      ) : (
        <div className="space-y-2">
          {data.recent.slice(0, 5).map((r) => (
            <RecordCard key={`${r.doctype}-${r.name}`} row={r} showFellow />
          ))}
        </div>
      )}
    </div>
  );
}
