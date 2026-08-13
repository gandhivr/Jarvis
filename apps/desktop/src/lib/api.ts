const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8765/api/v1";

const envKey = import.meta.env.VITE_JARVIS_API_KEY as string | undefined;
let apiKey: string | null = envKey?.trim() || null;

export function setApiKey(key: string) {
  apiKey = key.trim();
  localStorage.setItem("jarvis_api_key", apiKey);
}

export function clearApiKey() {
  apiKey = envKey?.trim() || null;
  localStorage.removeItem("jarvis_api_key");
}

export function getApiKey(): string | null {
  return apiKey;
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (apiKey && !path.includes("/health")) {
    headers["X-Jarvis-Key"] = apiKey;
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new Error(
      "Cannot reach JARVIS API. Run d:\\jarvis\\START-JARVIS.ps1 or start-api.ps1, then refresh."
    );
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const msg = (err as { error?: { message?: string } })?.error?.message;
    throw new Error(msg || res.statusText || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  content: string;
  tool_calls: unknown[];
  memories_used: { id: string; content: string }[];
}

export interface SystemStatus {
  offline_mode: boolean;
  ollama: boolean;
  openai: boolean;
  provider: string;
}

export async function ensureAuthenticated(): Promise<boolean> {
  if (apiKey) {
    try {
      await api.verifyAuth();
      return true;
    } catch {
      clearApiKey();
    }
  }
  try {
    const { api_key } = await fetch(`${API_BASE}/bootstrap`).then((r) => {
      if (!r.ok) throw new Error("bootstrap failed");
      return r.json() as Promise<{ api_key: string }>;
    });
    setApiKey(api_key);
    await api.verifyAuth();
    return true;
  } catch {
    const stored = localStorage.getItem("jarvis_api_key");
    if (stored) {
      setApiKey(stored);
      try {
        await api.verifyAuth();
        return true;
      } catch {
        clearApiKey();
      }
    }
  }
  return false;
}

export const api = {
  health: () => request<{ status: string; version: string }>("/health"),
  bootstrap: () =>
    fetch(`${API_BASE}/bootstrap`).then((r) => {
      if (!r.ok) throw new Error("bootstrap failed");
      return r.json() as Promise<{ api_key: string }>;
    }),
  verifyAuth: () => request<{ ok: boolean }>("/auth/verify"),
  status: () => request<SystemStatus>("/status"),
  chat: (message: string, conversationId?: string) =>
    request<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        use_tools: true,
      }),
    }),
  metrics: () =>
    request<{
      cpu_percent: number;
      memory_percent: number;
      memory_used_gb: number;
      memory_total_gb: number;
    }>("/system/metrics"),
  terminal: (command: string, conversationId?: string) =>
    request<{ output: any[]; conversation_id?: string }>("/system/terminal", {
      method: "POST",
      body: JSON.stringify({ command, conversation_id: conversationId }),
    }),
  killProcess: (pid: number) =>
    request<{ ok: boolean; message: string }>("/system/processes/kill", {
      method: "POST",
      body: JSON.stringify({ pid }),
    }),
  settings: () => request<Record<string, string>>("/settings"),
  patchSettings: (settings: Record<string, unknown>) =>
    request<{ ok: boolean }>("/settings", {
      method: "PATCH",
      body: JSON.stringify({ settings }),
    }),
  profiles: () =>
    request<{ id: string; name: string; is_active: boolean }[]>("/profiles"),
  transcribe: async (blob: Blob) => {
    const form = new FormData();
    form.append("file", blob, "audio.webm");
    const headers: Record<string, string> = {};
    if (apiKey) headers["X-Jarvis-Key"] = apiKey;
    const res = await fetch(`${API_BASE}/voice/transcribe`, {
      method: "POST",
      headers,
      body: form,
    });
    if (!res.ok) throw new Error("Transcription failed");
    return res.json() as Promise<{ text: string }>;
  },
  speak: async (message: string) => {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (apiKey) headers["X-Jarvis-Key"] = apiKey;
    const res = await fetch(`${API_BASE}/voice/speak`, {
      method: "POST",
      headers,
      body: JSON.stringify({ message }),
    });
    if (!res.ok) throw new Error("TTS failed");
    return res.blob();
  },
  getCandidates: () =>
    request<{ ok: boolean; candidates: any[] }>("/self-improve/candidates"),
  suggestRefactor: (filePath: string) =>
    request<{
      ok: boolean;
      file_path: string;
      suggestions: string;
      original_code: string;
      language: string;
      metrics?: {
        complexity: string;
        bugs: number;
        smells: number;
      };
    }>("/self-improve/suggest", {
      method: "POST",
      body: JSON.stringify({ file_path: filePath }),
    }),
  applyRefactor: (filePath: string, instruction: string, dryRun: boolean = true) =>
    request<{
      ok: boolean;
      message?: string;
      error?: string;
      log: string[];
      diff_preview?: string;
      refactored_code?: string;
    }>("/self-improve/apply", {
      method: "POST",
      body: JSON.stringify({ file_path: filePath, instruction, dry_run: dryRun }),
    }),
  commitRefactor: (filePath: string, refactoredCode: string) =>
    request<{
      ok: boolean;
      message?: string;
      error?: string;
      log: string[];
    }>("/self-improve/commit", {
      method: "POST",
      body: JSON.stringify({ file_path: filePath, refactored_code: refactoredCode }),
    }),
};

export function connectWebSocket(onMessage: (data: unknown) => void): WebSocket {
  const base = API_BASE.replace("http", "ws");
  const keyParam = apiKey ? `?key=${encodeURIComponent(apiKey)}` : "";
  const ws = new WebSocket(`${base}/ws${keyParam}`);
  ws.onmessage = (e) => {
    try {
      onMessage(JSON.parse(e.data));
    } catch {
      /* ignore */
    }
  };
  ws.onopen = () => ws.send(JSON.stringify({ type: "subscribe", channels: ["wake_word", "system_metric"] }));
  return ws;
}
