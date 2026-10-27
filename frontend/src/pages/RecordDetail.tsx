import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { CheckCircle2 } from "lucide-react";
import { getDoc, getList, updateDoc } from "../api";
import { useSession } from "../store";
import { ROLES } from "../types";
import { formByDoctype } from "../forms/defs";
import FollowUp from "../components/FollowUp";
import Comments, { COMMENTABLE } from "../components/Comments";

const HIDDEN = new Set([
  "name", "owner", "creation", "modified", "modified_by", "docstatus", "idx",
  "doctype", "calendar_event",
]);

export default function RecordDetail() {
  const { doctype = "", name = "" } = useParams();
  const { t } = useTranslation();
  const location = useLocation();
  const session = useSession((s) => s.session)!;
  const [doc, setDoc] = useState<any>(null);
  const [error, setError] = useState("");
  const [validating, setValidating] = useState(false);

  const def = formByDoctype(doctype);
  // Must match `permissions.VALIDATOR_ROLES` on the server, which is what
  // actually enforces this — the button is only the polite half.
  const canValidate = [ROLES.manager, ROLES.coordinator, ROLES.it].includes(session.role as any);

  useEffect(() => {
    getDoc(doctype, name).then(setDoc).catch((e) => setError(e.message));
  }, [doctype, name]);

  const validate = async () => {
    setValidating(true);
    try {
      const updated = await updateDoc(doctype, name, { validation_status: "Validated" });
      setDoc(updated);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setValidating(false);
    }
  };

  if (error)
    return (
      <p role="alert" className="m-4 rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger">
        {error}
      </p>
    );
  if (!doc) return <p className="m-4 text-ink-soft">{t("Loading…")}</p>;

  const fields = Object.entries(doc).filter(
    ([k, v]) => !HIDDEN.has(k) && v !== null && v !== "" && typeof v !== "object"
  );

  return (
    <div className="px-4 pb-4 pt-5">
      {(location.state as any)?.saved && (
        <p role="status" className="mb-3 flex items-center gap-2 rounded-lg bg-green/10 px-3 py-2 text-sm text-teal-deep">
          <CheckCircle2 size={18} aria-hidden /> {t("Saved")}
        </p>
      )}
      <h1 className="text-xl font-bold">{def ? t(def.title) : doctype}</h1>
      <p className="text-sm text-ink-soft">{doc.name}</p>
      {/* What this record is actually about, before the boxes that change it. */}
      {(doc.question || doc.video_title || doc.topic) && (
        <p className="mt-2 whitespace-pre-line rounded-xl border border-line bg-surface p-3">
          {doc.question || doc.video_title || doc.topic}
        </p>
      )}

      {def?.followUp && <FollowUp def={def} doc={doc} onSaved={setDoc} />}

      {doctype === "LLP Session" && <Flagged doc={doc} onSaved={setDoc} />}
      {doctype === "Video Documentation" && <Feedback doc={doc} onSaved={setDoc} />}
      {doctype === "Ask Nyaaya Question" && <Thread doc={doc} />}

      <h2 className="mb-2 mt-6 text-sm font-semibold">{t("Everything recorded")}</h2>
      <dl className="divide-y divide-line rounded-xl border border-line bg-surface">
        {fields.map(([k, v]) => (
          <div key={k} className="px-3 py-2.5">
            <dt className="text-xs uppercase tracking-wide text-ink-soft">{label(k)}</dt>
            <dd className="mt-0.5 break-words">
              {typeof v === "string" && v.startsWith("/") ? (
                <a href={v} className="text-green underline" target="_blank" rel="noreferrer">
                  {t("View file")}
                </a>
              ) : typeof v === "string" && v.startsWith("http") ? (
                <a href={v} className="text-green underline" target="_blank" rel="noreferrer">
                  {v}
                </a>
              ) : (
                String(v)
              )}
            </dd>
          </div>
        ))}
      </dl>

      {COMMENTABLE.includes(doctype) && <Comments doctype={doctype} name={name} />}

      {doc.validation_status === "Validated" && doc.validated_by && (
        <p className="mt-4 rounded-xl bg-fill px-3 py-2 text-sm text-ink-soft">
          {t("Validated by {{who}} on {{when}}", {
            who: doc.validated_by,
            when: String(doc.validated_on || "").slice(0, 16),
          })}
        </p>
      )}

      {canValidate && doc.validation_status === "Pending" && (
        <button onClick={validate} disabled={validating} className="mt-4 min-h-12 w-full">
          {validating ? t("Saving…") : t("Mark validated")}
        </button>
      )}
    </div>
  );
}

/** The participants of a session who asked for further help. Each is a Client,
    and saving the row moves that client to the layer chosen — the one place the
    awareness layer hands a person on to the next one. */
function Flagged({ doc, onSaved }: { doc: any; onSaved: (doc: any) => void }) {
  const { t } = useTranslation();
  const [clients, setClients] = useState<any[]>([]);
  const [client, setClient] = useState("");
  const [layer, setLayer] = useState("Counselling");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const rows: any[] = doc.flagged_participants || [];

  useEffect(() => {
    getList("Client", {
      fields: ["name", "client_name"],
      filters: [["state", "=", doc.state]],
      orderBy: "client_name asc",
      limit: 500,
    })
      .then(setClients)
      .catch(() => setClients([]));
  }, [doc.state]);

  const add = async () => {
    if (!client) return;
    setSaving(true);
    setError("");
    try {
      const updated = await updateDoc("LLP Session", doc.name, {
        flagged_participants: [
          ...rows.map((r) => ({ client: r.client, target_layer: r.target_layer })),
          { client, target_layer: layer },
        ],
      });
      onSaved(updated);
      setClient("");
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="mt-4 rounded-xl border border-line bg-surface p-4">
      <h2 className="mb-3 font-semibold">{t("Participants seeking further support")}</h2>
      {rows.length === 0 && (
        <p className="text-sm text-ink-soft">{t("No clients flagged for follow-up")}</p>
      )}
      <ul className="space-y-2">
        {rows.map((row) => (
          <li key={row.name} className="rounded-lg border border-line p-2">
            <Link
              className="font-medium text-green underline"
              to={`/records/Client/${encodeURIComponent(row.client)}`}
            >
              {row.client_name || row.client}
            </Link>
            <p className="text-xs text-ink-soft">
              {t("Moves to")}: {t(row.target_layer)}
            </p>
          </li>
        ))}
      </ul>

      <label htmlFor="flag-client" className="mb-1 mt-4 block text-sm font-medium">
        {t("Flag a participant")}
      </label>
      <select
        id="flag-client"
        className="min-h-12 w-full rounded-lg border border-line bg-surface px-3"
        value={client}
        onChange={(e) => setClient(e.target.value)}
      >
        <option value="">{t("Select…")}</option>
        {clients.map((c) => (
          <option key={c.name} value={c.name}>
            {c.client_name}
          </option>
        ))}
      </select>
      <label htmlFor="flag-layer" className="mb-1 mt-3 block text-sm font-medium">
        {t("Moves to")}
      </label>
      <select
        id="flag-layer"
        className="min-h-12 w-full rounded-lg border border-line bg-surface px-3"
        value={layer}
        onChange={(e) => setLayer(e.target.value)}
      >
        {["Counselling", "Pre-Litigation", "Litigation", "Legal Aid"].map((l) => (
          <option key={l} value={l}>
            {t(l)}
          </option>
        ))}
      </select>
      <p className="mt-1 text-sm text-ink-soft">
        <Link className="text-green underline" to="/new/client">
          {t("Not in the list? Add the client first.")}
        </Link>
      </p>
      {error && (
        <p role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      )}
      <button type="button" onClick={add} disabled={saving || !client} className="mt-3">
        {saving ? t("Saving…") : t("Flag this participant")}
      </button>
    </section>
  );
}

/** Editor and programme manager notes on a video, oldest first — a fellow has to
    see what was asked for before they re-upload. */
function Feedback({ doc, onSaved }: { doc: any; onSaved: (doc: any) => void }) {
  const { t } = useTranslation();
  const [comment, setComment] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const rows: any[] = doc.feedback || [];

  const add = async () => {
    if (!comment.trim()) return;
    setSaving(true);
    setError("");
    try {
      // The whole child table goes back, which is how Frappe's REST API takes an
      // added row. The server stamps who wrote it and when.
      const updated = await updateDoc("Video Documentation", doc.name, {
        feedback: [...rows, { comment }],
      });
      onSaved(updated);
      setComment("");
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="mt-4 rounded-xl border border-line bg-surface p-4">
      <h2 className="mb-3 font-semibold">{t("Feedback")}</h2>
      {rows.length === 0 && <p className="text-sm text-ink-soft">{t("No feedback yet.")}</p>}
      <ul className="space-y-3">
        {rows.map((row) => (
          <li key={row.name} className="border-l-2 border-line pl-3">
            <p className="break-words">{row.comment}</p>
            <p className="text-xs text-ink-soft">
              {row.reviewer}
              {row.given_on ? ` · ${String(row.given_on).slice(0, 10)}` : ""}
            </p>
          </li>
        ))}
      </ul>
      <label htmlFor="video-feedback" className="mb-1 mt-4 block text-sm font-medium">
        {t("Add feedback")}
      </label>
      <textarea
        id="video-feedback"
        className="min-h-20 w-full"
        value={comment}
        onChange={(e) => setComment(e.target.value)}
      />
      {error && (
        <p role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      )}
      <button type="button" onClick={add} disabled={saving || !comment.trim()} className="mt-2">
        {saving ? t("Saving…") : t("Add feedback")}
      </button>
    </section>
  );
}

/** Follow-up questions hang off the master question, so the whole exchange with
    one person stays readable in one place. */
function Thread({ doc }: { doc: any }) {
  const { t } = useTranslation();
  const [children, setChildren] = useState<any[] | null>(null);

  useEffect(() => {
    getList("Ask Nyaaya Question", {
      fields: ["name", "question", "status"],
      filters: [["parent_question", "=", doc.name]],
      orderBy: "creation asc",
    })
      .then(setChildren)
      .catch(() => setChildren([]));
  }, [doc.name]);

  return (
    <section className="mt-4 rounded-xl border border-line bg-surface p-4">
      <h2 className="mb-2 font-semibold">{t("Thread")}</h2>
      {doc.parent_question && (
        <p className="mb-2 text-sm">
          {t("Follows on from")}{" "}
          <Link
            className="text-green underline"
            to={`/records/Ask%20Nyaaya%20Question/${encodeURIComponent(doc.parent_question)}`}
          >
            {doc.parent_question}
          </Link>
        </p>
      )}
      {children?.length === 0 && <p className="text-sm text-ink-soft">{t("No follow-up questions yet.")}</p>}
      <ul className="space-y-2">
        {children?.map((c) => (
          <li key={c.name}>
            <Link
              className="block rounded-lg border border-line p-2"
              to={`/records/Ask%20Nyaaya%20Question/${encodeURIComponent(c.name)}`}
            >
              <span className="block break-words">{c.question}</span>
              <span className="text-xs text-ink-soft">{t(c.status)}</span>
            </Link>
          </li>
        ))}
      </ul>
      <Link
        to={`/new/question?parent=${encodeURIComponent(doc.name)}`}
        className="button mt-3 inline-flex"
      >
        {t("Add a follow-up question")}
      </Link>
    </section>
  );
}

function label(fieldname: string) {
  return fieldname.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}
