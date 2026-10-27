import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Greeting, type HomeProps } from "../Home";
import { Stat, RecordCard, HearingCard, ValidationRow, Empty, SectionTitle } from "../../components/widgets";

export default function ManagerHome({ data, session }: HomeProps) {
  const { t } = useTranslation();
  return (
    <div className="px-4 pb-4">
      <Greeting
        name={session.full_name}
        subtitle={t("State Manager") + (session.state ? ` · ${session.state}` : "")}
      />

      <div className="mt-4 grid grid-cols-2 gap-2">
        <Stat label="Sessions held" value={data.stats.sessions_this_month} />
        <Stat label="People reached" value={data.stats.attendees_this_month} />
        <Stat label="Counsellings" value={data.stats.counsellings_this_month} />
        <Stat label="Open cases" value={data.stats.cases_open} />
        <Stat label="Pre-litigation open" value={data.stats.prelitigation_open} />
        <Stat label="Hearings this week" value={data.stats.hearings_this_week} />
      </div>

      <Link
        to="/reports?report=systemic_issues"
        className="mt-4 flex min-h-16 items-center justify-between rounded-xl border border-line bg-surface px-4"
      >
        <span>
          <span className="block font-medium">{t("Systemic issues log")}</span>
          <span className="block text-xs text-ink-soft">
            {t("What fellows keep running into. Filter by state and month.")}
          </span>
        </span>
        <span aria-hidden>›</span>
      </Link>

      <SectionTitle>Validation queue</SectionTitle>
      {!data.pending_validations?.length ? (
        <Empty message="Nothing waiting on validation." />
      ) : (
        <div className="space-y-2">
          {data.pending_validations.map((r) => (
            <ValidationRow key={`${r.doctype}-${r.name}`} row={r} />
          ))}
        </div>
      )}

      {data.upcoming_hearings.length > 0 && (
        <>
          <SectionTitle>Upcoming hearings</SectionTitle>
          <div className="space-y-2">
            {data.upcoming_hearings.slice(0, 5).map((h) => (
              <HearingCard key={h.name} hearing={h} />
            ))}
          </div>
        </>
      )}

      <SectionTitle>Recent work in your state</SectionTitle>
      {data.recent.length === 0 ? (
        <Empty message="No records in your state yet." />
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
