/**
 * Awareness (Layer 1) session capture — screens A1 to A4.
 *
 * Every field here is a real field on the LLP Session DocType; the select
 * values and the partner list come from the server so nothing can drift from
 * the schema. Submits straight to the REST resource endpoint, so a saved
 * session shows up in the Awareness dashboard immediately.
 *
 * Not offline-capable yet. A lost connection on the last step reports the
 * failure and keeps the filled form on screen, rather than pretending to save.
 */

import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

// Frappe's web bundle provides the translation function; fall back when it has
// not loaded so a missing translation never blanks the screen.
const __ = window.__ || ((text) => text);

const STEPS = [
	{
		title: "Session",
		fields: [
			{ name: "fellow", label: "Fellow", type: "static" },
			{ name: "session_date", label: "Date of session", type: "date", required: true },
			{ name: "venue", label: "Venue", type: "text", required: true },
			{ name: "number_of_attendees", label: "Number of attendees", type: "number", required: true },
			{
				name: "topic",
				label: "Topic of awareness session or discussion",
				type: "textarea",
				required: true,
			},
			{ name: "partner_organisation", label: "Partner organisation", type: "text" },
			{ name: "point_of_contact", label: "Point of contact", type: "text", help: "Name and number." },
		],
	},
	{
		title: "Engagement",
		fields: [
			{ name: "kind_of_engagement", label: "Kind of engagement", type: "select", required: true },
			{
				name: "kind_of_engagement_other",
				label: "Kind of engagement, if other",
				type: "text",
				dependsOn: "kind_of_engagement",
				equals: "Other",
				required: true,
			},
			{ name: "participants_profile", label: "Profile of participants", type: "select", required: true },
			{
				name: "participants_profile_other",
				label: "Profile of participants, if other",
				type: "text",
				dependsOn: "participants_profile",
				equals: "Other",
				required: true,
			},
		],
	},
	{
		title: "Outcome",
		fields: [
			{
				name: "participant_learnings",
				label: "Participant learnings",
				type: "textarea",
				help: "What participants learned, asked or expressed.",
			},
			{ name: "follow_up_required", label: "Is follow-up required?", type: "segmented" },
			{
				name: "follow_up_steps",
				label: "Follow-up steps",
				type: "select",
				dependsOn: "follow_up_required",
				equals: "Yes",
			},
			{ name: "challenges_learnings", label: "Challenges and learnings", type: "textarea" },
			{ name: "systemic_issues", label: "Systemic issues identified", type: "textarea" },
		],
	},
	{
		title: "Documentation",
		fields: [
			{
				name: "photos",
				label: "Photos",
				type: "file",
				accept: "image/*",
				capture: "environment",
				help: "Taken at the session. Stored privately.",
			},
			{ name: "feedback_videos", label: "Feedback videos", type: "file", accept: "video/*" },
			{
				name: "attendance_sheet",
				label: "Attendance sheet",
				type: "file",
				accept: "image/*,application/pdf",
			},
		],
	},
];

function App() {
	const [options, setOptions] = useState(null);
	const [loadError, setLoadError] = useState("");
	const [step, setStep] = useState(0);
	const [values, setValues] = useState({ session_date: today() });
	const [files, setFiles] = useState({});
	const [errors, setErrors] = useState({});
	const [saving, setSaving] = useState(false);
	const [saved, setSaved] = useState(null);

	useEffect(() => {
		request("/api/method/fellowship_tool.nyaaya_fellowship.api.awareness_form_options")
			.then(({ message }) => {
				setOptions(message);
				setValues((v) => ({ ...v, fellow: message.fellow, state: message.state }));
			})
			.catch((e) => setLoadError(e.message));
	}, []);

	if (loadError) return <Notice title={__("Could not load the form")} body={loadError} />;
	if (!options) return <Notice title={__("Loading…")} />;
	if (saved)
		return (
			<Notice
				title={__("Session saved")}
				body={`${saved} ${__("is now on the Awareness dashboard.")}`}
				action={
					<button className="awr-button" onClick={() => window.location.reload()}>
						{__("Record another session")}
					</button>
				}
			/>
		);

	const current = STEPS[step];
	const isLast = step === STEPS.length - 1;

	function setValue(name, value) {
		setValues((v) => ({ ...v, [name]: value }));
		setErrors((e) => ({ ...e, [name]: "" }));
	}

	function next() {
		const missing = {};
		for (const field of visibleFields(current, values)) {
			if (field.required && isBlank(values[field.name]))
				missing[field.name] = __("This is needed before you continue.");
		}
		setErrors(missing);
		if (Object.keys(missing).length) return;
		if (isLast) save();
		else setStep(step + 1);
	}

	async function save() {
		setSaving(true);
		try {
			const uploaded = {};
			for (const [name, file] of Object.entries(files)) uploaded[name] = await uploadPrivateFile(file);
			const { data } = await request("/api/resource/LLP Session", {
				method: "POST",
				body: JSON.stringify(payload(values, uploaded)),
			});
			setSaved(data.name);
		} catch (e) {
			setErrors({ _form: e.message });
		} finally {
			setSaving(false);
		}
	}

	return (
		<div className="awr">
			<header className="awr-head">
				<Progress step={step} />
				<h1 className="awr-title">{__(current.title)}</h1>
				<p className="awr-step-count">
					{__("Step")} {step + 1} {__("of")} {STEPS.length}
				</p>
			</header>

			<main className="awr-body">
				{visibleFields(current, values).map((field) => (
					<Field
						key={field.name}
						field={field}
						value={values[field.name]}
						options={options}
						error={errors[field.name]}
						onChange={setValue}
						onFile={(file) => setFiles((f) => ({ ...f, [field.name]: file }))}
					/>
				))}
				{errors._form && <p className="awr-form-error">{errors._form}</p>}
			</main>

			<footer className="awr-foot">
				{step > 0 && (
					<button className="awr-button awr-button-quiet" onClick={() => setStep(step - 1)}>
						{__("Back")}
					</button>
				)}
				<button className="awr-button" onClick={next} disabled={saving}>
					{saving ? __("Saving…") : isLast ? __("Save session") : __("Next")}
				</button>
			</footer>
		</div>
	);
}

/** The Nyaaya arch, cut down to four dots: deep teal rising to cyan. */
function Progress({ step }) {
	return (
		<ol className="awr-progress" aria-label={__("Progress")}>
			{STEPS.map((s, i) => (
				<li
					key={s.title}
					className={`awr-dot ${i < step ? "is-done" : ""} ${i === step ? "is-now" : ""}`}
					aria-current={i === step ? "step" : undefined}
				>
					<span className="awr-visually-hidden">{__(s.title)}</span>
				</li>
			))}
		</ol>
	);
}

function Field({ field, value, options, error, onChange, onFile }) {
	const id = `awr-${field.name}`;
	const set = (v) => onChange(field.name, v);
	// A segment group and a read-only line have no focusable control to point a
	// label at, so they are labelled by association instead.
	const labelled = field.type !== "segmented" && field.type !== "static";

	if (field.type === "check")
		return (
			<label className="awr-check" htmlFor={id}>
				<input
					id={id}
					type="checkbox"
					checked={Boolean(value)}
					onChange={(e) => set(e.target.checked ? 1 : 0)}
				/>
				<span>{__(field.label)}</span>
			</label>
		);

	return (
		<div className="awr-field">
			<label className="awr-label" id={`${id}-label`} htmlFor={labelled ? id : undefined}>
				{__(field.label)}
				{field.required && <span className="awr-required" aria-hidden="true"> *</span>}
			</label>
			{field.help && <p className="awr-help">{__(field.help)}</p>}
			<Control field={field} id={id} value={value} options={options} set={set} onFile={onFile} />
			{error && <p className="awr-error">{error}</p>}
		</div>
	);
}

function Control({ field, id, value, options, set, onFile }) {
	switch (field.type) {
		case "static":
			return <p className="awr-static">{options.fellow_name || value}</p>;

		case "textarea":
			return (
				<textarea
					id={id}
					className="awr-input"
					rows={field.rows || 4}
					value={value || ""}
					onChange={(e) => set(e.target.value)}
				/>
			);

		case "select":
			return (
				<select id={id} className="awr-input" value={value || ""} onChange={(e) => set(e.target.value)}>
					<option value="">{__("Choose one")}</option>
					{options[field.name].map((o) => (
						<option key={o} value={o}>
							{__(o)}
						</option>
					))}
				</select>
			);

		case "segmented":
			return (
				<div className="awr-segmented" role="group" aria-labelledby={`${id}-label`}>
					{options[field.name].map((o) => (
						<button
							key={o}
							type="button"
							className={`awr-segment ${value === o ? "is-on" : ""}`}
							aria-pressed={value === o}
							onClick={() => set(o)}
						>
							{__(o)}
						</button>
					))}
				</div>
			);

		case "file":
			return (
				<input
					id={id}
					className="awr-input awr-file"
					type="file"
					accept={field.accept}
					capture={field.capture}
					onChange={(e) => onFile(e.target.files[0] || null)}
				/>
			);

		case "number":
			return (
				<input
					id={id}
					className="awr-input"
					type="number"
					min="0"
					inputMode="numeric"
					value={value ?? ""}
					onChange={(e) => set(e.target.value)}
				/>
			);

		default:
			return (
				<input
					id={id}
					className="awr-input"
					type={field.type}
					value={value || ""}
					onChange={(e) => set(e.target.value)}
				/>
			);
	}
}

function Notice({ title, body, action }) {
	return (
		<div className="awr awr-notice">
			<h1 className="awr-title">{title}</h1>
			{body && <p className="awr-notice-body">{body}</p>}
			{action}
		</div>
	);
}

// ---------- helpers ----------

// Mirrors depends_on on the DocType: a hidden field is never asked for, and the
// _other fields are required only once "Other" is the answer.
function isVisible(field, values) {
	if (!field.dependsOn) return true;
	return field.equals ? values[field.dependsOn] === field.equals : Boolean(values[field.dependsOn]);
}

function visibleFields(step, values) {
	return step.fields.filter((f) => isVisible(f, values));
}

function isBlank(value) {
	return value === undefined || value === null || value === "";
}

function payload(values, uploaded) {
	const doc = { ...values, ...uploaded };
	// An answer typed under "Other" and then changed away must not ride along.
	for (const field of STEPS.flatMap((s) => s.fields)) if (!isVisible(field, values)) delete doc[field.name];
	if (doc.number_of_attendees) doc.number_of_attendees = Number(doc.number_of_attendees);
	for (const key of Object.keys(doc)) if (isBlank(doc[key])) delete doc[key];
	return doc;
}

function today() {
	const now = new Date();
	now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
	return now.toISOString().slice(0, 10);
}

async function request(url, options = {}) {
	const response = await fetch(url, {
		credentials: "same-origin",
		...options,
		headers: {
			"Content-Type": "application/json",
			"X-Frappe-CSRF-Token": window.frappe?.csrf_token,
			...options.headers,
		},
	});
	const body = await response.json().catch(() => ({}));
	if (!response.ok) throw new Error(serverMessage(body) || response.statusText);
	return body;
}

/** GIS photos locate vulnerable people, so they are never public files. */
async function uploadPrivateFile(file) {
	const form = new FormData();
	form.append("file", file, file.name);
	form.append("is_private", "1");
	const response = await fetch("/api/method/upload_file", {
		method: "POST",
		credentials: "same-origin",
		headers: { "X-Frappe-CSRF-Token": window.frappe?.csrf_token },
		body: form,
	});
	const body = await response.json().catch(() => ({}));
	if (!response.ok) throw new Error(serverMessage(body) || __("The file did not upload."));
	return body.message.file_url;
}

function serverMessage(body) {
	try {
		return JSON.parse(body._server_messages || "[]").map((m) => JSON.parse(m).message).join(" ");
	} catch {
		return body.exception || "";
	}
}

createRoot(document.getElementById("awareness-root")).render(<App />);
