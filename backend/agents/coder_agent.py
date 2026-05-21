"""
Coder Agent
- Generates Plotly Python code based on chart_data + visualization_type
- Executes code in a restricted subprocess sandbox
- Returns Plotly JSON figure spec for the frontend
"""

from __future__ import annotations

import ast
import json
import math
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Any

import structlog

from backend.agents.base_agent import AgentState, BaseAgent
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

_CODER_SYSTEM = """You are an expert Python data visualization developer.
Generate clean, executable Python code using Plotly to create the requested visualization.

Rules:
1. Use plotly.graph_objects (go) or plotly.express (px) — prefer go for full control.
2. The last line MUST be: print(fig.to_json())
3. Do NOT use fig.show() — only print(fig.to_json()).
4. Use only: plotly, numpy, scipy, sympy, pandas, math, json, re (standard libs).
5. Handle edge cases (empty data, NaN values).
6. Make charts beautiful: proper titles, axis labels, color schemes.
7. Return ONLY the Python code, no markdown fences, no explanation.

Data available in the `chart_data` dict (injected as a variable):
- chart_data["x"], chart_data["y"] for line/scatter
- chart_data["nodes"], chart_data["edges"] for network
- chart_data["mermaid_code"] for mermaid (skip plotly, return mermaid JSON)
- chart_data["title"], chart_data["x_label"], chart_data["y_label"]
"""


class CoderAgent(BaseAgent):
    name = "coder_agent"

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()

    def _sanitize_for_json(self, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: self._sanitize_for_json(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self._sanitize_for_json(v) for v in value]
        if isinstance(value, tuple):
            return [self._sanitize_for_json(v) for v in value]
        if isinstance(value, float):
            return value if math.isfinite(value) else None
        if isinstance(value, (int, str, bool)) or value is None:
            return value
        return str(value)

    async def _generate_code(
        self,
        query: str,
        chart_type: str,
        chart_data: dict[str, Any],
        config: dict[str, Any],
    ) -> str:
        """Ask LLM to generate Plotly code."""
        user_msg = (
            f"Query: {query}\n"
            f"Chart type: {chart_type}\n"
            f"Config: {json.dumps(config, indent=2)}\n"
            f"Chart data (summary): {json.dumps({k: str(v)[:200] for k, v in chart_data.items()}, indent=2)}"
        )

        code = await self._llm.achat(
            messages=[
                {"role": "system", "content": _CODER_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.2,
            max_tokens=2048,
        )

        # Strip markdown fences if present
        code = code.strip()
        if code.startswith("```"):
            lines = code.split("\n")
            code = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])

        return code

    def _execute_code(
        self, code: str, chart_data: dict[str, Any]
    ) -> tuple[str, str | None]:
        """
        Execute generated code in a subprocess sandbox.
        Returns (stdout, error_message).
        """
        # Inject chart_data as a safe JSON-loaded variable
        safe_data = self._sanitize_for_json(chart_data)
        json_str = json.dumps(safe_data, ensure_ascii=False)
        preamble = (
            "import json\n"
            f"chart_data = json.loads(r'''{json_str}''')\n"
        )
        full_code = preamble + code

        # Basic AST safety check — block dangerous imports
        try:
            tree = ast.parse(full_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name in {"os", "sys", "subprocess", "shutil", "socket"}:
                            return "", f"Blocked import: {alias.name}"
                elif isinstance(node, ast.ImportFrom):
                    if node.module in {"os", "sys", "subprocess", "shutil", "socket"}:
                        return "", f"Blocked import from: {node.module}"
        except SyntaxError as exc:
            return "", f"SyntaxError: {exc}"

        # Write to temp file and execute with UTF-8 encoding
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(full_code)
            tmp_path = f.name

        try:
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            result = subprocess.run(
                [sys.executable, tmp_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                env=env,
            )
            Path(tmp_path).unlink(missing_ok=True)

            if result.returncode != 0:
                return "", result.stderr[:1000]
            return result.stdout.strip(), None
        except subprocess.TimeoutExpired:
            Path(tmp_path).unlink(missing_ok=True)
            return "", "Execution timed out (30s)"
        except Exception as exc:
            Path(tmp_path).unlink(missing_ok=True)
            return "", str(exc)

    async def run(self, state: AgentState) -> dict[str, Any]:
        query = state["user_query"]
        chart_type = state.get("visualization_type", "line")
        chart_data = state.get("chart_data", {})
        config = state.get("visualization_config", {})

        # Mermaid diagrams don't need Plotly code
        if chart_type == "mermaid":
            return {
                "visualization_json": {
                    "type": "mermaid",
                    "mermaid_code": chart_data.get("mermaid_code", ""),
                    "title": chart_data.get("title", ""),
                },
                "generated_code": "# Mermaid diagram — no Plotly code needed",
                "reasoning_steps": self._append_reasoning(
                    state, "Mermaid diagram passed through directly."
                ),
            }

        # Generate code
        code = await self._generate_code(query, chart_type, chart_data, config)

        # Execute
        stdout, error = self._execute_code(code, chart_data)

        if error:
            self.logger.warning("code_execution_failed", error=error)
            return {
                "generated_code": code,
                "error": error,
                "reasoning_steps": self._append_reasoning(
                    state, f"Code execution failed: {error}"
                ),
            }

        # Parse Plotly JSON
        try:
            fig_json = json.loads(stdout)
        except json.JSONDecodeError:
            return {
                "generated_code": code,
                "error": f"Invalid JSON output: {stdout[:200]}",
                "reasoning_steps": self._append_reasoning(
                    state, "Failed to parse Plotly JSON output."
                ),
            }

        self.logger.info("coder_success", chart_type=chart_type)
        return {
            "generated_code": code,
            "visualization_json": fig_json,
            "error": None,
            "reasoning_steps": self._append_reasoning(
                state, f"Generated and executed {chart_type} chart code successfully."
            ),
        }