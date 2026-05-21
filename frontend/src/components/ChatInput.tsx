"use client";

import { useRef, useState, type KeyboardEvent } from "react";
import { Send, Loader2, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import { useSessionStore } from "@/store/session";
import { useVisualize } from "@/hooks/useVisualize";

const SUGGESTIONS = [
  "Plot sin(x) + cos(2x) from -2π to 2π",
  "Visualize a neural network training process",
  "Show the normal distribution with μ=0, σ=1",
  "Draw a flowchart for user authentication",
  "Compare bubble sort vs quicksort complexity",
  "Visualize the Fibonacci sequence as a spiral",
];

export default function ChatInput() {
  const [query, setQuery] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { isLoading } = useSessionStore();
  const { submit } = useVisualize();

  const handleSubmit = async () => {
    if (!query.trim() || isLoading) return;
    const q = query.trim();
    setQuery("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";
    await submit(q);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleInput = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  };

  return (
    <div className="flex flex-col gap-3">
      {/* Suggestions */}
      <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-none">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => setQuery(s)}
            className="shrink-0 px-3 py-1.5 rounded-full text-xs bg-brand-900/60 border border-brand-700/40 text-brand-300 hover:bg-brand-800/60 hover:text-brand-100 transition-colors"
          >
            {s}
          </button>
        ))}
      </div>

      {/* Input row */}
      <div className="glass rounded-2xl flex items-end gap-3 p-3">
        <Sparkles className="w-5 h-5 text-brand-400 mb-1 shrink-0" />

        <textarea
          ref={textareaRef}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          onInput={handleInput}
          placeholder="Ask anything to visualize… (Shift+Enter for newline)"
          rows={1}
          disabled={isLoading}
          className="flex-1 bg-transparent resize-none outline-none text-sm text-brand-100 placeholder:text-brand-500 leading-relaxed disabled:opacity-50"
        />

        <motion.button
          whileTap={{ scale: 0.92 }}
          onClick={handleSubmit}
          disabled={!query.trim() || isLoading}
          className="shrink-0 w-9 h-9 rounded-xl bg-brand-500 hover:bg-brand-400 disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center transition-colors"
        >
          {isLoading ? (
            <Loader2 className="w-4 h-4 text-white animate-spin" />
          ) : (
            <Send className="w-4 h-4 text-white" />
          )}
        </motion.button>
      </div>
    </div>
  );
}