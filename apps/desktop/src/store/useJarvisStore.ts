import { create } from "zustand";

export interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
}

interface JarvisState {
  messages: Message[];
  conversationId: string | null;
  listening: boolean;
  wakeWordActive: boolean;
  speaking: boolean;
  offline: boolean;
  ollamaOnline: boolean;
  openaiOnline: boolean;
  cpuPercent: number;
  memoryPercent: number;
  activeView: "hud" | "settings" | "notes" | "system" | "improve";
  darkMode: boolean;
  apiConnected: boolean;
  addMessage: (msg: Message) => void;
  setConversationId: (id: string) => void;
  setListening: (v: boolean) => void;
  setWakeWordActive: (v: boolean) => void;
  setSpeaking: (v: boolean) => void;
  setStatus: (s: { offline?: boolean; ollama?: boolean; openai?: boolean }) => void;
  setMetrics: (cpu: number, mem: number) => void;
  setActiveView: (v: JarvisState["activeView"]) => void;
  setApiConnected: (v: boolean) => void;
  removeMessage: (id: string) => void;
  clearMessages: () => void;
}

export const useJarvisStore = create<JarvisState>((set) => ({
  messages: [
    {
      id: "welcome",
      role: "assistant",
      content:
        "Good evening. JARVIS systems online. How may I assist you today?",
    },
  ],
  conversationId: null,
  listening: false,
  wakeWordActive: false,
  speaking: false,
  offline: false,
  ollamaOnline: false,
  openaiOnline: false,
  cpuPercent: 0,
  memoryPercent: 0,
  activeView: "hud",
  darkMode: true,
  apiConnected: false,
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  setConversationId: (id) => set({ conversationId: id }),
  setListening: (v) => set({ listening: v }),
  setWakeWordActive: (v) => set({ wakeWordActive: v }),
  setSpeaking: (v) => set({ speaking: v }),
  setStatus: (s) =>
    set((prev) => ({
      offline: s.offline ?? prev.offline,
      ollamaOnline: s.ollama ?? prev.ollamaOnline,
      openaiOnline: s.openai ?? prev.openaiOnline,
    })),
  setMetrics: (cpu, mem) => set({ cpuPercent: cpu, memoryPercent: mem }),
  setActiveView: (v) => set({ activeView: v }),
  setApiConnected: (v) => set({ apiConnected: v }),
  removeMessage: (id) => set((s) => ({ messages: s.messages.filter((m) => m.id !== id) })),
  clearMessages: () => set({ messages: [], conversationId: null }),
}));
