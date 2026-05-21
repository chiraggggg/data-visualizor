import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 120_000,
  headers: { "Content-Type": "application/json" },
});

export interface VisualizationRequest {
  query: string;
  session_id: string;
  stream?: boolean;
}

export interface VisualizationResponse {
  session_id: string;
  query_type: string;
  final_answer: string;
  narration: string;
  visualization_type: string;
  visualization_json: Record<string, unknown>;
  reasoning_steps: string[];
  error?: string | null;
}

export async function visualize(
  req: VisualizationRequest
): Promise<VisualizationResponse> {
  const { data } = await apiClient.post<VisualizationResponse>(
    "/api/visualize",
    req
  );
  return data;
}

export function createWebSocket(sessionId: string): WebSocket {
  return new WebSocket(`${WS_BASE}/ws/${sessionId}`);
}