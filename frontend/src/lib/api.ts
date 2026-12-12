import type {
  ChatEvent,
  Conversation,
  Hardware,
  Health,
  Memory,
  Message,
  ModelsResponse,
  Profile,
  VoiceCatalog,
} from "./types";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code?: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const res = await fetch(path, { ...init, headers });
  if (!res.ok) throw await toError(res);
  return (await res.json()) as T;
}

async function toError(res: Response): Promise<ApiError> {
  let message = `${res.status} ${res.statusText}`;
  let code: string | undefined;
  try {
    const body = await res.json();
    const detail = body?.detail;
    if (typeof detail === "string") message = detail;
    else if (detail?.message) {
      message = detail.message;
      code = detail.code;
    } else if (Array.isArray(detail)) message = detail.map((d: { msg: string }) => d.msg).join("; ");
  } catch {
    /* non-JSON error body */
  }
  return new ApiError(message, res.status, code);
}

/** Read an NDJSON stream line-by-line and call onEvent for each parsed object. */
export async function readNdjson<T>(res: Response, onEvent: (ev: T) => void): Promise<void> {
  if (!res.body) throw new ApiError("Empty response", res.status);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let nl: number;
    while ((nl = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, nl).trim();
      buffer = buffer.slice(nl + 1);
      if (line) onEvent(JSON.parse(line) as T);
    }
  }
  const rest = buffer.trim();
  if (rest) onEvent(JSON.parse(rest) as T);
}

async function streamPost<T>(path: string, body: unknown, onEvent: (ev: T) => void, signal?: AbortSignal) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok) throw await toError(res);
  await readNdjson<T>(res, onEvent);
}

export interface Progress {
  type: "progress" | "done" | "error";
  status?: string;
  file?: string;
  completed?: number | null;
  total?: number | null;
  message?: string;
}

export const api = {
  health: () => request<Health>("/api/health"),
  hardware: () =>
    request<{ hardware: Hardware; recommended_model: string; reason: string }>("/api/system/hardware"),
  diagnostics: () => request<Record<string, unknown>>("/api/system/diagnostics"),

  getProfile: () => request<{ profile: Profile | null }>("/api/profile"),
  saveProfile: (p: Profile) =>
    request<{ profile: Profile }>("/api/profile", { method: "PUT", body: JSON.stringify(p) }),

  chat: (
    body: { message: string; conversation_id?: number | null },
    onEvent: (ev: ChatEvent) => void,
    signal?: AbortSignal,
  ) => streamPost<ChatEvent>("/api/chat", body, onEvent, signal),
  conversations: () => request<{ conversations: Conversation[] }>("/api/conversations"),
  conversation: (id: number) =>
    request<{ conversation: Conversation; messages: Message[] }>(`/api/conversations/${id}`),
  deleteConversation: (id: number) => request(`/api/conversations/${id}`, { method: "DELETE" }),

  memories: () => request<{ memories: Memory[] }>("/api/memories"),
  addMemory: (category: Memory["category"], content: string) =>
    request<{ id: number }>("/api/memories", { method: "POST", body: JSON.stringify({ category, content }) }),
  updateMemory: (id: number, category: Memory["category"], content: string) =>
    request(`/api/memories/${id}`, { method: "PUT", body: JSON.stringify({ category, content }) }),
  deleteMemory: (id: number) => request(`/api/memories/${id}`, { method: "DELETE" }),
  deleteAllMemories: () => request<{ deleted: number }>("/api/memories/delete-all", { method: "POST" }),
  backup: () => request<{ path: string }>("/api/data/backup", { method: "POST" }),
  /** Preload the model + system prompt so the first reply starts sooner. Best-effort. */
  warmup: () => request<{ ok: boolean; reason?: string }>("/api/chat/warmup", { method: "POST" }),

  models: () => request<ModelsResponse>("/api/models"),
  pullModel: (model: string, onEvent: (ev: Progress) => void, signal?: AbortSignal) =>
    streamPost<Progress>("/api/models/pull", { model }, onEvent, signal),
  deleteModel: (model: string) =>
    request("/api/models/delete", { method: "POST", body: JSON.stringify({ model }) }),

  voiceCatalog: () => request<VoiceCatalog>("/api/voice/catalog"),
  installKokoro: (onEvent: (ev: Progress) => void, signal?: AbortSignal) =>
    streamPost<Progress>("/api/voice/install/kokoro", {}, onEvent, signal),
  installBangla: (onEvent: (ev: Progress) => void, signal?: AbortSignal) =>
    streamPost<Progress>("/api/voice/install/bangla", {}, onEvent, signal),
  installStt: () => request<{ ready: boolean }>("/api/voice/install/stt", { method: "POST" }),
  tts: async (text: string, voice: string | null, signal?: AbortSignal): Promise<Blob> => {
    const res = await fetch("/api/voice/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, voice }),
      signal,
    });
    if (!res.ok) throw await toError(res);
    return res.blob();
  },
  stt: async (audio: Blob, language?: string): Promise<{ text: string; language: string }> => {
    const q = language && language !== "auto" ? `?language=${language}` : "";
    const res = await fetch(`/api/voice/stt${q}`, {
      method: "POST",
      headers: { "Content-Type": audio.type || "audio/webm" },
      body: audio,
    });
    if (!res.ok) throw await toError(res);
    return res.json();
  },

  avatars: () => request<{ avatars: { name: string; size_mb: number }[] }>("/api/avatars"),
  uploadAvatar: async (file: File): Promise<{ name: string }> => {
    const res = await fetch(`/api/avatars/upload?filename=${encodeURIComponent(file.name)}`, {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: file,
    });
    if (!res.ok) throw await toError(res);
    return res.json();
  },
  deleteAvatar: (name: string) => request(`/api/avatars/file/${encodeURIComponent(name)}`, { method: "DELETE" }),
};

export function formatBytes(n: number | null | undefined): string {
  if (!n) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let i = 0;
  let v = n;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `${v.toFixed(i >= 2 ? 1 : 0)} ${units[i]}`;
}
