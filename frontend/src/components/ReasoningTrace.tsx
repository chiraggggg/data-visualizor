"use client";

import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, Loader, AlertCircle } from "lucide-react";
import type { AgentEvent } from "@/store/session";

interface Props {
  steps: string[];
  agentEvents: AgentEvent[];
  isLoading: boolean;
}

const AGENT_ICONS: Record<string, string> = {
  supervisor: "🧠",
  web_research_agent: "🌐",
  embedding_agent: "🔢",
  retrieval_agent: "🔍",
  math_agent: "📐",
  process_agent: "🔄",
  chart_selector_agent: "📊",
  coder_agent: "💻",
  debugger_agent: "🐛",
  explainability_agent: "💡",
};

export default function ReasoningTrace({
  steps,
  agentEvents,
  isLoading,
}: Props) {
  const activeAgent = isLoading
    ? agentEvents.findLast((e) => e.event === "agent_started")?.agent
    : null;

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Active agent indicator */}
      <AnimatePresence>
        {activeAgent && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="px-4 py-2 bg-brand-900/50 border-b border-brand-700/30 flex items-center gap-2"
          >
            <Loader className="w-3.5 h-3.5 text-brand-400 animate-spin" />
            <span className="text-xs text-brand-300">
              {AGENT_ICONS[activeAgent] ?? "🤖"}{" "}
              <span className="font-medium">{activeAgent}</span> running…
            </span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Steps */}
      <div className="flex-1 overflow-y-auto p-4 space-y-2">
        {steps.length === 0 && !isLoading && (
          <p className="text-brand-500 text-sm text-center mt-8">
            Reasoning steps will appear here.
          </p>
        )}

        <AnimatePresence initial={false}>
          {steps.map((step, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.03 }}
              className="flex items-start gap-2.5 text-sm"
            >
              <CheckCircle className="w-4 h-4 text-brand-400 mt-0.5 shrink-0" />
              <span className="text-brand-200 leading-relaxed">{step}</span>
            </motion.div>
          ))}
        </AnimatePresence>

        {/* Agent event log */}
        {agentEvents.length > 0 && (
          <div className="mt-4 pt-4 border-t border-brand-800/40">
            <p className="text-xs text-brand-500 mb-2 uppercase tracking-wider">
              Agent Events
            </p>
            {agentEvents.slice(-20).map((evt, i) => (
              <div
                key={i}
                className="flex items-center gap-2 text-xs text-brand-400 py-0.5"
              >
                <span className="text-brand-600">
                  {new Date(evt.timestamp).toLocaleTimeString()}
                </span>
                <span>
                  {AGENT_ICONS[evt.agent ?? ""] ?? "•"} {evt.event}
                  {evt.agent ? ` (${evt.agent})` : ""}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}