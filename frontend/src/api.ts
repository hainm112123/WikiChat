// Thin client for the WikiChat API.

export type PageSummary = {
  name: string;
  title: string;
  summary: string;
  last_updated: string | null;
  sources: string[];
};
export type Page = { name: string; meta: Record<string, unknown>; body: string; backlinks: string[] };
export type SourceSummary = {
  name: string;
  size: number;
  title?: string | null;
  content_type?: string | null;
  ingested_at?: string | null;
  source_url?: string | null;
};
export type Source = { name: string; meta: Record<string, unknown>; body: string; cited_by: string[] };
export type LogEntry = { timestamp: string; kind: string; body: string };
export type JobEvent = { type: string; [k: string]: unknown };
export type FactIssue = {
  page: string;
  claim: string;
  problem: "not_in_source" | "contradicts_source" | "wrong_citation";
  note: string;
};
export type FactCheck = { checked_pages: string[]; issues_found: number; issues: FactIssue[] };
export type JobResult = {
  report: string;
  pages_created: string[];
  pages_updated: string[];
  warnings: string[];
  commit: string | null;
  fact_check?: FactCheck | null;
};
export type Job = {
  id: string;
  vault: string;
  kind: string;
  params: Record<string, unknown>;
  status: "queued" | "running" | "succeeded" | "failed";
  created_at: string;
  finished_at: string | null;
  result: JobResult | null;
  error: string | null;
  retryable?: boolean;
};

export type ModelStatus = {
  model: string;
  provider: string;
  status: "ok" | "missing" | "invalid" | "local" | "passthrough";
  detail: string;
};

export class HttpError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* not JSON */
    }
    throw new HttpError(detail, res.status);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

/** The wiki pages looked up for a chat question before the model answered. */
export type ChatContext = { pages: string[] };

export type ModelRole = "chat" | "job" | "verify";
export type CatalogProvider = {
  prefix: string;
  label: string;
  status: "ok" | "error" | "not_configured";
  models: { id: string; name: string }[];
  error?: string;
  needs?: string;
};
export type RoleSetting = { model: string; source: string; help: string; status: ModelStatus };

/** Fired after the models are changed, so the sidebar can refresh. */
export const MODELS_CHANGED_EVENT = "wikichat:models-changed";

export const modelsApi = {
  catalog: (refresh = false) =>
    request<{ providers: CatalogProvider[]; fetched_at: number }>(`/api/models/catalog${refresh ? "?refresh=1" : ""}`),
  settings: () => request<{ roles: Record<ModelRole, RoleSetting> }>("/api/models/settings"),
  save: (changes: Partial<Record<ModelRole, string>>) =>
    request<{ roles: Record<ModelRole, RoleSetting> }>("/api/models/settings", json("PUT", changes)),
  test: (model: string) =>
    request<{ ok: boolean; reply?: string; error?: string; seconds: number }>("/api/models/test", json("POST", { model })),
};

const v = (vault: string) => `/api/vaults/${encodeURIComponent(vault)}`;

export type AppConfig = {
  model: string;
  models: { chat: string; job: string; verify: string };
  default_vault: string;
  verify_captures: boolean;
};

export const api = {
  config: () => request<AppConfig>("/api/config"),
  health: () => request<{ ok: boolean; models_status?: Record<string, ModelStatus> }>("/api/health"),
  pages: (vault: string) => request<PageSummary[]>(`${v(vault)}/pages`),
  page: (vault: string, name: string) => request<Page>(`${v(vault)}/pages/${encodeURIComponent(name)}`),
  sources: (vault: string) => request<SourceSummary[]>(`${v(vault)}/sources`),
  source: (vault: string, name: string) => request<Source>(`${v(vault)}/sources/${encodeURIComponent(name)}`),
  sourceUrl: (vault: string, name: string) => `${v(vault)}/sources/${encodeURIComponent(name)}`,
  index: (vault: string) => request<{ text: string; entries: Record<string, string> }>(`${v(vault)}/index`),
  log: (vault: string) => request<{ text: string; entries: LogEntry[] }>(`${v(vault)}/log`),
  jobs: (vault: string) => request<Job[]>(`${v(vault)}/jobs`),
  job: (id: string) => request<Job & { events: JobEvent[] }>(`/api/jobs/${id}`),
  capture: (vault: string, form: FormData) =>
    request<{ job: Job }>(`${v(vault)}/capture`, { method: "POST", body: form }),
  retryJob: (id: string) => request<Job>(`/api/jobs/${id}/retry`, { method: "POST" }),
  startJob: (vault: string, kind: string, options: Record<string, unknown> = {}) =>
    request<Job>(`${v(vault)}/jobs/${kind}`, json("POST", options)),
  saveAnswer: (vault: string, question: string, answer: string) =>
    request<{ job: Job }>(`${v(vault)}/chat/save`, json("POST", { question, answer })),
};

export type ConversationSummary = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  summarized_upto: number; // turns up to this one reach the model only through a summary
  turns: number;
};
/** What the chat page shows for a saved answer (the same fields the stream events fill in). */
export type TurnUi = {
  tools?: { id: string; name: string; args: unknown; result?: string; retry?: boolean }[];
  context?: ChatContext;
  notice?: string;
  usage?: { requests: number; input_tokens: number; output_tokens: number };
};
export type ConversationDetail = Omit<ConversationSummary, "turns"> & {
  summary: string;
  turns: { seq: number; question: string; answer: string; error: string | null; ui: TurnUi }[];
};

/** The saved conversations in a vault. */
export const chatApi = {
  list: (vault: string) => request<ConversationSummary[]>(`${v(vault)}/conversations`),
  get: (vault: string, id: string) =>
    request<ConversationDetail>(`${v(vault)}/conversations/${encodeURIComponent(id)}`),
  rename: (vault: string, id: string, title: string) =>
    request<ConversationSummary>(`${v(vault)}/conversations/${encodeURIComponent(id)}`, json("PATCH", { title })),
  remove: (vault: string, id: string) =>
    request<void>(`${v(vault)}/conversations/${encodeURIComponent(id)}`, { method: "DELETE" }),
};

/** POST a chat message and call onEvent for every server-sent event. */
export async function streamChat(
  vault: string,
  body: { message: string; session_id?: string | null },
  onEvent: (event: string, data: any) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${v(vault)}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) throw new Error(`${res.status} ${res.statusText}`);
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value.replace(/\r\n/g, "\n");
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) >= 0) {
      const raw = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      let event = "message";
      const data: string[] = [];
      for (const line of raw.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
      }
      if (data.length) {
        try {
          onEvent(event, JSON.parse(data.join("\n")));
        } catch {
          onEvent(event, data.join("\n"));
        }
      }
    }
  }
}

/** Follow a job's progress events (replays from the start). Returns a close function. */
export function followJob(id: string, onEvent: (e: JobEvent) => void): () => void {
  const es = new EventSource(`/api/jobs/${id}/events`);
  const handler = (msg: MessageEvent) => {
    const ev = JSON.parse(msg.data) as JobEvent;
    onEvent(ev);
    if (ev.type === "done" || ev.type === "error") es.close();
  };
  for (const type of ["info", "text", "tool_call", "tool_result", "fact_check", "usage", "done", "error"]) {
    es.addEventListener(type, handler as EventListener);
  }
  es.onerror = () => es.close();
  return () => es.close();
}
