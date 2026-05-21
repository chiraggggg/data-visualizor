"use client";

import { useState } from "react";
import { Copy, Check } from "lucide-react";
import { toast } from "sonner";

interface Props {
  code: string;
  language?: string;
}

export default function CodeViewer({ code, language = "python" }: Props) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopied(false), 2000);
  };

  if (!code) {
    return (
      <p className="text-brand-500 text-sm text-center mt-8">
        No generated code yet.
      </p>
    );
  }

  return (
    <div className="relative h-full">
      <button
        onClick={handleCopy}
        className="absolute top-3 right-3 z-10 p-1.5 rounded-md bg-brand-800/60 hover:bg-brand-700/60 transition-colors"
        title="Copy code"
      >
        {copied ? (
          <Check className="w-4 h-4 text-green-400" />
        ) : (
          <Copy className="w-4 h-4 text-brand-300" />
        )}
      </button>

      <pre className="h-full overflow-auto p-4 text-sm font-mono text-brand-100 leading-relaxed">
        <code>{code}</code>
      </pre>
    </div>
  );
}