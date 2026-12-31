"""Deterministic engineering calculations with explicit inputs and limitations."""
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
        "substitution": f"T = 9550 × {power:g} / {speed:g}",
        "result": {"torque_nm": torque},
        "assumptions": ["Power is mechanical shaft output power.", "Speed is rotational shaft speed."],
        "limitations": ["Does not establish motor suitability, overload capability, duty rating, or safety margin."],
    }


def calculate_gear_output(
    input_power_kw: float,
    input_speed_rpm: float,
    ratio: float,
    efficiency: float,
) -> dict[str, Any]:
    """Calculate gearbox output speed, power and torque for an explicit ratio and efficiency."""
    power = _positive_finite("input_power_kw", input_power_kw)
    speed = _positive_finite("input_speed_rpm", input_speed_rpm)
    reduction = _positive_finite("ratio", ratio)
    if isinstance(efficiency, bool) or not isinstance(efficiency, (int, float)):
        raise CalculationError("efficiency must be a number")
    eta = float(efficiency)
    if not math.isfinite(eta) or not 0 < eta <= 1:
        raise CalculationError("efficiency must be finite and greater than zero, and no greater than one")
    output_speed = speed / reduction
    output_power = power * eta
    output_torque = 9550.0 * output_power / output_speed
    return {
        "calculation": "gearbox_output",
        "status": "calculated_not_independently_approved",
        "inputs": {
            "input_power_kw": power,
            "input_speed_rpm": speed,
            "ratio": reduction,
            "efficiency": eta,
        },
        "equations": [
            "n_out = n_in / i",
            "P_out = P_in × η",
            "T_out [N·m] = 9550 × P_out [kW] / n_out [rpm]",
        ],
        "substitution": {
            "output_speed_rpm": f"{speed:g} / {reduction:g}",
            "output_power_kw": f"{power:g} × {eta:g}",
            "output_torque_nm": f"9550 × {output_power:g} / {output_speed:g}",
        },
        "result": {
            "output_speed_rpm": output_speed,
            "output_power_kw": output_power,
            "output_torque_nm": output_torque,
        },
        "assumptions": ["Ratio is input speed divided by output speed.", "Efficiency is total transmission efficiency."],
        "limitations": ["Does not verify gearbox thermal rating, service factor, peak torque, catalogue limits, or bearing life."],
    }
