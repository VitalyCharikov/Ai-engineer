"""Deterministic engineering calculations with explicit inputs and limitations."""
from __future__ import annotations

import math
from typing import Any


class CalculationError(ValueError):
    """Raised when an engineering input is missing or outside its valid domain."""


def _positive_finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalculationError(f"{name} must be a number")
    try:
        value = float(value)
    except (OverflowError, ValueError):
        raise CalculationError(f"{name} must be finite and greater than zero") from None
    if not math.isfinite(value) or value <= 0:
        raise CalculationError(f"{name} must be finite and greater than zero")
    return value


def _nonnegative_finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalculationError(f"{name} must be a number")
    try:
        value = float(value)
    except (OverflowError, ValueError):
        raise CalculationError(f"{name} must be finite and nonnegative") from None
    if not math.isfinite(value) or value < 0:
        raise CalculationError(f"{name} must be finite and nonnegative")
    return value


def _display_value(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def _with_deterministic_report(payload: dict[str, Any]) -> dict[str, Any]:
    """Attach a compact report to the combined shaft-stress result."""
    if payload.get("calculation") != "solid_shaft_combined_bending_torsion":
        return payload

    lines = [
        "ENGINEER AI — COMBINED SHAFT STRESS REPORT",
        "Status: CALCULATED, NOT INDEPENDENTLY APPROVED",
        "Verified tool inputs:",
    ]
    for name, value in payload["input_echo"].items():
        lines.append(f"- {name} = {_display_value(value)} {payload['input_units'][name]}")
    lines.append("Calculated results:")
    for name, value in payload["result"].items():
        unit = "MPa" if name.endswith("_mpa") else (
            "dimensionless" if name == "yield_safety_factor" else ""
        )
        lines.append(f"- {name} = {_display_value(value)} {unit}".rstrip())
    screening = payload["screening"]
    lines.extend([
        "Static yield screening:",
        f"- {screening['nominal_static_yield_comparison']}",
        "- Design approval: NOT APPROVED",
        "Required follow-up checks:",
    ])
    lines.extend(f"- {item}" for item in screening["required_follow_up_checks"])
    lines.append("Assumptions:")
    lines.extend(f"- {item}" for item in payload["assumptions"])
    lines.append("Limitations:")
    lines.extend(f"- {item}" for item in payload["limitations"])
    return {**payload, "report_markdown": "\n".join(lines)}


def calculate_motor_torque(power_kw: float, speed_rpm: float) -> dict[str, Any]:
    """Calculate nominal shaft torque from mechanical power and rotational speed."""
    power = _positive_finite("power_kw", power_kw)
    speed = _positive_finite("speed_rpm", speed_rpm)
    torque = 9550.0 * power / speed
    if not math.isfinite(torque):
        raise CalculationError("calculated torque is outside the finite numeric range")
    return _with_deterministic_report({
        "calculation": "motor_shaft_torque",
        "status": "calculated_not_independently_approved",
        "inputs": {"power_kw": power, "speed_rpm": speed},
        "input_echo": {"power_kw": power, "speed_rpm": speed},
        "input_units": {"power_kw": "kW", "speed_rpm": "rpm"},
        "equation": "T [N·m] = 9550 × P [kW] / n [rpm]",
        "substitution": f"T = 9550 × {power:g} / {speed:g}",
        "result": {"torque_nm": torque},
        "assumptions": ["Power is mechanical shaft output power.", "Speed is rotational shaft speed."],
        "limitations": ["Does not establish motor suitability, overload capability, duty rating, or safety margin."],
    })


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
    try:
        eta = float(efficiency)
    except (OverflowError, ValueError):
        raise CalculationError("efficiency must be finite and greater than zero, and no greater than one") from None
    if not math.isfinite(eta) or not 0 < eta <= 1:
        raise CalculationError("efficiency must be finite and greater than zero, and no greater than one")
    output_speed = speed / reduction
    output_power = power * eta
    output_torque = 9550.0 * output_power / output_speed
    if not all(math.isfinite(value) for value in (output_speed, output_power, output_torque)):
        raise CalculationError("calculated gearbox output is outside the finite numeric range")
    return _with_deterministic_report({
        "calculation": "gearbox_output",
        "status": "calculated_not_independently_approved",
        "inputs": {
            "input_power_kw": power,
            "input_speed_rpm": speed,
            "ratio": reduction,
            "efficiency": eta,
        },
        "input_echo": {
            "input_power_kw": power,
            "input_speed_rpm": speed,
            "ratio": reduction,
            "efficiency": eta,
        },
        "input_units": {"input_power_kw": "kW", "input_speed_rpm": "rpm", "ratio": "dimensionless", "efficiency": "fraction"},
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
    })



def calculate_solid_shaft_torsional_stress(torque_nm: float, diameter_mm: float) -> dict[str, Any]:
    """Calculate maximum elastic torsional shear stress in a solid circular shaft."""
    torque = _positive_finite("torque_nm", torque_nm)
    diameter = _positive_finite("diameter_mm", diameter_mm)
    try:
        diameter_cubed = diameter**3
    except OverflowError:
        raise CalculationError("shaft diameter is outside the supported numeric range") from None
    if not math.isfinite(diameter_cubed) or diameter_cubed <= 0:
        raise CalculationError("shaft diameter is outside the supported numeric range")
    stress_mpa = 16_000.0 * torque / (math.pi * diameter_cubed)
    if not math.isfinite(stress_mpa) or stress_mpa <= 0:
        raise CalculationError("calculated torsional stress is outside the finite numeric range")
    return _with_deterministic_report({
        "calculation": "solid_shaft_torsional_stress",
        "status": "calculated_not_independently_approved",
        "inputs": {"torque_nm": torque, "diameter_mm": diameter},
        "input_echo": {"torque_nm": torque, "diameter_mm": diameter},
        "input_units": {"torque_nm": "N·m", "diameter_mm": "mm"},
        "equation": "τ_max [MPa] = 16 × T [N·m] × 1000 / (π × d [mm]^3)",
        "substitution": f"τ_max = 16000 × {torque:g} / (π × {diameter:g}^3)",
        "result": {"maximum_torsional_shear_stress_mpa": stress_mpa},
        "assumptions": [
            "Shaft is solid and circular with constant diameter.",
            "Loading is pure torsion and the elastic torsion formula applies.",
            "Torque is a magnitude; stress concentrations and dynamic effects are excluded.",
        ],
        "limitations": [
            "Does not assess bending, combined loading, fatigue, keyways, shoulders, material strength, or design safety factor."
        ],
    })



def calculate_solid_shaft_combined_stress(
    bending_moment_nm: float,
    torque_nm: float,
    diameter_mm: float,
    yield_strength_mpa: float,
) -> dict[str, Any]:
    """Calculate nominal von Mises stress and yield safety factor for a solid round shaft."""
    bending = _nonnegative_finite("bending_moment_nm", bending_moment_nm)
    torque = _nonnegative_finite("torque_nm", torque_nm)
    if bending == 0 and torque == 0:
        raise CalculationError("bending_moment_nm and torque_nm cannot both be zero")
    diameter = _positive_finite("diameter_mm", diameter_mm)
    yield_strength = _positive_finite("yield_strength_mpa", yield_strength_mpa)

    try:
        diameter_cubed = diameter**3
    except OverflowError:
        raise CalculationError("shaft diameter is outside the supported numeric range") from None
    if not math.isfinite(diameter_cubed) or diameter_cubed <= 0:
        raise CalculationError("shaft diameter is outside the supported numeric range")
    denominator = math.pi * diameter_cubed
    bending_stress = 32_000.0 * bending / denominator
    torsional_stress = 16_000.0 * torque / denominator
    equivalent_stress = math.hypot(bending_stress, math.sqrt(3.0) * torsional_stress)
    if not all(math.isfinite(v) for v in (bending_stress, torsional_stress, equivalent_stress)) or equivalent_stress <= 0:
        raise CalculationError("calculated shaft stress is outside the finite numeric range")
    safety_factor = yield_strength / equivalent_stress
    if not math.isfinite(safety_factor):
        raise CalculationError("calculated safety factor is outside the finite numeric range")

    return _with_deterministic_report({
        "calculation": "solid_shaft_combined_bending_torsion",
        "status": "calculated_not_independently_approved",
        "inputs": {
            "bending_moment_nm": bending,
            "torque_nm": torque,
            "diameter_mm": diameter,
            "yield_strength_mpa": yield_strength,
        },
        "input_echo": {
            "bending_moment_nm": bending,
            "torque_nm": torque,
            "diameter_mm": diameter,
            "yield_strength_mpa": yield_strength,
        },
        "input_units": {"bending_moment_nm": "N·m", "torque_nm": "N·m", "diameter_mm": "mm", "yield_strength_mpa": "MPa"},
        "equations": {
            "bending_stress": "σ_b [MPa] = 32000 × M [N·m] / (π × d [mm]^3)",
            "torsional_stress": "τ [MPa] = 16000 × T [N·m] / (π × d [mm]^3)",
            "von_mises": "σ_vm = sqrt(σ_b^2 + 3 × τ^2)",
            "yield_safety_factor": "n = Re [MPa] / σ_vm [MPa]",
        },
        "result": {
            "bending_stress_mpa": bending_stress,
            "torsional_shear_stress_mpa": torsional_stress,
            "von_mises_equivalent_stress_mpa": equivalent_stress,
            "yield_strength_mpa": yield_strength,
            "yield_safety_factor": safety_factor,
        },
        "screening": {
            "nominal_static_yield_comparison": (
                "equivalent_stress_below_yield_strength"
                if safety_factor > 1
                else "equivalent_stress_at_or_above_yield_strength"
            ),
            "design_approval": "not_approved",
            "required_follow_up_checks": [
                "Confirm actual load spectrum, duty cycle, and peak/transient loads.",
                "Evaluate fatigue using verified material fatigue data and applicable criteria.",
                "Account for stress concentrations at keyways, shoulders, fillets, grooves, and fits.",
                "Check axial loading and any other simultaneous load components.",
                "Check shaft deflection, slope, bearing reactions, and alignment.",
                "Check critical speed, vibration, and dynamic effects where applicable.",
                "Check buckling if compressive axial load is present.",
                "Verify material grade, certified properties, temperature, and environment.",
                "Apply applicable design standards, company requirements, and manufacturing tolerances.",
            ],
        },
        "assumptions": [
            "Solid circular shaft with constant diameter.",
            "Nominal elastic stresses under static bending and torsion.",
            "Ductile material assessed using the von Mises yield criterion.",
            "Bending moment and torque are magnitudes at the same critical section.",
        ],
        "limitations": [
            "Does not assess fatigue, stress concentrations, keyways, shoulders, combined axial loading, deflection, buckling, shock loads, or standards-specific design factors.",
            "The yield safety factor is not a complete design approval or operating authorization.",
        ],
    })


def calculate_required_solid_shaft_diameter(
    bending_moment_nm: float,
    torque_nm: float,
    yield_strength_mpa: float,
    target_safety_factor: float,
) -> dict[str, Any]:
    """Estimate minimum solid-shaft diameter for nominal static combined bending and torsion."""
    bending = _nonnegative_finite("bending_moment_nm", bending_moment_nm)
    torque = _nonnegative_finite("torque_nm", torque_nm)
    if bending == 0 and torque == 0:
        raise CalculationError("bending_moment_nm and torque_nm cannot both be zero")
    yield_strength = _positive_finite("yield_strength_mpa", yield_strength_mpa)
    safety_factor = _positive_finite("target_safety_factor", target_safety_factor)

    allowable_stress = yield_strength / safety_factor
    if not math.isfinite(allowable_stress) or allowable_stress <= 0:
        raise CalculationError("allowable stress is outside the finite numeric range")
    equivalent_load = math.hypot(32_000.0 * bending, math.sqrt(3.0) * 16_000.0 * torque)
    diameter = (equivalent_load / (math.pi * allowable_stress)) ** (1.0 / 3.0)
    if not math.isfinite(diameter) or diameter <= 0:
        raise CalculationError("calculated shaft diameter is outside the finite numeric range")

    return _with_deterministic_report({
        "calculation": "required_solid_shaft_diameter_combined_bending_torsion",
        "status": "calculated_not_independently_approved",
        "inputs": {
            "bending_moment_nm": bending,
            "torque_nm": torque,
            "yield_strength_mpa": yield_strength,
            "target_safety_factor": safety_factor,
        },
        "input_echo": {
            "bending_moment_nm": bending,
            "torque_nm": torque,
            "yield_strength_mpa": yield_strength,
            "target_safety_factor": safety_factor,
        },
        "input_units": {"bending_moment_nm": "N·m", "torque_nm": "N·m", "yield_strength_mpa": "MPa", "target_safety_factor": "dimensionless"},
        "equation": "d [mm] = (sqrt((32000M)^2 + 3(16000T)^2) / (π × (Re/n)))^(1/3)",
        "result": {
            "allowable_equivalent_stress_mpa": allowable_stress,
            "minimum_theoretical_diameter_mm": diameter,
        },
        "assumptions": [
            "Solid circular shaft with constant diameter.",
            "Nominal static elastic bending and torsion.",
            "Ductile material assessed using the von Mises yield criterion.",
            "The supplied target safety factor is applied to material yield strength.",
        ],
        "limitations": [
            "This is a theoretical strength-only diameter, not a standard shaft sizing result.",
            "Does not include fatigue, stress concentrations, keyways, shoulders, deflection, critical speed, buckling, corrosion allowance, manufacturing tolerances, or standards-specific design factors.",
            "Select and verify a practical standard diameter only after checking all omitted failure modes and operating conditions.",
        ],
    })
