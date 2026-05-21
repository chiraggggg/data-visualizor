"use client";

import dynamic from "next/dynamic";
import { useMemo } from "react";

// Dynamic import to avoid SSR issues with Plotly
const Plot = dynamic(() => import("react-plotly.js"), {
  ssr: false,
  loading: () => (
    <div className="flex items-center justify-center h-64 text-brand-400 animate-pulse">
      Rendering chart…
    </div>
  ),
});

interface PlotlyChartProps {
  figureJson: Record<string, unknown>;
  className?: string;
}

const darkLayout = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { color: "#c4c9d4", family: "Inter, sans-serif", size: 13 },
  xaxis: {
    gridcolor: "rgba(255,255,255,0.07)",
    zerolinecolor: "rgba(255,255,255,0.15)",
    tickfont: { color: "#8b92a5" },
  },
  yaxis: {
    gridcolor: "rgba(255,255,255,0.07)",
    zerolinecolor: "rgba(255,255,255,0.15)",
    tickfont: { color: "#8b92a5" },
  },
  legend: { bgcolor: "rgba(0,0,0,0)", font: { color: "#c4c9d4" } },
  margin: { t: 48, r: 24, b: 48, l: 56 },
};

export default function PlotlyChart({
  figureJson,
  className = "",
}: PlotlyChartProps) {
  const { data, layout, config } = useMemo(() => {
    const raw = figureJson as {
      data?: Plotly.Data[];
      layout?: Partial<Plotly.Layout>;
      config?: Partial<Plotly.Config>;
    };

    return {
      data: raw.data ?? [],
      layout: { ...darkLayout, ...(raw.layout ?? {}) },
      config: {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ["lasso2d", "select2d"],
        displaylogo: false,
        ...(raw.config ?? {}),
      },
    };
  }, [figureJson]);

  return (
    <div className={`w-full h-full min-h-64 ${className}`}>
      <Plot
        data={data}
        layout={layout}
        config={config}
        style={{ width: "100%", height: "100%" }}
        useResizeHandler
      />
    </div>
  );
}