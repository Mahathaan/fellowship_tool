// Declarative mirrors of the four DocTypes. Field names, options and required
// flags must stay identical to the DocType JSONs — the server validates too,
// but a drift here means a form that cannot save.

export type FieldType = "data" | "int" | "date" | "datetime" | "select" | "text" | "attach" | "link" | "check";

export interface FieldDef {
  name: string;
  label: string;
  type: FieldType;
  required?: boolean;
  options?: string[];
  dependsOn?: { field: string; value: string };
  fellowField?: boolean; // defaults to session user; read-only for Fellow role
  stateField?: boolean; // defaults to the session's state; read-only for Fellow role
  link?: {
    doctype: string;
    labelField: string;
    filterField?: string; // narrow the list by this field, read from the form value of the same name
  };
  /** A way out of the form when the list has nothing to pick — "add a client". */
  hint?: { text: string; to: string };
}

export interface StepDef {
  title: string;
  fields: FieldDef[];
}

export interface FormDef {
  doctype: string;
  slug: string;
  title: string;
  /** 1-4 for the client journey; 0 for work that is not about a client. */
  layer: 0 | 1 | 2 | 3 | 4;
  dateField: string;
  steps: StepDef[];
  ecourts?: boolean; // show the CNR fetch widget on the court step
  /** Fields filled in later, from the record's own screen — the post-event half
      of an LLP, an answer to a question, a video's status as it moves. */
  followUp?: StepDef;
  /** False where the DocType has no validation queue (Ask Nyaaya carries its own status). */
  validated?: boolean;
  /** Extra columns the record list needs to say what a row is about. */
  listFields?: string[];
  /** Where the Add screen files this form. Layer forms are "case" by their layer. */
  group?: "person" | "work";
  /** Values the form sets without asking — a planned session's status. */
  fixed?: Record<string, string>;
  /** The field the record list's status filter uses, and what it can be. */
  statusFilter?: { field: string; options: string[] };
}

const fellow: FieldDef = { name: "fellow", label: "Fellow", type: "data", required: true, fellowField: true };

// State and district come from the State/District masters. District is filtered by
// the chosen state, so state must be answered first — the order here matters.
const state: FieldDef = {
  name: "state",
  label: "State",
  type: "link",
  required: true,
  stateField: true,
  link: { doctype: "State", labelField: "state_name" },
};

const district = (name = "district", label = "District", required = false): FieldDef => ({
  name,
  label,
  type: "link",
  required,
  link: { doctype: "District", labelField: "district_name", filterField: "state" },
});

// Every layer record hangs off one Client. Narrowed by state so a fellow in
// Belagavi is not scrolling past Patna — server-side scoping already limits the
// list to their own clients, this keeps it short on a slow connection too.
const clientLink: FieldDef = {
  name: "client",
  label: "Client",
  type: "link",
  required: true,
  link: { doctype: "Client", labelField: "client_name", filterField: "state" },
  hint: { text: "Not in the list? Add the client first.", to: "/new/client" },
};

// Partner organisation stopped being a free-text box: 214 distinct answers came
// out of that box and a good number were "NA". Same filter-by-state trick as the
// client link, same way out when the organisation is genuinely new.
const partnerLink = (label = "Partner organisation"): FieldDef => ({
  name: "partner_organisation",
  label,
  type: "link",
  link: { doctype: "Partner Organisation", labelField: "organisation_name", filterField: "state" },
  hint: { text: "Not in the list? Add the organisation first.", to: "/new/partner" },
});

export const FORMS: FormDef[] = [
  {
    doctype: "Client",
    slug: "client",
    title: "Client",
    layer: 0,
    group: "person",
    dateField: "creation",
    validated: false,
    listFields: ["client_name", "current_layer"],
    statusFilter: {
      field: "current_layer",
      options: ["Awareness", "Counselling", "Pre-Litigation", "Litigation", "Closed"],
    },
    steps: [
      {
        title: "The person",
        fields: [
          { name: "client_name", label: "Name", type: "data", required: true },
          { name: "contact_number", label: "Contact number", type: "data" },
          { name: "age", label: "Age", type: "int" },
          {
            name: "gender",
            label: "Gender",
            type: "select",
            options: ["Female", "Male", "Other", "Prefer not to say"],
          },
          { name: "religion", label: "Religion", type: "data" },
          {
            name: "social_category",
            label: "Social category",
            type: "select",
            options: ["General", "OBC", "SC", "ST", "EWS", "Not disclosed"],
          },
          {
            name: "literacy_level",
            label: "Literacy level",
            type: "select",
            options: [
              "Illiterate",
              "Primary",
              "Secondary",
              "Higher secondary",
              "Graduate",
              "Postgraduate",
              "Not disclosed",
            ],
          },
          { name: "occupation", label: "Occupation", type: "data" },
          { name: "disability", label: "Person with disability", type: "check" },
          {
            name: "disability_notes",
            label: "Disability notes",
            type: "text",
            dependsOn: { field: "disability", value: "1" },
          },
        ],
      },
      {
        title: "Where and how",
        fields: [
          state,
          district(),
          { name: "location_notes", label: "Village, block or landmark", type: "text" },
          {
            name: "how_they_reached_us",
            label: "How they reached us",
            type: "select",
            options: [
              "Awareness Session",
              "Partner Referral",
              "Walk-in",
              "Phone",
              "Online",
              "Other",
            ],
          },
          { ...fellow, name: "first_fellow", label: "Fellow who met them" },
          {
            name: "current_layer",
            label: "Where they are now",
            type: "select",
            options: ["Awareness", "Counselling", "Pre-Litigation", "Litigation", "Closed"],
          },
          { name: "status_notes", label: "Status notes", type: "text" },
        ],
      },
    ],
  },
  {
    doctype: "LLP Session",
    slug: "awareness",
    title: "Awareness Session",
    layer: 1,
    dateField: "session_date",
    statusFilter: { field: "status", options: ["Planned", "Conducted", "Reported"] },
    // Recording a session is saying it happened. Planning one is the other form.
    fixed: { status: "Conducted" },
    steps: [
      {
        title: "Session",
        fields: [
          fellow,
          { name: "session_date", label: "Session date", type: "date", required: true },
          { name: "venue", label: "Venue", type: "data", required: true },
          { name: "topic", label: "Topic of the session", type: "text", required: true },
          partnerLink(),
          { name: "point_of_contact", label: "Point of contact (name and number)", type: "data" },
          state,
          district(),
        ],
      },
      {
        title: "Scope of engagement",
        fields: [
          {
            name: "kind_of_engagement",
            label: "Kind of engagement",
            type: "select",
            required: true,
            options: [
              "Community Legal Awareness Session",
              "Community Champion Legal Awareness Session",
              "Panel Discussion Participation",
              "Stakeholder Meeting/Consultation/Roundtable discussion",
              "Other",
            ],
          },
          {
            name: "kind_of_engagement_other",
            label: "Other engagement",
            type: "data",
            dependsOn: { field: "kind_of_engagement", value: "Other" },
          },
          {
            name: "participants_profile",
            label: "Who participated?",
            type: "select",
            required: true,
            options: [
              "Students/Children",
              "Women's group",
              "Persons with disability",
              "Local Authorities",
              "Senior Citizens",
              "SC/ST/OBC communities",
              "Musahar community",
              "Community (Men, Women, Children- all together)",
              "Other",
            ],
          },
          {
            name: "participants_profile_other",
            label: "Other participants",
            type: "data",
            dependsOn: { field: "participants_profile", value: "Other" },
          },
        ],
      },
      {
        title: "Outcome and feedback",
        fields: [
          { name: "participant_learnings", label: "What did participants learn or ask?", type: "text" },
          { name: "follow_up_required", label: "Follow-up required?", type: "select", options: ["Yes", "No"] },
          {
            name: "follow_up_steps",
            label: "Follow-up steps",
            type: "select",
            options: [
              "Connect to Legal Aid",
              "Client counselling",
              "Schedule follow-up session",
              "Refer to authority",
              "Other",
            ],
            dependsOn: { field: "follow_up_required", value: "Yes" },
          },
        ],
      },
    ],
    followUp: {
      title: "After the session",
      fields: [
        { name: "status", label: "Status", type: "select", required: true, options: ["Planned", "Conducted", "Reported"] },
        { name: "number_of_attendees", label: "How many attended?", type: "int" },
        { name: "participants_demography", label: "Demography of those who attended", type: "text" },
        { name: "legal_questions_received", label: "Legal questions received", type: "text" },
        { name: "support_seekers", label: "How many asked for legal support?", type: "int" },
        { name: "support_sought", label: "What support did they ask for?", type: "text" },
        { name: "challenges_learnings", label: "Challenges and learnings", type: "text" },
        { name: "systemic_issues", label: "Systemic issues identified", type: "text" },
        { name: "photos_url", label: "Photos folder link", type: "data" },
        { name: "feedback_videos_url", label: "Feedback videos folder link", type: "data" },
        { name: "photos", label: "Photo (small file)", type: "attach" },
        { name: "consent_form", label: "Consent form", type: "attach" },
        { name: "attendance_sheet", label: "Attendance sheet", type: "attach" },
      ],
    },
  },
  {
    doctype: "Client Counselling",
    slug: "counselling",
    title: "Client Counselling",
    layer: 2,
    dateField: "date_of_counselling",
    statusFilter: { field: "validation_status", options: ["Pending", "Validated"] },

    steps: [
      {
        title: "Counselling",
        fields: [
          fellow,
          { name: "date_of_counselling", label: "Date of counselling", type: "date", required: true },
          partnerLink("Partner organisation (if any)"),
          state,
          district(),
          clientLink,
        ],
      },
      {
        title: "Setting",
        fields: [
          {
            name: "venue_location",
            label: "Venue",
            type: "select",
            options: ["CNLU Legal Aid Clinic", "Didi Adhikaar Kendra", "Awareness Session", "Field visit", "Other"],
          },
          {
            name: "venue_other",
            label: "Other venue",
            type: "data",
            dependsOn: { field: "venue_location", value: "Other" },
          },
          {
            name: "mode_of_interaction",
            label: "Mode of interaction",
            type: "select",
            options: ["In-Person", "Phone", "Online", "Other"],
          },
          {
            name: "mode_other",
            label: "Other mode",
            type: "data",
            dependsOn: { field: "mode_of_interaction", value: "Other" },
          },
        ],
      },
    ],
    followUp: {
      title: "What happens next",
      fields: [
        { name: "nature_of_support", label: "Nature of support", type: "data" },
        { name: "subject_matter", label: "Subject matter", type: "text" },
        { name: "immediate_outcome", label: "Immediate outcome", type: "data" },
        { name: "follow_up_required", label: "Follow-up required?", type: "select", options: ["Yes", "No"] },
        {
          name: "follow_up_steps",
          label: "Follow-up steps",
          type: "text",
          dependsOn: { field: "follow_up_required", value: "Yes" },
        },
        {
          name: "follow_up_date",
          label: "Follow up on",
          type: "date",
          dependsOn: { field: "follow_up_required", value: "Yes" },
        },
      ],
    },
  },
  {
    doctype: "New Client Onboarding",
    slug: "onboarding",
    title: "Client Onboarding",
    layer: 4,
    dateField: "date_of_allotment",
    statusFilter: { field: "validation_status", options: ["Pending", "Validated"] },

    ecourts: true,
    steps: [
      {
        title: "Onboarding",
        fields: [
          fellow,
          { name: "date_of_allotment", label: "Date of allotment of case", type: "date", required: true },
          { name: "case_referred_by", label: "Case referred by (partner organisation)", type: "data" },
          state,
          district("district_block_location", "District", true),
          clientLink,
        ],
      },
      {
        title: "Contact",
        fields: [
          {
            name: "mode_of_interaction",
            label: "Mode of interaction",
            type: "select",
            required: true,
            options: [
              "In-Person",
              "Mobile/Telephone",
              "Didi Adhikar Kendra",
              "CNLU Legal Aid Clinic",
              "Online",
              "Referral",
              "Other",
            ],
          },
          {
            name: "mode_other",
            label: "Other mode",
            type: "data",
            dependsOn: { field: "mode_of_interaction", value: "Other" },
          },
        ],
      },
      {
        title: "Court case details",
        fields: [
          { name: "case_type", label: "Case type", type: "data" },
          {
            name: "forum_type",
            label: "Forum",
            type: "select",
            options: [
              "District Court",
              "High Court",
              "Family Court",
              "Tribunal",
              "District Consumer Commission",
              "State Consumer Commission",
              "NCDRC",
              "Other",
            ],
          },
          { name: "court_name", label: "Court name", type: "data" },
          { name: "case_number", label: "Case number", type: "data" },
          { name: "date_of_filing", label: "Date of filing", type: "date" },
          { name: "case_stage", label: "Stage of case", type: "data" },
          { name: "next_hearing_date", label: "Next hearing date", type: "date" },
          { name: "petitioner", label: "Petitioner", type: "data" },
          { name: "respondent", label: "Respondent", type: "data" },
        ],
      },
    ],
  },
  {
    doctype: "Pre Litigation Support",
    slug: "prelitigation",
    title: "Pre-Litigation Support",
    layer: 3,
    dateField: "date_of_request",
    statusFilter: { field: "validation_status", options: ["Pending", "Validated"] },

    steps: [
      {
        title: "Request",
        fields: [
          fellow,
          { name: "date_of_request", label: "Date of request", type: "date", required: true },
          { name: "client_name", label: "Client name", type: "data", required: true },
          { name: "client_age", label: "Age", type: "data" },
          {
            name: "client_gender",
            label: "Gender",
            type: "select",
            options: ["Female", "Male", "Transgender", "Prefer not to say"],
          },
          { name: "client_phone", label: "Contact number", type: "data" },
          { name: "partner_organisation", label: "Partner organisation (if any)", type: "data" },
          state,
          district(),
          clientLink,
        ],
      },
      {
        title: "Support",
        fields: [
          { name: "support_requested", label: "Support requested", type: "text", required: true },
          {
            name: "approval_status",
            label: "Approval status",
            type: "select",
            options: ["Pending", "Approved", "Rejected"],
          },
          { name: "action_taken", label: "Action taken", type: "text" },
          {
            name: "outcome",
            label: "Outcome",
            type: "select",
            options: ["Ongoing", "Moved to Litigation", "Closed"],
          },
        ],
      },
      {
        title: "Documents",
        fields: [{ name: "supporting_documents", label: "Supporting documents", type: "attach" }],
      },
    ],
    followUp: {
      title: "Action taken",
      fields: [
        {
          name: "task_status",
          label: "Task status",
          type: "select",
          options: ["Open", "In Progress", "Completed", "Dropped"],
        },
        { name: "action_taken", label: "Action taken", type: "text" },
        {
          name: "outcome",
          label: "Outcome",
          type: "select",
          options: ["Ongoing", "Moved to Litigation", "Closed"],
        },
        { name: "follow_up_required", label: "Follow-up required?", type: "select", options: ["Yes", "No"] },
        {
          name: "follow_up_notes",
          label: "Follow-up notes",
          type: "text",
          dependsOn: { field: "follow_up_required", value: "Yes" },
        },
        {
          name: "follow_up_date",
          label: "Follow up on",
          type: "date",
          dependsOn: { field: "follow_up_required", value: "Yes" },
        },
        { name: "supporting_documents", label: "Supporting document", type: "attach" },
      ],
    },
  },
  {
    doctype: "Video Documentation",
    slug: "video",
    title: "Video",
    layer: 0,
    dateField: "deadline",
    listFields: ["video_title", "status"],
    statusFilter: {
      field: "status",
      options: ["Planned", "Raw Uploaded", "Feedback Given", "Revised", "Final Uploaded", "Published"],
    },
    steps: [
      {
        title: "The video",
        fields: [
          fellow,
          { name: "video_title", label: "Title of the video", type: "data", required: true },
          { name: "topic", label: "Topic covered", type: "text" },
          {
            name: "deadline",
            label: "Upload it by",
            type: "date",
            required: true,
          },
          state,
          district(),
        ],
      },
    ],
    followUp: {
      title: "Upload and review",
      fields: [
        {
          name: "status",
          label: "Status",
          type: "select",
          options: ["Planned", "Raw Uploaded", "Feedback Given", "Revised", "Final Uploaded", "Published"],
        },
        { name: "raw_video_url", label: "Raw video link", type: "data" },
        { name: "caption_suggestions", label: "Caption suggestions", type: "text" },
        { name: "final_video_url", label: "Edited video link", type: "data" },
        { name: "published_url", label: "Published link", type: "data" },
        { name: "published_on", label: "Published on", type: "date" },
      ],
    },
  },
  {
    doctype: "Ask Nyaaya Question",
    slug: "question",
    title: "Ask Nyaaya Question",
    layer: 0,
    dateField: "due_date",
    validated: false,
    listFields: ["question", "status"],
    statusFilter: {
      field: "status",
      options: [
        "Assigned",
        "Draft Answer",
        "Under Review",
        "Needs Revision",
        "Approved",
        "Sent to Asker",
        "Closed",
      ],
    },
    steps: [
      {
        title: "The question",
        fields: [
          { name: "question", label: "Question", type: "text", required: true },
          {
            name: "source",
            label: "Where it came from",
            type: "select",
            options: [
              "Website comment",
              "Ask Nyaaya form",
              "WhatsApp helpline",
              "Social media",
              "LLP session",
              "Other",
            ],
          },
          { name: "source_link", label: "Source link or reference", type: "data" },
          { name: "received_on", label: "Received on", type: "date" },
          { name: "asker_name", label: "Asked by", type: "data" },
          { name: "asker_contact", label: "Contact of the person asking", type: "data" },
        ],
      },
      {
        title: "Assignment",
        fields: [
          { ...fellow, label: "Fellow answering" },
          { name: "due_date", label: "Answer by", type: "date" },
          { name: "tags", label: "Tags", type: "data" },
          state,
          district(),
        ],
      },
    ],
    followUp: {
      title: "Answer",
      fields: [
        { name: "answer", label: "Answer", type: "text" },
        {
          name: "status",
          label: "Status",
          type: "select",
          options: [
            "Assigned",
            "Draft Answer",
            "Under Review",
            "Needs Revision",
            "Approved",
            "Sent to Asker",
            "Closed",
          ],
        },
        { name: "review_comment", label: "Review comment", type: "text" },
        { name: "sent_on", label: "Answer sent on", type: "date" },
      ],
    },
  },
];

/** Adding a partner organisation from inside a form that needs one. Reference
    data, not a person's case, so it is out of FORMS and off the Add screen — a
    fellow reaches it from the link under the field that sent them looking. */
export const PARTNER_ORG: FormDef = {
  doctype: "Partner Organisation",
  slug: "partner",
  title: "Partner organisation",
  layer: 0,
  dateField: "creation",
  validated: false,
  steps: [
    {
      title: "The organisation",
      fields: [
        { name: "organisation_name", label: "Name of the organisation", type: "data", required: true },
        {
          name: "organisation_type",
          label: "Kind of organisation",
          type: "select",
          required: true,
          options: ["NGO", "CBO", "School", "College", "Government", "Legal Aid Clinic", "Other"],
        },
        state,
        district(),
        { name: "contact_person", label: "Contact person", type: "data" },
        { name: "contact_number", label: "Contact number", type: "data" },
        { name: "focus_area", label: "What they work on", type: "text" },
      ],
    },
  ],
};

/** Planning a session ahead of it happening. Same DocType as the awareness form,
    so it is deliberately not in FORMS — `formByDoctype` must keep resolving an
    LLP Session to the full record form, not to this four-field one. */
export const PLAN_SESSION: FormDef = {
  doctype: "LLP Session",
  slug: "plan-session",
  title: "Plan a session",
  layer: 1,
  dateField: "scheduled_date",
  fixed: { status: "Planned" },
  steps: [
    {
      title: "What you are planning",
      fields: [
        fellow,
        { name: "scheduled_date", label: "Scheduled for", type: "datetime", required: true },
        { name: "venue", label: "Venue", type: "data", required: true },
        { name: "topic", label: "Topic of the session", type: "text", required: true },
        { name: "expected_attendees", label: "People you expect", type: "int" },
        { ...partnerLink(), required: true },
        state,
        district(),
      ],
    },
  ],
};

/** The client journey, in order. The rest is a fellow's other standing work. */
export const CASE_FORMS = FORMS.filter((f) => f.layer > 0).sort((a, b) => a.layer - b.layer);
export const WORK_FORMS = FORMS.filter((f) => f.layer === 0 && f.group !== "person");
/** People, not events — the spine the layer records hang off. */
export const PERSON_FORMS = FORMS.filter((f) => f.group === "person");

export const formBySlug = (slug: string) =>
  [...FORMS, PLAN_SESSION, PARTNER_ORG].find((f) => f.slug === slug);
export const formByDoctype = (doctype: string) => FORMS.find((f) => f.doctype === doctype);
