"use client";

import { useCallback, useRef } from "react";
import { toast } from "sonner";
import { v4 as uuidv4 } from "uuid";
import { createWebSocket, visualize } from "@/lib/api";
import { useSessionStore } from "@/store/session";

export function useVisualize() {
  const wsRef = useRef<WebSocket | null>(null);
  const { sessionId, addMessage, addAgentEvent, setLoading } =
    useSessionStore();

  const connectWs = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = createWebSocket(sessionId);

    ws.onmessage = (e) => {
      try {
        const evt = JSON.parse(e.data);
        addAgentEvent(evt);
      } catch {
        // ignore malformed
      }
    };

    ws.onerror = () => {
      toast.error("WebSocket error — real-time updates unavailable.");
    };

    wsRef.current = ws;
  }, [sessionId, addAgentEvent]);

  const submit = useCallback(
    async (query: string) => {
      if (!query.trim()) return;

      connectWs();

      addMessage({ role: "user", content: query });
      setLoading(true);

      try {
        const result = await visualize({
          query,
          session_id: sessionId,
          stream: true,
        });

        addMessage({
          role: "assistant",
          content: result.final_answer,
          result,
        });
      } catch (err: unknown) {
        const msg =
          err instanceof Error ? err.message : "Visualization failed.";
        toast.error(msg);
        addMessage({
          role: "assistant",
          content: `Error: ${msg}`,
        });
      } finally {
        setLoading(false);
      }
    },
    [sessionId, connectWs, addMessage, setLoading]
  );

  return { submit };
}