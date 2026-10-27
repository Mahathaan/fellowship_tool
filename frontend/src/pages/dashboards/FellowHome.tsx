import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { FORMS, PLAN_SESSION } from "../../forms/defs";
import { FORM_ICONS } from "../NewRecord";
import { Greeting, type HomeProps } from "../Home";
import { Stat, RecordCard, EventRow, HearingCard, Empty, SectionTitle } from "../../components/widgets";
import type { VideoDue, OpenQuestion } from "../../types";

export default function FellowHome({ data, session }: HomeProps) {
  const { t } = useTranslation();
  return (
    <div className="pb-4">
      <Greeting name={session.full_name} subtitle={t("Samvidhaan Fellow") + (session.state ? ` · ${session.state}` : "")} />

      <div className="px-4">
        <SectionTitle>Record new work</SectionTitle>
        <div className="grid grid-cols-2 gap-2">
          {[PLAN_SESSION, ...FORMS].map((f) => {
            const Icon = FORM_ICONS[f.slug as keyof typeof FORM_ICONS];
            return (
              <Link
                key={f.slug}
                to={`/new/${f.slug}`}
                className="flex min-h-20 flex-col justify-between rounded-xl border border-line bg-surface p-3"
              >
                <Icon size={22} className="text-green" aria-hidden />
                <span className="text-sm font-medium">{t(f.title)}</span>
              </Link>
            );
          })}
        </div>

        <SectionTitle>This month</SectionTitle>
        <div className="grid grid-cols-2 gap-2">
          <Stat label="Sessions held" value={data.stats.sessions_this_month} />
          <Stat label="People reached" value={data.stats.attendees_this_month} />
          <Stat label="Counsellings" value={data.stats.counsellings_this_month} />
          <Stat label="Hearings this week" value={data.stats.hearings_this_week} />
          <Stat label="Videos due" value={data.stats.videos_this_month} />
          <Stat label="Questions to answer" value={data.stats.questions_to_answer} />
        </div>

        {data.questions_open?.length > 0 && (
          <>
            <SectionTitle>Questions waiting on you</SectionTitle>
            <div className="space-y-2">
              {data.questions_open.slice(0, 3).map((q) => (
                <QuestionCard key={q.name} question={q} />
              ))}
            </div>
          </>
        )}

        {data.videos_due?.length > 0 && (
          <>
            <SectionTitle>Videos you owe</SectionTitle>
            <div className="space-y-2">
              {data.videos_due.slice(0, 3).map((v) => (
                <VideoCard key={v.name} video={v} />
              ))}
            </div>
          </>
        )}

        <SectionTitle>Upcoming</SectionTitle>
        {data.upcoming.length === 0 ? (
          <Empty message="Nothing in the next seven days." />
        ) : (
          <div className="space-y-2">
            {data.upcoming.map((e) => (
              <EventRow key={`${e.kind}-${e.name}`} event={e} />
            ))}
          </div>
        )}

        {/* Upcoming is the next seven days. A hearing three weeks out still has to
            be somewhere a fellow can see it, so the hearings list stays. */}
        {data.upcoming_hearings.length > 0 && (
          <>
            <SectionTitle>Hearings ahead</SectionTitle>
            <div className="space-y-2">
              {data.upcoming_hearings.slice(0, 5).map((h) => (
                <HearingCard key={h.name} hearing={h} />
              ))}
            </div>
          </>
        )}

        <SectionTitle>Recent work</SectionTitle>
        {data.recent.length === 0 ? (
          <Empty message="Nothing recorded yet. Start with an awareness session." />
        ) : (
          <div className="space-y-2">
            {data.recent.slice(0, 5).map((r) => (
              <RecordCard key={`${r.doctype}-${r.name}`} row={r} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function QuestionCard({ question }: { question: OpenQuestion }) {
  const { t } = useTranslation();
  return (
    <Link
      to={`/records/Ask%20Nyaaya%20Question/${encodeURIComponent(question.name)}`}
      className="block rounded-lg border border-line bg-surface p-3"
    >
      <p className="line-clamp-2">{question.question}</p>
      <p className="mt-0.5 text-sm text-ink-soft">
        {t(question.status)}
        {question.due_date ? ` · ${t("by")} ${question.due_date}` : ""}
        {question.tags ? ` · ${question.tags}` : ""}
      </p>
    </Link>
  );
}

function VideoCard({ video }: { video: VideoDue }) {
  const { t } = useTranslation();
  const late = video.deadline < new Date().toISOString().slice(0, 10);
  return (
    <Link
      to={`/records/Video%20Documentation/${encodeURIComponent(video.name)}`}
      className="block rounded-lg border border-line bg-surface p-3"
    >
      <p className="font-medium">{video.video_title}</p>
      <p className={`mt-0.5 text-sm ${late ? "text-danger" : "text-ink-soft"}`}>
        {t(video.status)} · {late ? t("was due") : t("due")} {video.deadline}
      </p>
    </Link>
  );
}
