import { useTranslation } from "react-i18next";
import { Greeting, type HomeProps } from "../Home";
import { Stat, BarChart, RecordCard, Empty, SectionTitle } from "../../components/widgets";

export default function CentralHome({ data, session }: HomeProps) {
  const { t } = useTranslation();
  const byState = data.by_state || [];
  return (
    <div className="px-4 pb-4">
      <Greeting name={session.full_name} subtitle={t("Central Team · National overview")} />

      <div className="mt-4 grid grid-cols-2 gap-2">
        <Stat label="Sessions held" value={data.stats.sessions_this_month} />
        <Stat label="People reached" value={data.stats.attendees_this_month} />
        <Stat label="Counsellings" value={data.stats.counsellings_this_month} />
        <Stat label="Open cases" value={data.stats.cases_open} />
        <Stat label="Pre-litigation open" value={data.stats.prelitigation_open} />
        <Stat label="Hearings this week" value={data.stats.hearings_this_week} />
      </div>

      <div className="mt-4 space-y-4">
        <BarChart
          title="Sessions by state"
          data={byState.map((s) => ({ label: s.state, value: s.sessions }))}
        />
        <BarChart
          title="People reached by state"
          data={byState.map((s) => ({ label: s.state, value: s.attendees || 0 }))}
        />
      </div>

      <SectionTitle>Latest across states</SectionTitle>
      {data.recent.length === 0 ? (
        <Empty message="No records yet." />
      ) : (
        <div className="space-y-2">
          {data.recent.map((r) => (
            <RecordCard key={`${r.doctype}-${r.name}`} row={r} showFellow />
          ))}
        </div>
      )}
    </div>
  );
}
