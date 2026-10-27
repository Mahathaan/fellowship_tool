import { useParams, useSearchParams, Navigate } from "react-router-dom";
import { formBySlug } from "../forms/defs";
import StepForm from "../components/StepForm";

export default function FormPage() {
  const { doctype = "" } = useParams();
  const [params] = useSearchParams();
  const def = formBySlug(doctype);
  if (!def) return <Navigate to="/new" replace />;

  // A follow-up question arrives with its master question in the URL, so the
  // thread is joined up before the fellow types a word.
  const parent = params.get("parent");
  return (
    <StepForm
      key={`${def.slug}-${parent || ""}`}
      def={def}
      initial={parent ? { parent_question: parent } : undefined}
    />
  );
}
