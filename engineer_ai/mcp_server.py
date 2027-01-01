"""MCP adapter exposing deterministic ENGINEER AI calculations to OpenWorker."""
from __future__ import annotations

from typing import Any

from .verification import VerificationError, verify_calculation_result

from .calculations import (
    CalculationError,
    calculate_gear_output,
    calculate_motor_torque,
    calculate_solid_shaft_torsional_stress,
    calculate_solid_shaft_combined_stress,
    calculate_required_solid_shaft_diameter,
)


def _verified_result(tool_name: str, inputs: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """Fail closed before an MCP calculation result leaves the server."""
    if payload.get("status") != "calculated_not_independently_approved":
        return payload
    try:
        verification = verify_calculation_result(tool_name, inputs, payload)
    except VerificationError as exc:
        return {
            "status": "verification_failed",
            "error": str(exc),
            "tool": tool_name,
            "result_released": False,
        }
    return {**payload, "verification": verification}


def build_server():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError("Install ENGINEER AI with: pip install -e '.[mcp]'") from exc

    server = FastMCP(
        "engineer-ai-calculations",
        instructions=(
            "ENGINEER AI deterministic calculation tools. CRITICAL UNIT CONTRACT: pass every numeric value exactly in the unit stated by its parameter name and description. Do not convert N·m to N·mm or kW to W. For parameters ending _nm, the input is N·m, not N·mm. For _mm, input is mm. For _mpa, input is MPa. Supply explicit inputs; never "
            "invent missing values. Report equations, assumptions and limitations. "
            "A calculated result is not an engineering approval or permission to operate equipment."
        ),
    )

    @server.tool()
    def motor_shaft_torque(power_kw: float, speed_rpm: float) -> dict[str, Any]:
        """Calculate nominal motor shaft torque. power_kw MUST be kW and speed_rpm MUST be rpm. Do not convert kW to W."""
        try:
            return _verified_result("motor_shaft_torque", {"power_kw": power_kw, "speed_rpm": speed_rpm}, calculate_motor_torque(power_kw, speed_rpm))
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def gearbox_output(
        input_power_kw: float,
        input_speed_rpm: float,
        ratio: float,
        efficiency: float,
    ) -> dict[str, Any]:
        """Calculate gearbox output. input_power_kw is kW, input_speed_rpm is rpm, ratio is dimensionless and efficiency is 0..1. Do not convert kW to W."""
        try:
            return _verified_result("gearbox_output", {"input_power_kw": input_power_kw, "input_speed_rpm": input_speed_rpm, "ratio": ratio, "efficiency": efficiency}, calculate_gear_output(input_power_kw, input_speed_rpm, ratio, efficiency))
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def solid_shaft_torsional_stress(torque_nm: float, diameter_mm: float) -> dict[str, Any]:
        """Calculate elastic torsional shear stress for a solid circular shaft. torque_nm MUST be N·m (not N·mm); diameter_mm MUST be mm. Do not convert N·m to N·mm."""
        try:
            return _verified_result("solid_shaft_torsional_stress", {"torque_nm": torque_nm, "diameter_mm": diameter_mm}, calculate_solid_shaft_torsional_stress(torque_nm, diameter_mm))
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def solid_shaft_combined_stress(
        bending_moment_nm: float,
        torque_nm: float,
        diameter_mm: float,
        yield_strength_mpa: float,
    ) -> dict[str, Any]:
        """Calculate nominal von Mises stress and yield safety factor. bending_moment_nm and torque_nm MUST both be N·m (not N·mm); diameter_mm is mm; yield_strength_mpa is MPa. Do not convert moments to N·mm.
        Returns a deterministic report_markdown field generated from validated inputs and calculation outputs. Quote that report verbatim; do not recalculate or silently change its values.
        """
        try:
            inputs = {
                "bending_moment_nm": bending_moment_nm,
                "torque_nm": torque_nm,
                "diameter_mm": diameter_mm,
                "yield_strength_mpa": yield_strength_mpa,
            }
            payload = calculate_solid_shaft_combined_stress(
                bending_moment_nm, torque_nm, diameter_mm, yield_strength_mpa
            )
            return _verified_result("solid_shaft_combined_stress", inputs, payload)
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def required_solid_shaft_diameter(
        bending_moment_nm: float,
        torque_nm: float,
        yield_strength_mpa: float,
        target_safety_factor: float,
    ) -> dict[str, Any]:
        """Estimate theoretical solid-shaft diameter. bending_moment_nm and torque_nm MUST both be N·m (not N·mm); yield_strength_mpa is MPa; target_safety_factor is dimensionless. Do not convert moments to N·mm."""
        try:
            inputs = {
                "bending_moment_nm": bending_moment_nm,
                "torque_nm": torque_nm,
                "yield_strength_mpa": yield_strength_mpa,
                "target_safety_factor": target_safety_factor,
            }
            payload = calculate_required_solid_shaft_diameter(
                bending_moment_nm, torque_nm, yield_strength_mpa, target_safety_factor
            )
            return _verified_result("required_solid_shaft_diameter", inputs, payload)
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    return server


def main() -> None:
    build_server().run(transport="stdio")


if __name__ == "__main__":
    main()
