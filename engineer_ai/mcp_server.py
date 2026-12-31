"""MCP adapter exposing deterministic ENGINEER AI calculations to OpenWorker."""
from __future__ import annotations

from typing import Any

from .calculations import (
    CalculationError,
    calculate_gear_output,
    calculate_motor_torque,
    calculate_solid_shaft_torsional_stress,
    calculate_solid_shaft_combined_stress,
    calculate_required_solid_shaft_diameter,
)


def build_server():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError("Install ENGINEER AI with: pip install -e '.[mcp]'") from exc

    server = FastMCP(
        "engineer-ai-calculations",
        instructions=(
            "ENGINEER AI deterministic calculation tools. Supply explicit inputs; never "
            "invent missing values. Report equations, assumptions and limitations. "
            "A calculated result is not an engineering approval or permission to operate equipment."
        ),
    )

    @server.tool()
    def motor_shaft_torque(power_kw: float, speed_rpm: float) -> dict[str, Any]:
        """Calculate nominal motor shaft torque from mechanical output power and speed."""
        try:
            return calculate_motor_torque(power_kw, speed_rpm)
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def gearbox_output(
        input_power_kw: float,
        input_speed_rpm: float,
        ratio: float,
        efficiency: float,
    ) -> dict[str, Any]:
        """Calculate gearbox output speed, power and torque from explicit inputs."""
        try:
            return calculate_gear_output(input_power_kw, input_speed_rpm, ratio, efficiency)
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def solid_shaft_torsional_stress(torque_nm: float, diameter_mm: float) -> dict[str, Any]:
        """Calculate elastic torsional shear stress for a solid circular shaft."""
        try:
            return calculate_solid_shaft_torsional_stress(torque_nm, diameter_mm)
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def solid_shaft_combined_stress(
        bending_moment_nm: float,
        torque_nm: float,
        diameter_mm: float,
        yield_strength_mpa: float,
    ) -> dict[str, Any]:
        """Calculate nominal von Mises stress and yield safety factor for a solid round shaft."""
        try:
            return calculate_solid_shaft_combined_stress(
                bending_moment_nm, torque_nm, diameter_mm, yield_strength_mpa
            )
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    @server.tool()
    def required_solid_shaft_diameter(
        bending_moment_nm: float,
        torque_nm: float,
        yield_strength_mpa: float,
        target_safety_factor: float,
    ) -> dict[str, Any]:
        """Estimate theoretical solid-shaft diameter for static combined bending and torsion."""
        try:
            return calculate_required_solid_shaft_diameter(
                bending_moment_nm, torque_nm, yield_strength_mpa, target_safety_factor
            )
        except CalculationError as exc:
            return {"error": str(exc), "status": "invalid_input"}

    return server


def main() -> None:
    build_server().run(transport="stdio")


if __name__ == "__main__":
    main()
