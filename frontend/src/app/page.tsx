"use client";

import { useState } from "react";
import {
  PanelGroup,
  Panel,
  PanelResizeHandle,
} from "react-resizable-panels";
import {
  BarChart2,
  Code2,
  GitBranch,
  MessageSquare,
  Plus,
  Trash2,
} from "lucide-react";
import { useSessionStore } from "@/store/session";
import ChatInput from "@/components/ChatInput";
import MessageList from "@/components/MessageList";
import VisualizationPanel from "@/components/VisualizationPanel";
import ReasoningTrace from "@/components/ReasoningTrace";
import CodeViewer from "@/components/CodeViewer";

type Tab = "visualization" | "reasoning" | "code";

const TABS: { id: Tab; label: string; icon: React.ReactNode }[] = [
  { id: "visualization", label: "Visualization", icon: <BarChart2 className="w-4 h-4" /> },
  { id: "reasoning", label: "Reasoning", icon: <GitBranch className="w-4 h-4" /> },
  { id: "code", label: "Code", icon: <Code2 className="w-4 h-4" /> },
];

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<Tab>("visualization");
  const {
    messages,
    agentEvents,
    isLoading,
    newSession,
    clearSession,
  } = useSessionStore();

  const lastResult = messages.findLast((m) => m.role === "assistant")?.result ?? null;
  const lastCode = (lastResult as { generated_code?: string } | null)?.generated_code ?? "";
  const reasoningSteps = lastResult?.reasoning_steps ?? [];

  return (
    <div className="h-screen flex flex-col overflow-hidden bg-surface-dark">
      {/* ── Header ── */}
      <header className="shrink-0 h-14 glass border-b border-surface-border flex items-center justify-between px-5">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-brand-500/20 border border-brand-500/40 flex items-center justify-center text-lg">
            🧠
          </div>
          <div>
            <h1 className="text-sm font-semibold text-brand-100">
              Visual Intelligence
            </h1>
            <p className="text-xs text-brand-500">Multi-Agent GenAI Engine</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={clearSession}
            className="p-2 rounded-lg hover:bg-brand-900/60 text-brand-400 hover:text-brand-200 transition-colors"
            title="Clear chat"
          >
            <Trash2 className="w-4 h-4" />
          </button>
          <button
            onClick={newSession}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-600/20 border border-brand-600/40 text-brand-300 hover:bg-brand-600/30 text-xs transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            New Session
          </button>
        </div>
      </header>

      {/* ── Main ── */}
      <PanelGroup direction="horizontal" className="flex-1 overflow-hidden">
        {/* ── Left: Chat ── */}
        <Panel defaultSize={32} minSize={24} maxSize={45}>
          <div className="h-full flex flex-col border-r border-surface-border">
            <div className="shrink-0 px-4 py-2.5 border-b border-surface-border flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-brand-400" />
              <span className="text-xs font-medium text-brand-300 uppercase tracking-wider">
                Chat
              </span>
            </div>

            <MessageList />

            <div className="shrink-0 p-3 border-t border-surface-border">
              <ChatInput />
            </div>
          </div>
        </Panel>

        <PanelResizeHandle className="w-1 bg-surface-border hover:bg-brand-600/40 transition-colors cursor-col-resize" />

        {/* ── Right: Output ── */}
        <Panel defaultSize={68} minSize={40}>
          <div className="h-full flex flex-col">
            {/* Tab bar */}
            <div className="shrink-0 flex items-center gap-1 px-4 py-2 border-b border-surface-border">
              {TABS.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    activeTab === tab.id
                      ? "bg-brand-600/30 text-brand-200 border border-brand-600/40"
                      : "text-brand-500 hover:text-brand-300 hover:bg-brand-900/40"
                  }`}
                >
                  {tab.icon}
                  {tab.label}
                </button>
              ))}

              {/* Result metadata */}
              {lastResult && (
                <div className="ml-auto flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded-full text-xs bg-brand-900/60 border border-brand-700/40 text-brand-400">
                    {lastResult.visualization_type}
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-xs bg-brand-900/60 border border-brand-700/40 text-brand-400">
                    {lastResult.query_type}
                  </span>
                </div>
              )}
            </div>

            {/* Tab content */}
            <div className="flex-1 overflow-hidden">
              {activeTab === "visualization" && (
                <VisualizationPanel
                  result={lastResult}
                  isLoading={isLoading}
                />
              )}

              {activeTab === "reasoning" && (
                <ReasoningTrace
                  steps={reasoningSteps}
                  agentEvents={agentEvents}
                  isLoading={isLoading}
                />
              )}

              {activeTab === "code" && (
                <div className="h-full bg-surface-card/50 font-mono">
                  <CodeViewer code={lastCode} language="python" />
                </div>
              )}
            </div>
          </div>
        </Panel>
      </PanelGroup>
    </div>
  );
}