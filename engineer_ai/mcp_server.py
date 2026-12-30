"""MCP adapter exposing deterministic ENGINEER AI calculations to OpenWorker."""

from __future__ import annotations

import json
import sys
from typing import Any

from .calculations import CalculationError, calculate_gear_output, calculate_motor_torque


def build_server():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError("Install ENGINEER AI with: pip install -e '.[mcp]'") from exc

    mcp = FastMCP(
        "engineer-ai-calculations",
        instructions=(
            "ENGINEER AI deterministic calculation tools. Supply explicit inputs; never "
            "invent missing values. Report equations, assumptions and limitations. "
            "A calculated result is not an engineering approval or permission to operate equipment."
        ),
    )

    @mcp.tool()
    def motor_shaft_torque(power_kw: float, speed_rpm: float) -> dict[str, Any]:
        """Calculate nominal motor shaft torque from mechanical output power and speed."""
        try:
            return calculate_motor_torque(power_kw, speed_rpm)
        except CalculationError as exc:
            return {"e