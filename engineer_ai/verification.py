"""Deterministic integrity checks for ENGINEER AI calculation tool results.

This module verifies provenance, units, finite numeric outputs and approval state.
It deliberately does not ask a language model to certify its own calculations.
"""
from __future__ import annotations

import math
from typing import Any, Mapping


class VerificationError(ValueError):
    """Raised when a calculation result fails deterministic integrity checks."""


_TOOL_CONTRACTS: dict[str, tuple[dict[str, str], tuple[str, ...]]] = {
    "motor_shaft_torque": (
        {"power_kw": "kW", "speed_rpm": "rpm"},
        ("torque_nm",),
    ),
    "gearbox_output": (
        {"input_power_kw": "kW", "input_speed_rpm": "rpm", "ratio": "dimensionless", "efficiency": "fraction"},
        ("output_speed_rpm", "output_power_kw", "output_torque_nm"),
    ),
    "solid_shaft_torsional_stress": (
        {"torque_nm": "N·m", "diameter_mm": "mm"},
        ("maximum_torsional_shear_stress_mpa",),
    ),
    "solid_shaft_combined_stress": (
        {"bending_moment_nm": "N·m", "torque_nm": "N·m", "diameter_mm": "mm", "yield_strength_mpa": "MPa"},
        ("bending_stress_mpa", "torsional_shear_stress_mpa", "von_mises_equivalent_stress_mpa", "yield_safety_factor"),
    ),
    "required_solid_shaft_diameter": (
        {"bending_moment_nm": "N·m", "torque_nm": "N·m", "yield_strength_mpa": "MPa", "target_safety_factor": "dimensionless"},
        ("allowable_equivalent_stress_mpa", "minimum_theoretical_diameter_mm"),
    ),
}


def verify_calculation_result(
    tool_name: str,
    source_inputs: Mapping[str, Any],
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate exact input echo, unit contract and output arithmetic for one tool call."""
    if tool_name not in _TOOL_CONTRACTS:
        raise VerificationError(f"unsupported ENGINEER AI tool: {tool_name}")
    expected_units, required_outputs = _TOOL_CONTRACTS[tool_name]
    if not isinstance(payload, Mapping):
        raise VerificationError("tool payload must be an object")
    if payload.get("status") != "calculated_not_independently_approved":
        raise VerificationError("unexpected calculation status")
    expected_calculation = {
        "solid_shaft_combined_stress": "solid_shaft_combined_bending_torsion",
        "required_solid_shaft_diameter": "required_solid_shaft_diameter_combined_bending_torsion",
    }.get(tool_name, tool_name)
    if payload.get("calculation") != expected_calculation:
        raise VerificationError("calculation identity does not match invoked tool")

    echo = payload.get("input_echo")
    units = payload.get("input_units")
    if not isinstance(echo, Mapping) or not isinstance(units, Mapping):
        raise VerificationError("input_echo and input_units are required")
    if set(source_inputs) != set(expected_units):
        raise VerificationError("source input keys do not match tool contract")
    if set(echo) != set(expected_units) or set(units) != set(expected_units):
        raise VerificationError("echoed input keys do not match tool contract")
    for key, expected_unit in expected_units.items():
        source_value = source_inputs[key]
        echoed_value = echo[key]
        if isinstance(source_value, bool) or not isinstance(source_value, (int, float)):
            raise VerificationError(f"source input {key} is not numeric")
        if not math.isfinite(float(source_value)) or float(echoed_value) != float(source_value):
            raise VerificationError(f"input echo mismatch for {key}")
        if units[key] != expected_unit:
            raise VerificationError(f"unit mismatch for {key}: expected {expected_unit}")

    result = payload.get("result")
    if not isinstance(result, Mapping):
        raise VerificationError("result must be an object")
    for key in required_outputs:
        value = result.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise VerificationError(f"missing or invalid numeric output: {key}")

    # Recompute the published numeric outputs from the original source inputs.
    # These equations are intentionally duplicated here as an independent check.
    if tool_name == "motor_shaft_torque":
        expected = {"torque_nm": 9550.0 * float(source_inputs["power_kw"]) / float(source_inputs["speed_rpm"])}
    elif tool_name == "gearbox_output":
        n_out = float(source_inputs["input_speed_rpm"]) / float(source_inputs["ratio"])
        p_out = float(source_inputs["input_power_kw"]) * float(source_inputs["efficiency"])
        expected = {"output_speed_rpm": n_out, "output_power_kw": p_out, "output_torque_nm": 9550.0 * p_out / n_out}
    elif tool_name == "solid_shaft_torsional_stress":
        expected = {"maximum_torsional_shear_stress_mpa": 16000.0 * float(source_inputs["torque_nm"]) / (math.pi * float(source_inputs["diameter_mm"]) ** 3)}
    elif tool_name == "solid_shaft_combined_stress":
        m, t, d, re = (float(source_inputs[k]) for k in ("bending_moment_nm", "torque_nm", "diameter_mm", "yield_strength_mpa"))
        sigma_b = 32000.0 * m / (math.pi * d ** 3)
        tau = 16000.0 * t / (math.pi * d ** 3)
        vm = math.sqrt(sigma_b ** 2 + 3.0 * tau ** 2)
        expected = {"bending_stress_mpa": sigma_b, "torsional_shear_stress_mpa": tau, "von_mises_equivalent_stress_mpa": vm, "yield_safety_factor": re / vm}
    else:
        m, t, re, n = (float(source_inputs[k]) for k in ("bending_moment_nm", "torque_nm", "yield_strength_mpa", "target_safety_factor"))
        allowable = re / n
        diameter = (math.hypot(32000.0 * m, math.sqrt(3.0) * 16000.0 * t) / (math.pi * allowable)) ** (1.0 / 3.0)
        expected = {"allowable_equivalent_stress_mpa": allowable, "minimum_theoretical_diameter_mm": diameter}
    for key, expected_value in expected.items():
        if not math.isclose(float(result[key]), expected_value, rel_tol=1e-9, abs_tol=1e-9):
            raise VerificationError(f"independent arithmetic mismatch for {key}")

    if payload.get("design_approval") not in (None, "not_approved"):
        raise VerificationError("calculation payload must not claim design approval")
    if tool_name == "solid_shaft_combined_stress":
        screening = payload.get("screening")
        if not isinstance(screening, Mapping) or screening.get("design_approval") != "not_approved":
            raise VerificationError("combined-stress screening must explicitly remain not approved")
    return {
        "verified": True,
        "tool": tool_name,
        "input_echo": dict(echo),
        "input_units": dict(units),
        "checked_outputs": list(required_outputs),
        "design_approval": "not_approved",
    }
