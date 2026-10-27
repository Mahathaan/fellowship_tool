import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Title } from "../components/widgets";
import { Megaphone, MessageCircle, HandHelping, Gavel, Video, HelpCircle, UserPlus, CalendarPlus, ChevronRight } from "lucide-react";
import { CASE_FORMS, WORK_FORMS, PERSON_FORMS, PLAN_SESSION, type FormDef } from "../forms/defs";

export const FORM_ICONS = {
  client: UserPlus,
  "plan-session": CalendarPlus,
  awareness: Megaphone,
  counselling: MessageCircle,
  prelitigation: HandHelping,
  onboarding: Gavel,
  video: Video,
  question: HelpCircle,
};

const LAYER_BG = ["bg-teal-deep", "bg-layer-1", "bg-layer-2", "bg-layer-3", "bg-layer-4"];

export default function NewRecord() {
  const { t } = useTranslation();
  return (
    <div className="px-4 pb-4 pt-5">
      <Title>Record new work</Title>

      <h2 className="mb-2 mt-5 text-sm font-semibold">{t("The people you work with")}</h2>
      <p className="mb-2 text-sm text-ink-soft">
        {t("Add the person once. Every session, counselling and case links back to them.")}
      </p>
      <div className="space-y-2">
        {PERSON_FORMS.map((f) => (
          <FormLink key={f.slug} form={f} caption={t("A person you are helping")} />
        ))}
      </div>

      <h2 className="mb-2 mt-6 text-sm font-semibold">{t("A person's case")}</h2>
      <p className="mb-2 text-sm text-ink-soft">{t("Awareness, counselling, pre-litigation, litigation.")}</p>
      <div className="space-y-2">
        {CASE_FORMS.map((f) => (
          <FormLink key={f.slug} form={f} caption={t("Layer {{n}}", { n: f.layer })} />
        ))}
      </div>

      <h2 className="mb-2 mt-6 text-sm font-semibold">{t("Before it happens")}</h2>
      <div className="space-y-2">
        <FormLink form={PLAN_SESSION} caption={t("Put it on the calendar now, report it after")} />
      </div>

      <h2 className="mb-2 mt-6 text-sm font-semibold">{t("Your other work")}</h2>
      <div className="space-y-2">
        {WORK_FORMS.map((f) => (
          <FormLink
            key={f.slug}
            form={f}
            caption={f.slug === "video" ? t("Four a month") : t("Assigned by a programme manager")}
          />
        ))}
      </div>
    </div>
  );
}

function FormLink({ form, caption }: { form: FormDef; caption: string }) {
  const { t } = useTranslation();
  const Icon = FORM_ICONS[form.slug as keyof typeof FORM_ICONS];
  return (
    <Link
      to={`/new/${form.slug}`}
      className="flex min-h-16 items-center gap-3 rounded-xl border border-line bg-surface px-3"
    >
      <span
        className={`flex h-10 w-10 items-center justify-center rounded-lg text-white ${LAYER_BG[form.layer]}`}
      >
        <Icon size={20} aria-hidden />
      </span>
      <span className="flex-1">
        <span className="block font-medium">{t(form.title)}</span>
        <span className="block text-xs text-ink-soft">{caption}</span>
      </span>
      <ChevronRight size={18} className="text-ink-soft" aria-hidden />
    </Link>
  );
}
