"""
Debugger Agent
- Triggered when Coder Agent produces an error
- Analyzes the error + code and generates a fix
- Re-executes the fixed code (up to 3 attempts)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import structlog

from backend.agents.base_agent import AgentState, BaseAgent
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

_DEBUG_SYSTEM = """You are an expert Python debugger specializing in Plotly visualizations.
You will receive broken Python code and an error message.
Fix the code so it runs correctly.

Rules:
1. The last line MUST be: print(fig.to_json())
2. Do NOT use fig.show().
3. Use only: plotly, numpy, scipy, sympy, pandas, math, json, re.
4. Return ONLY the fixed Python code, no markdown, no explanation.
5. If the data is missing or empty, generate realistic sample data instead."""


class DebuggerAgent(BaseAgent):
    name = "debugger_agent"

    MAX_ATTEMPTS = 3

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()

    async def _fix_code(
        self, code: str, error: str, chart_data: dict[str, Any]
    ) -> str:
        """Ask LLM to fix the broken code."""
        user_msg = (
            f"Broken code:\n```python\n{code}\n```\n\n"
            f"Error:\n{error}\n\n"
            f"Chart data keys available: {list(chart_data.keys())}"
        )
        fixed = await self._llm.achat(
            messages=[
                {"role": "system", "content": _DEBUG_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.1,
            max_tokens=2048,
        )
        fixed = fixed.strip()
        if fixed.startswith("```"):
            lines = fixed.split("\n")
            fixed = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])
        return fixed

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

    def _execute(
        self, code: str, chart_data: dict[str, Any]
    ) -> tuple[str, str | None]:
        safe_data = self._sanitize_for_json(chart_data)
        json_str = json.dumps(safe_data, ensure_ascii=False)
        preamble = (
            "import json\n"
            f"chart_data = json.loads(r'''{json_str}''')\n"
        )
        full_code = preamble + code

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(full_code)
            tmp_path = f.name

        try:
            result = subprocess.run(
                [sys.executable, tmp_path],
                capture_output=True,
                text=True,
                timeout=30,
            )
            Path(tmp_path).unlink(missing_ok=True)
            if result.returncode != 0:
                return "", result.stderr[:1000]
            return result.stdout.strip(), None
        except subprocess.TimeoutExpired:
            Path(tmp_path).unlink(missing_ok=True)
            return "", "Timeout"
        except Exception as exc:
            Path(tmp_path).unlink(missing_ok=True)
            return "", str(exc)

    async def run(self, state: AgentState) -> dict[str, Any]:
        code = state.get("generated_code", "")
        error = state.get("error", "Unknown error")
        chart_data = state.get("chart_data", {})

        if not code:
            return {
                "error": "No code to debug.",
                "reasoning_steps": self._append_reasoning(state, "No code available."),
            }

        current_code = code
        current_error = error

        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            self.logger.info("debug_attempt", attempt=attempt)
            fixed_code = await self._fix_code(current_code, current_error, chart_data)
            stdout, new_error = self._execute(fixed_code, chart_data)

            if not new_error:
                try:
                    fig_json = json.loads(stdout)
                    self.logger.info("debugger_success", attempt=attempt)
                    return {
                        "generated_code": fixed_code,
                        "visualization_json": fig_json,
                        "error": None,
                        "reasoning_steps": self._append_reasoning(
                            state,
                            f"Fixed code on attempt {attempt}.",
                        ),
                    }
                except json.JSONDecodeError:
                    current_error = f"Invalid JSON: {stdout[:200]}"
            else:
                current_error = new_error

            current_code = fixed_code

        self.logger.error("debugger_exhausted", final_error=current_error)
        return {
            "generated_code": current_code,
            "error": f"Could not fix after {self.MAX_ATTEMPTS} attempts: {current_error}",
            "reasoning_steps": self._append_reasoning(
                state,
                f"Debugging exhausted after {self.MAX_ATTEMPTS} attempts.",
            ),
        }