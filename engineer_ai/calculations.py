"""Deterministic calculations. Inputs are SI-compatible; no catalogue assumptions."""

from __future__ import annotations

import math
from typing import Any


class CalculationError(ValueError):
    """Raised when an engineering input is missing or outside its valid domain."""


def _positive_finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalculationError(f"{name} must be a number")
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise CalculationError(f"{name} must be finite and greater than zero")
    return value


def calculate_motor_torque(power_kw: float, speed_rpm: float) -> dict[str, Any]:
    """Calculate nominal shaft torque from mechanical power and rotational speed."""
    power = _positive_finite("power_kw", power_kw)
    speed = _positive_finite("speed_rpm", speed_rpm)
    torque = 9550.0 * power / speed
    return {
        "calculation": "motor_shaft_torque",
        "status": "calculated_not_independently_approved",
        "inputs": {"power_kw": power, "speed_rpm": speed},
        "equation": "T [N·m] = 9550 × P [kW] / n [rpm]",
        "substitution"