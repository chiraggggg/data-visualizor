"use client";

import { useEffect, useRef, useState } from "react";
import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  theme: "dark",
  themeVariables: {
    background: "transparent",
    primaryColor: "#6d5acd",
    primaryTextColor: "#e2e8f0",
    primaryBorderColor: "#4a3f8a",
    lineColor: "#6d5acd",
    secondaryColor: "#1e1b4b",
    tertiaryColor: "#0f0e1a",
    edgeLabelBackground: "#1e1b4b",
    fontFamily: "Inter, sans-serif",
  },
  flowchart: { curve: "basis", htmlLabels: true },
  securityLevel: "loose",
});

interface MermaidDiagramProps {
  code: string;
  title?: string;
}

export default function MermaidDiagram({ code, title }: MermaidDiagramProps) {
  const ref = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ref.current || !code) return;

    const id = `mermaid-${Math.random().toString(36).slice(2)}`;

    mermaid
      .render(id, code)
      .then(({ svg }) => {
        if (ref.current) {
          ref.current.innerHTML = svg;
          setError(null);
        }
      })
      .catch((err) => {
        setError(String(err));
      });
  }, [code]);

  if (error) {
    return (
      <div className="p-4 rounded-lg bg-red-950/40 border border-red-800/50 text-red-300 text-sm font-mono">
        <p className="font-semibold mb-1">Diagram render error:</p>
        <pre className="whitespace-pre-wrap">{error}</pre>
        <pre className="mt-2 text-red-400/70 text-xs">{code}</pre>
      </div>
    );
  }

  return (
    <div className="w-full overflow-auto">
      {title && (
        <p className="text-center text-sm text-brand-300 mb-3 font-medium">
          {title}
        </p>
      )}
      <div
        ref={ref}
        className="mermaid flex justify-center items-center min-h-32"
      />
    </div>
  );
}