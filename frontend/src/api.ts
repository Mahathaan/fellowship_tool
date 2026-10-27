// Thin wrapper over Frappe's REST API. Session cookie carries auth; the CSRF
// token is injected into the page by www/fellowship.html at render time.

declare global {
  interface Window {
    csrf_token?: string;
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request(path: string, init: RequestInit = {}): Promise<any> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(init.headers as Record<string, string>),
  };
  if (init.method && init.method !== "GET" && window.csrf_token) {
    headers["X-Frappe-CSRF-Token"] = window.csrf_token;
  }
  const res = await fetch(path, { ...init, headers });
  let body: any = null;
  try {
    body = await res.json();
  } catch {
    /* non-JSON error page */
  }
  if (!res.ok) {
    throw new ApiError(extractMessage(body) || res.statusText, res.status);
  }
  return body;
}

function extractMessage(body: any): string {
  if (!body) return "";
  if (body._server_messages) {
    try {
      const msgs = JSON.parse(body._server_messages);
      return msgs.map((m: string) => JSON.parse(m).message).join(" ");
    } catch {
      /* fall through */
    }
  }
  if (body.exception) return String(body.exception).split(":").pop()?.trim() || "";
  return body.message && typeof body.message === "string" ? body.message : "";
}

export async function call<T = any>(method: string, params?: Record<string, any>): Promise<T> {
  const body = await request(`/api/method/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params || {}),
  });
  return body.message as T;
}

export async function get<T = any>(method: string, params?: Record<string, string>): Promise<T> {
  const qs = params ? "?" + new URLSearchParams(params) : "";
  const body = await request(`/api/method/${method}${qs}`);
  return body.message as T;
}

export async function getList(
  doctype: string,
  opts: { fields?: string[]; filters?: any[]; orderBy?: string; limit?: number } = {}
): Promise<any[]> {
  const params = new URLSearchParams({
    fields: JSON.stringify(opts.fields || ["name"]),
    order_by: opts.orderBy || "modified desc",
    limit_page_length: String(opts.limit ?? 50),
  });
  if (opts.filters) params.set("filters", JSON.stringify(opts.filters));
  const body = await request(`/api/resource/${encodeURIComponent(doctype)}?${params}`);
  return body.data;
}

export async function getDoc(doctype: string, name: string): Promise<any> {
  const body = await request(
    `/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`
  );
  return body.data;
}

export async function insertDoc(doctype: string, doc: Record<string, any>): Promise<any> {
  const body = await request(`/api/resource/${encodeURIComponent(doctype)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(doc),
  });
  return body.data;
}

export async function updateDoc(
  doctype: string,
  name: string,
  doc: Record<string, any>
): Promise<any> {
  const body = await request(
    `/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(doc),
    }
  );
  return body.data;
}

export async function uploadFile(
  file: File,
  doctype: string,
  docname: string,
  fieldname: string
): Promise<void> {
  const form = new FormData();
  form.append("file", file);
  form.append("doctype", doctype);
  form.append("docname", docname);
  form.append("fieldname", fieldname);
  form.append("is_private", "1");
  await request("/api/method/upload_file", { method: "POST", body: form });
}

export type SendOtp = { sent: boolean; otp_length: number; resend_after: number };

// Same reply for a registered and an unregistered number, by design: the
// endpoint does not tell the caller which numbers exist.
export async function sendOtp(mobile: string): Promise<SendOtp> {
  return call<SendOtp>("fellowship_tool.nyaaya_fellowship.otp.send_otp", { mobile });
}

export async function verifyOtp(
  mobile: string,
  otp: string
): Promise<{ user: string; full_name: string }> {
  return call("fellowship_tool.nyaaya_fellowship.otp.verify_otp", { mobile, otp });
}

export async function login(usr: string, pwd: string): Promise<void> {
  await request("/api/method/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ usr, pwd }),
  });
}

export async function logout(): Promise<void> {
  await request("/api/method/logout", { method: "POST" });
}
