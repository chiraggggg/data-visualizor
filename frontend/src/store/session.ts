import { create } from "zustand";
import { persist } from "zustand/middleware";
import { v4 as uuidv4 } from "uuid";
import type { VisualizationResponse } from "@/lib/api";

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: number;
  result?: VisualizationResponse;
}

export interface AgentEvent {
  event: string;
  agent?: string;
  data: Record<string, unknown>;
  timestamp: number;
}

interface SessionState {
  sessionId: string;
  messages: Message[];
  agentEvents: AgentEvent[];
  isLoading: boolean;
  activeTab: "visualization" | "reasoning" | "code" | "raw";

  addMessage: (msg: Omit<Message, "id" | "timestamp">) => void;
  addAgentEvent: (evt: Omit<AgentEvent, "timestamp">) => void;
  setLoading: (v: boolean) => void;
  setActiveTab: (tab: SessionState["activeTab"]) => void;
  clearSession: () => void;
  newSession: () => void;
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      sessionId: uuidv4(),
      messages: [],
      agentEvents: [],
      isLoading: false,
      activeTab: "visualization",

      addMessage: (msg) =>
        set((s) => ({
          messages: [
            ...s.messages,
            { ...msg, id: uuidv4(), timestamp: Date.now() },
          ],
        })),

      addAgentEvent: (evt) =>
        set((s) => ({
          agentEvents: [
            ...s.agentEvents,
            { ...evt, timestamp: Date.now() },
          ],
        })),

      setLoading: (v) => set({ isLoading: v }),

      setActiveTab: (tab) => set({ activeTab: tab }),

      clearSession: () =>
        set({ messages: [], agentEvents: [], isLoading: false }),

      newSession: () =>
        set({
          sessionId: uuidv4(),
          messages: [],
          agentEvents: [],
          isLoading: false,
        }),
    }),
    {
      name: "vi-session",
      partialize: (s) => ({
        sessionId: s.sessionId,
        messages: s.messages.slice(-50),
      }),
    }
  )
);