from copy import deepcopy

import pytest

from engineer_ai.calculations import (
    calculate_gear_output,
    calculate_motor_torque,
    calculate_required_solid_shaft_diameter,
    calculate_solid_shaft_combined_stress,
    calculate_solid_shaft_torsional_stress,
)
from engineer_ai.mcp_server import _verified_result


CASES = [
    ("motor_shaft_torque", {"power_kw": 5, "speed_rpm": 1500}, lambda: calculate_motor_torque(5, 1500)),
    ("gearbox_output", {"input_power_kw": 5, "input_speed_rpm": 1500, "ratio": 10, "efficiency": .9}, lambda: calculate_gear_output(5, 1500, 10, .9)),
    ("solid_shaft_torsional_stress", {"torque_nm": 300, "diameter_mm": 40}, lambda: calculate_solid_shaft_torsional_stress(300, 40)),
    ("solid_shaft_combined_stress", {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}, lambda: calculate_solid_shaft_combined_stress(500, 300, 40, 355)),
    ("required_solid_shaft_diameter", {"bending_moment_nm": 500, "torque_nm": 300, "yield_strength_mpa": 355, "target_safety_factor": 2}, lambda: calculate_required_solid_shaft_diameter(500, 300, 355, 2)),
]


@pytest.mark.parametrize("tool,inputs,calculate", CASES)
def test_mcp_gate_attaches_successful_verification(tool, inputs, calculate):
    result = _verified_result(tool, inputs, calculate())
    assert result["verification"]["verified"] is True
    assert result["verification"]["tool"] == tool
    assert result["verification"]["design_approval"] == "not_approved"


@pytest.mark.parametrize("tool,inputs,calculate", CASES)
def test_mcp_gate_rejects_tampered_result(tool, inputs, calculate):
    payload = deepcopy(calculate())
    first_numeric = next(iter(payload["result"]))
    payload["result"][first_numeric] *= 1.01
    result = _verified_result(tool, inputs, payload)
    assert result["status"] == "verification_failed"
    assert result["result_released"] is False
    assert "verification" not in result


def test_mcp_gate_rejects_wrong_input_echo():
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["input_echo"]["power_kw"] = 5000
    result = _verified_result("motor_shaft_torque", inputs, payload)
    assert result["status"] == "verification_failed"
    assert result["result_released"] is False


def test_mcp_gate_preserves_invalid_input_response():
    payload = {"status": "invalid_input", "error": "power_kw must be positive"}
    assert _verified_result("motor_shaft_torque", {"power_kw": -1, "speed_rpm": 1500}, payload) == payload


def test_mcp_gate_rejects_tampered_report_and_fails_closed():
    inputs = {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}
    payload = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    payload["report_markdown"] += "\\nDesign approval: APPROVED"
    result = _verified_result("solid_shaft_combined_stress", inputs, payload)
    assert result["status"] == "verification_failed"
    assert result["result_released"] is False
