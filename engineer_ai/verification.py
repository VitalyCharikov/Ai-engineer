"""Deterministic integrity checks for ENGINEER AI calculation tool results."""
from __future__ import annotations

import math
from typing import Any, Mapping

from .calculations import _with_deterministic_report


class VerificationError(ValueError):
    """Raised when a calculation result fails deterministic integrity checks."""


_COMBINED_FOLLOW_UP_CHECKS = [
    "Confirm actual load spectrum, duty cycle, and peak/transient loads.",
    "Evaluate fatigue using verified material fatigue data and applicable criteria.",
    "Account for stress concentrations at keyways, shoulders, fillets, grooves, and fits.",
    "Check axial loading and any other simultaneous load components.",
    "Check shaft deflection, slope, bearing reactions, and alignment.",
    "Check critical speed, vibration, and dynamic effects where applicable.",
    "Check buckling if compressive axial load is present.",
    "Verify material grade, certified properties, temperature, and environment.",
    "Apply applicable design standards, company requirements, and manufacturing tolerances.",
]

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
        ("bending_stress_mpa", "torsional_shear_stress_mpa", "von_mises_equivalent_stress_mpa", "yield_strength_mpa", "yield_safety_factor"),
    ),
    "required_solid_shaft_diameter": (
        {"bending_moment_nm": "N·m", "torque_nm": "N·m", "yield_strength_mpa": "MPa", "target_safety_factor": "dimensionless"},
        ("allowable_equivalent_stress_mpa", "minimum_theoretical_diameter_mm"),
    ),
}


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise VerificationError(f"{label} must be a finite numeric value")
    try:
        converted = float(value)
    except (OverflowError, TypeError, ValueError):
        raise VerificationError(f"{label} must be a finite numeric value") from None
    if not math.isfinite(converted):
        raise VerificationError(f"{label} must be a finite numeric value")
    return converted


def verify_calculation_result(
    tool_name: str,
    source_inputs: Mapping[str, Any],
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate exact inputs, unit contract, every numeric output and report integrity."""
    if not isinstance(tool_name, str) or tool_name not in _TOOL_CONTRACTS:
        raise VerificationError(f"unsupported ENGINEER AI tool: {tool_name}")
    if not isinstance(source_inputs, Mapping):
        raise VerificationError("source inputs must be an object")
    if not isinstance(payload, Mapping):
        raise VerificationError("tool payload must be an object")
    if payload.get("status") != "calculated_not_independently_approved":
        raise VerificationError("unexpected calculation status")

    expected_units, required_outputs = _TOOL_CONTRACTS[tool_name]
    expected_calculation = {
        "solid_shaft_combined_stress": "solid_shaft_combined_bending_torsion",
        "required_solid_shaft_diameter": "required_solid_shaft_diameter_combined_bending_torsion",
    }.get(tool_name, tool_name)
    if payload.get("calculation") != expected_calculation:
        raise VerificationError("calculation identity does not match invoked tool")

    if set(source_inputs) != set(expected_units):
        raise VerificationError("source input keys do not match tool contract")
    source = {key: _number(source_inputs[key], f"source input {key}") for key in expected_units}

    positive_keys = {
        "motor_shaft_torque": ("power_kw", "speed_rpm"),
        "gearbox_output": ("input_power_kw", "input_speed_rpm", "ratio", "efficiency"),
        "solid_shaft_torsional_stress": ("torque_nm", "diameter_mm"),
        "solid_shaft_combined_stress": ("diameter_mm", "yield_strength_mpa"),
        "required_solid_shaft_diameter": ("yield_strength_mpa", "target_safety_factor"),
    }[tool_name]
    if any(source[key] <= 0 for key in positive_keys):
        raise VerificationError("source inputs are outside the calculation domain")
    if tool_name == "gearbox_output" and source["efficiency"] > 1:
        raise VerificationError("gearbox efficiency must not exceed one")
    if tool_name in ("solid_shaft_combined_stress", "required_solid_shaft_diameter"):
        if source["bending_moment_nm"] < 0 or source["torque_nm"] < 0:
            raise VerificationError("shaft moments and torque must be nonnegative")
        if source["bending_moment_nm"] == 0 and source["torque_nm"] == 0:
            raise VerificationError("bending moment and torque cannot both be zero")

    echo = payload.get("input_echo")
    inputs = payload.get("inputs")
    units = payload.get("input_units")
    if not isinstance(echo, Mapping) or not isinstance(inputs, Mapping) or not isinstance(units, Mapping):
        raise VerificationError("inputs, input_echo and input_units are required objects")
    if set(echo) != set(expected_units) or set(inputs) != set(expected_units) or set(units) != set(expected_units):
        raise VerificationError("input keys do not match tool contract")
    for key, expected_unit in expected_units.items():
        if _number(echo[key], f"input_echo.{key}") != source[key]:
            raise VerificationError(f"input echo mismatch for {key}")
        if _number(inputs[key], f"inputs.{key}") != source[key]:
            raise VerificationError(f"input mismatch for {key}")
        if units[key] != expected_unit:
            raise VerificationError(f"unit mismatch for {key}: expected {expected_unit}")

    result = payload.get("result")
    if not isinstance(result, Mapping) or set(result) != set(required_outputs):
        raise VerificationError("result keys do not match tool contract")
    observed = {key: _number(result[key], f"result.{key}") for key in required_outputs}

    # These equations are deliberately duplicated rather than calling the calculation functions.
    try:
        if tool_name == "motor_shaft_torque":
            expected = {"torque_nm": 9550.0 * source["power_kw"] / source["speed_rpm"]}
        elif tool_name == "gearbox_output":
            n_out = source["input_speed_rpm"] / source["ratio"]
            p_out = source["input_power_kw"] * source["efficiency"]
            expected = {"output_speed_rpm": n_out, "output_power_kw": p_out, "output_torque_nm": 9550.0 * p_out / n_out}
        elif tool_name == "solid_shaft_torsional_stress":
            expected = {"maximum_torsional_shear_stress_mpa": 16000.0 * source["torque_nm"] / (math.pi * source["diameter_mm"] ** 3)}
        elif tool_name == "solid_shaft_combined_stress":
            m, t, d, re = (source[k] for k in ("bending_moment_nm", "torque_nm", "diameter_mm", "yield_strength_mpa"))
            sigma_b = 32000.0 * m / (math.pi * d ** 3)
            tau = 16000.0 * t / (math.pi * d ** 3)
            vm = math.hypot(sigma_b, math.sqrt(3.0) * tau)
            expected = {"bending_stress_mpa": sigma_b, "torsional_shear_stress_mpa": tau, "von_mises_equivalent_stress_mpa": vm, "yield_strength_mpa": re, "yield_safety_factor": re / vm}
        else:
            m, t, re, n = (source[k] for k in ("bending_moment_nm", "torque_nm", "yield_strength_mpa", "target_safety_factor"))
            allowable = re / n
            diameter = (math.hypot(32000.0 * m, math.sqrt(3.0) * 16000.0 * t) / (math.pi * allowable)) ** (1.0 / 3.0)
            expected = {"allowable_equivalent_stress_mpa": allowable, "minimum_theoretical_diameter_mm": diameter}
    except (OverflowError, ValueError, ZeroDivisionError):
        raise VerificationError("source inputs cannot be independently recomputed") from None

    for key, expected_value in expected.items():
        if not math.isfinite(expected_value) or not math.isclose(observed[key], expected_value, rel_tol=1e-9, abs_tol=1e-9):
            raise VerificationError(f"independent arithmetic mismatch for {key}")

    if payload.get("design_approval") not in (None, "not_approved"):
        raise VerificationError("calculation payload must not claim design approval")
    if tool_name == "solid_shaft_combined_stress":
        screening = payload.get("screening")
        if not isinstance(screening, Mapping) or set(screening) != {"nominal_static_yield_comparison", "design_approval", "required_follow_up_checks"}:
            raise VerificationError("combined-stress screening fields do not match contract")
        expected_comparison = "equivalent_stress_below_yield_strength" if expected["yield_safety_factor"] > 1 else "equivalent_stress_at_or_above_yield_strength"
        if screening.get("nominal_static_yield_comparison") != expected_comparison:
            raise VerificationError("combined-stress screening comparison mismatch")
        if screening.get("design_approval") != "not_approved":
            raise VerificationError("combined-stress screening must explicitly remain not approved")
        if screening.get("required_follow_up_checks") != _COMBINED_FOLLOW_UP_CHECKS:
            raise VerificationError("combined-stress follow-up checklist mismatch")
        expected_report = _with_deterministic_report(dict(payload)).get("report_markdown")
        if payload.get("report_markdown") != expected_report:
            raise VerificationError("deterministic report integrity mismatch")
    elif "screening" in payload or "report_markdown" in payload:
        raise VerificationError("unexpected screening or report fields for this tool")

    return {
        "verified": True,
        "tool": tool_name,
        "input_echo": dict(echo),
        "input_units": dict(units),
        "checked_outputs": list(required_outputs),
        "design_approval": "not_approved",
    }
