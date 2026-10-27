import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { call } from "../api";

export interface Comment {
  name: string;
  author: string;
  author_name: string;
  comment_text: string;
  posted_at: string;
  parent_comment: string | null;
}

/** The validation thread on a record. A coordinator asks, the fellow answers,
    both in the same place as the record itself — which is the whole point: a
    question about a session that lives in someone's WhatsApp is lost. */
// Must match `permissions.COMMENTABLE`. A comment on anything else would post
// but never reach a list badge or the Alerts tab, which is worse than no box.
export const COMMENTABLE = [
  "LLP Session",
  "Client Counselling",
  "New Client Onboarding",
  "Pre Litigation Support",
  "Client",
  "Video Documentation",
  "Ask Nyaaya Question",
];

export default function Comments({ doctype, name }: { doctype: string; name: string }) {
  const { t } = useTranslation();
  const [thread, setThread] = useState<Comment[] | null>(null);
  const [replyTo, setReplyTo] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // Opening the record is what marks the thread read, so this call is also the
  // read receipt — hence it runs once per record opened, not on every render.
  useEffect(() => {
    setThread(null);
    call<Comment[]>("fellowship_tool.nyaaya_fellowship.pwa.get_comments", {
      parent_doctype: doctype,
      parent_name: name,
    })
      .then(setThread)
      .catch((e) => setError(e.message));
  }, [doctype, name]);

  const post = async () => {
    if (!text.trim()) return;
    setSaving(true);
    setError("");
    try {
      const posted = await call<Comment>("fellowship_tool.nyaaya_fellowship.pwa.add_comment", {
        parent_doctype: doctype,
        parent_name: name,
        comment_text: text,
        parent_comment: replyTo,
      });
      setThread((t) => [...(t || []), posted]);
      setText("");
      setReplyTo(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const roots = (thread || []).filter((c) => !c.parent_comment);
  const repliesTo = (parent: string) => (thread || []).filter((c) => c.parent_comment === parent);

  return (
    <section className="mt-4 rounded-xl border border-line bg-surface p-4">
      <h2 className="mb-3 font-semibold">{t("Comments")}</h2>

      {thread === null && !error && <p className="text-sm text-ink-soft">{t("Loading…")}</p>}
      {thread?.length === 0 && <p className="text-sm text-ink-soft">{t("No comments yet")}</p>}

      <ul className="space-y-3">
        {roots.map((c) => (
          <li key={c.name}>
            <CommentBody comment={c} onReply={() => setReplyTo(c.name)} />
            <ul className="mt-2 space-y-2 border-l-2 border-line pl-3">
              {repliesTo(c.name).map((r) => (
                <li key={r.name}>
                  <CommentBody comment={r} />
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>

      <label htmlFor="comment-text" className="mb-1 mt-4 block text-sm font-medium">
        {replyTo ? t("Your reply") : t("Add a comment")}
      </label>
      <textarea
        id="comment-text"
        className="min-h-20 w-full"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      {replyTo && (
        <button type="button" className="mt-1 text-sm text-green underline" onClick={() => setReplyTo(null)}>
          {t("Cancel reply")}
        </button>
      )}
      {error && (
        <p role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      )}
      <button type="button" onClick={post} disabled={saving || !text.trim()} className="mt-2">
        {saving ? t("Saving…") : t("Post")}
      </button>
    </section>
  );
}

function CommentBody({ comment, onReply }: { comment: Comment; onReply?: () => void }) {
  const { t } = useTranslation();
  return (
    <div>
      <p className="whitespace-pre-line break-words">{comment.comment_text}</p>
      <p className="text-xs text-ink-soft">
        {comment.author_name || comment.author} · {String(comment.posted_at).slice(0, 16)}
        {onReply && (
          <>
            {" · "}
            <button type="button" className="text-green underline" onClick={onReply}>
              {t("Reply")}
            </button>
          </>
        )}
      </p>
    </div>
  );
}
