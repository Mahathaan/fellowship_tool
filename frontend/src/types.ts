export interface Bootstrap {
  user: string;
  full_name: string;
  role: string;
  roles: string[];
  state: string;
}

export interface DashboardStats {
  sessions_this_month: number;
  attendees_this_month: number;
  cases_open: number;
  hearings_this_week: number;
  counsellings_this_month: number;
  prelitigation_open: number;
  videos_this_month: number;
  questions_to_answer: number;
}

export interface VideoDue {
  name: string;
  video_title: string;
  topic?: string;
  deadline: string;
  status: string;
  fellow: string;
}

export interface OpenQuestion {
  name: string;
  question: string;
  status: string;
  due_date?: string;
  tags?: string;
  fellow: string;
}

export interface RecordRow {
  name: string;
  doctype: string;
  date?: string;
  fellow?: string;
  state?: string;
  validation_status?: string;
  [key: string]: unknown;
}

export interface Hearing {
  name: string;
  /** A hearing date can come from the case or from a monitoring update, and the
      card opens whichever record holds it. */
  doctype?: string;
  fellow: string;
  state: string;
  district?: string;
  court_name?: string;
  case_number?: string;
  next_hearing_date: string;
  case_stage?: string;
}

/** One dated thing a fellow has to turn up for. `kind` drives the colour. */
export type EventKind =
  | "session"
  | "counselling"
  | "prelitigation"
  | "hearing"
  | "follow_up"
  | "video"
  | "question";

export interface UpcomingEvent {
  kind: EventKind;
  doctype: string;
  name: string;
  date: string;
  title: string;
  detail: string;
  fellow: string;
}

export interface Dashboard {
  role: string;
  stats: DashboardStats;
  recent: RecordRow[];
  upcoming_hearings: Hearing[];
  upcoming: UpcomingEvent[];
  videos_due: VideoDue[];
  questions_open: OpenQuestion[];
  pending_validations?: RecordRow[];
  by_state?: { state: string; sessions: number; attendees: number }[];
}

export interface ReportData {
  columns: string[];
  rows: (string | number)[][];
}

export const ROLES = {
  fellow: "Samvidhaan Fellow",
  coordinator: "Coordinator",
  manager: "State Manager",
  central: "Central Team",
  it: "Central Team IT",
  pm: "Project Manager",
  editor: "Video Editor",
} as const;
