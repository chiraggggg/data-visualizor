"use client";

import { AnimatePresence, motion } from "framer-motion";
import dynamic from "next/dynamic";
import MermaidDiagram from "./MermaidDiagram";
import type { VisualizationResponse } from "@/lib/api";

const PlotlyChart = dynamic(() => import("./PlotlyChart"), { ssr: false });

interface Props {
  result: VisualizationResponse | null;
  isLoading: boolean;
}

export default function VisualizationPanel({ result, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-4">
        <div className="relative w-16 h-16">
          <div className="absolute inset-0 rounded-full border-2 border-brand-500/30 animate-ping" />
          <div className="absolute inset-2 rounded-full border-2 border-brand-400/60 animate-spin" />
          <div className="absolute inset-4 rounded-full bg-brand-500/40 animate-pulse" />
        </div>
        <p className="text-brand-300 text-sm animate-pulse">
          Agents working…
        </p>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-3 text-center px-8">
        <div className="w-20 h-20 rounded-2xl bg-brand-900/40 border border-brand-700/30 flex items-center justify-center text-4xl">
          📊
        </div>
        <p className="text-brand-200 font-medium">
          Ask anything to visualize
        </p>
        <p className="text-brand-400 text-sm max-w-xs">
          Math functions, processes, data analysis, workflows — the AI will
          pick the best chart automatically.
        </p>
      </div>
    );
  }

  const { visualization_type, visualization_json } = result;
  const isMermaid =
    visualization_type === "mermaid" ||
    (visualization_json as { type?: string })?.type === "mermaid";

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={result.session_id + visualization_type}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -12 }}
        transition={{ duration: 0.3 }}
        className="w-full h-full p-4"
      >
        {isMermaid ? (
          <MermaidDiagram
            code={
              (visualization_json as { mermaid_code?: string })
                ?.mermaid_code ?? ""
            }
            title={
              (visualization_json as { title?: string })?.title
            }
          />
        ) : (
          <PlotlyChart
            figureJson={visualization_json}
            className="h-full"
          />
        )}
      </motion.div>
    </AnimatePresence>
  );
}