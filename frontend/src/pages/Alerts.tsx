import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { get } from "../api";
import { EventRow, ValidationRow, Empty, SectionTitle, Title } from "../components/widgets";
import { formByDoctype } from "../forms/defs";
import type { RecordRow, UpcomingEvent } from "../types";

export interface CommentAlert {
  name: string;
  parent_doctype: string;
  parent_name: string;
  author: string;
  author_name: string;
  comment_text: string;
  posted_at: string;
}

export interface Alerts {
  comments: CommentAlert[];
  validations: RecordRow[];
  hearings: UpcomingEvent[];
  count: number;
}

export default function AlertsPage() {
  const { t } = useTranslation();
  const [data, setData] = useState<Alerts | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    get<Alerts>("fellowship_tool.nyaaya_fellowship.pwa.alerts")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error)
    return (
      <p role="alert" className="m-4 rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
        {error}
      </p>
    );
  if (!data) return <p className="m-4 text-ink-soft">{t("Loading…")}</p>;

  return (
    <div className="px-4 pb-4 pt-5">
      <Title>Alerts</Title>

      <SectionTitle>Unread comments</SectionTitle>
      {data.comments.length === 0 ? (
        <Empty message="No unread comments" />
      ) : (
        <div className="space-y-2">
          {data.comments.map((c) => (
            <Link
              key={c.name}
              to={`/records/${encodeURIComponent(c.parent_doctype)}/${encodeURIComponent(c.parent_name)}`}
              className="block rounded-lg border border-line bg-surface p-3"
            >
              <p className="line-clamp-2">{c.comment_text}</p>
              <p className="mt-0.5 text-sm text-ink-soft">
                {c.author_name || c.author} ·{" "}
                {t(formByDoctype(c.parent_doctype)?.title || c.parent_doctype)} · {c.parent_name}
              </p>
            </Link>
          ))}
        </div>
      )}

      {data.validations.length > 0 && (
        <>
          <SectionTitle>Waiting on you</SectionTitle>
          <div className="space-y-2">
            {data.validations.map((r) => (
              <ValidationRow key={`${r.doctype}-${r.name}`} row={r} />
            ))}
          </div>
        </>
      )}

      <SectionTitle>Hearings in the next day</SectionTitle>
      {data.hearings.length === 0 ? (
        <Empty message="No hearings tomorrow" />
      ) : (
        <div className="space-y-2">
          {data.hearings.map((h) => (
            <EventRow key={h.name} event={h} showFellow />
          ))}
        </div>
      )}
    </div>
  );
}
