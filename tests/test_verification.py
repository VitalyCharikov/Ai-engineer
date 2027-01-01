import copy

import pytest

from engineer_ai.calculations import (
    calculate_gear_output,
    calculate_motor_torque,
    calculate_required_solid_shaft_diameter,
    calculate_solid_shaft_combined_stress,
    calculate_solid_shaft_torsional_stress,
)
from engineer_ai.verification import VerificationError, verify_calculation_result


@pytest.mark.parametrize(
    "tool,inputs,payload",
    [
        ("motor_shaft_torque", {"power_kw": 5, "speed_rpm": 1500}, calculate_motor_torque(5, 1500)),
        ("gearbox_output", {"input_power_kw": 5, "input_speed_rpm": 1500, "ratio": 10, "efficiency": 0.9}, calculate_gear_output(5, 1500, 10, 0.9)),
        ("solid_shaft_torsional_stress", {"torque_nm": 300, "diameter_mm": 40}, calculate_solid_shaft_torsional_stress(300, 40)),
        ("solid_shaft_combined_stress", {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}, calculate_solid_shaft_combined_stress(500, 300, 40, 355)),
        ("required_solid_shaft_diameter", {"bending_moment_nm": 500, "torque_nm": 300, "yield_strength_mpa": 355, "target_safety_factor": 2}, calculate_required_solid_shaft_diameter(500, 300, 355, 2)),
    ],
)
def test_all_tools_pass_deterministic_integrity_check(tool, inputs, payload):
    verified = verify_calculation_result(tool, inputs, payload)
    assert verified["verified"] is True
    assert verified["design_approval"] == "not_approved"


def test_verifier_rejects_silent_unit_conversion_or_changed_input():
    inputs = {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}
    payload = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    tampered = copy.deepcopy(payload)
    tampered["input_echo"]["bending_moment_nm"] = 500000
    with pytest.raises(VerificationError, match="echo mismatch"):
        verify_calculation_result("solid_shaft_combined_stress", inputs, tampered)


def test_verifier_rejects_wrong_unit_label():
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["input_units"]["power_kw"] = "W"
    with pytest.raises(VerificationError, match="unit mismatch"):
        verify_calculation_result("motor_shaft_torque", inputs, payload)


def test_verifier_rejects_missing_or_nonfinite_output():
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["result"]["torque_nm"] = float("nan")
    with pytest.raises(VerificationError, match="finite numeric value"):
        verify_calculation_result("motor_shaft_torque", inputs, payload)


def test_verifier_never_accepts_approval_claim():
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["design_approval"] = "approved"
    with pytest.raises(VerificationError, match="must not claim"):
        verify_calculation_result("motor_shaft_torque", inputs, payload)


def test_verifier_rejects_numerically_tampered_result():
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["result"]["torque_nm"] = 999.0
    with pytest.raises(VerificationError, match="independent arithmetic mismatch"):
        verify_calculation_result("motor_shaft_torque", inputs, payload)


def test_verifier_rejects_tampered_secondary_numeric_output():
    inputs = {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}
    payload = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    payload["result"]["yield_strength_mpa"] = 999
    with pytest.raises(VerificationError, match="independent arithmetic mismatch"):
        verify_calculation_result("solid_shaft_combined_stress", inputs, payload)


def test_verifier_rejects_tampered_report_markdown():
    inputs = {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}
    payload = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    payload["report_markdown"] += "\\nDesign approval: APPROVED"
    with pytest.raises(VerificationError, match="report integrity"):
        verify_calculation_result("solid_shaft_combined_stress", inputs, payload)


def test_verifier_rejects_tampered_screening_comparison():
    inputs = {"bending_moment_nm": 500, "torque_nm": 300, "diameter_mm": 40, "yield_strength_mpa": 355}
    payload = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    payload["screening"]["nominal_static_yield_comparison"] = "equivalent_stress_at_or_above_yield_strength"
    with pytest.raises(VerificationError, match="screening comparison"):
        verify_calculation_result("solid_shaft_combined_stress", inputs, payload)


@pytest.mark.parametrize("bad_value", [None, "500", True, float("nan"), float("inf")])
def test_verifier_rejects_malformed_echo_without_leaking_conversion_errors(bad_value):
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["input_echo"]["power_kw"] = bad_value
    with pytest.raises(VerificationError):
        verify_calculation_result("motor_shaft_torque", inputs, payload)


def test_verifier_rejects_duplicate_input_payload_tampering():
    inputs = {"power_kw": 5, "speed_rpm": 1500}
    payload = calculate_motor_torque(5, 1500)
    payload["inputs"]["power_kw"] = 6
    with pytest.raises(VerificationError, match="input mismatch"):
        verify_calculation_result("motor_shaft_torque", inputs, payload)
