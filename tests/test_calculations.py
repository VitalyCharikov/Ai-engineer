import math
import pytest

from engineer_ai.calculations import (
    CalculationError,
    calculate_gear_output,
    calculate_motor_torque,
    calculate_solid_shaft_torsional_stress,
    calculate_solid_shaft_combined_stress,
    calculate_required_solid_shaft_diameter,
)


def test_motor_torque_known_value():
    result = calculate_motor_torque(15, 1500)
    assert result["result"]["torque_nm"] == pytest.approx(95.5)
    assert result["status"] == "calculated_not_independently_approved"


def test_gearbox_output_known_value():
    result = calculate_gear_output(15, 1500, 30, 0.95)
    assert result["result"]["output_speed_rpm"] == pytest.approx(50)
    assert result["result"]["output_power_kw"] == pytest.approx(14.25)
    assert result["result"]["output_torque_nm"] == pytest.approx(2721.75)


@pytest.mark.parametrize("power,speed", [(0, 1500), (-1, 1500), (15, 0), (15, math.inf), (math.nan, 1500)])
def test_rejects_invalid_motor_inputs(power, speed):
    with pytest.raises(CalculationError):
        calculate_motor_torque(power, speed)


@pytest.mark.parametrize("efficiency", [0, -0.1, 1.01, math.nan, math.inf])
def test_rejects_invalid_efficiency(efficiency):
    with pytest.raises(CalculationError):
        calculate_gear_output(15, 1500, 30, efficiency)


def test_rejects_boolean_as_number():
    with pytest.raises(CalculationError):
        calculate_motor_torque(True, 1500)


def test_rejects_motor_integer_too_large_for_float():
    with pytest.raises(CalculationError):
        calculate_motor_torque(10**10000, 1500)


def test_rejects_motor_result_overflow():
    with pytest.raises(CalculationError):
        calculate_motor_torque(1e308, 1)


def test_rejects_gearbox_output_speed_overflow():
    with pytest.raises(CalculationError):
        calculate_gear_output(1, 1e308, 1e-308, 1)


def test_rejects_efficiency_integer_overflow():
    with pytest.raises(CalculationError):
        calculate_gear_output(1, 1500, 10, 10**10000)



def test_solid_shaft_torsional_stress_known_value():
    result = calculate_solid_shaft_torsional_stress(100, 50)
    assert result["result"]["maximum_torsional_shear_stress_mpa"] == pytest.approx(
        16_000 * 100 / (math.pi * 50**3)
    )
    assert result["status"] == "calculated_not_independently_approved"


@pytest.mark.parametrize("torque,diameter", [(0, 50), (-1, 50), (100, 0), (100, math.inf)])
def test_rejects_invalid_solid_shaft_inputs(torque, diameter):
    with pytest.raises(CalculationError):
        calculate_solid_shaft_torsional_stress(torque, diameter)


def test_solid_shaft_combined_bending_and_torsion_known_value():
    result = calculate_solid_shaft_combined_stress(
        bending_moment_nm=500,
        torque_nm=300,
        diameter_mm=40,
        yield_strength_mpa=355,
    )
    bending = 32_000 * 500 / (math.pi * 40**3)
    torsion = 16_000 * 300 / (math.pi * 40**3)
    equivalent = math.sqrt(bending**2 + 3 * torsion**2)
    assert result["result"]["bending_stress_mpa"] == pytest.approx(bending)
    assert result["result"]["torsional_shear_stress_mpa"] == pytest.approx(torsion)
    assert result["result"]["von_mises_equivalent_stress_mpa"] == pytest.approx(equivalent)
    assert result["result"]["yield_safety_factor"] == pytest.approx(355 / equivalent)


@pytest.mark.parametrize(
    "bending,torque,diameter,yield_strength",
    [(0, 0, 40, 355), (500, -1, 40, 355), (500, 300, 0, 355), (500, 300, 40, math.inf)],
)
def test_rejects_invalid_combined_shaft_inputs(bending, torque, diameter, yield_strength):
    with pytest.raises(CalculationError):
        calculate_solid_shaft_combined_stress(bending, torque, diameter, yield_strength)


def test_combined_shaft_allows_zero_bending_for_pure_torsion():
    result = calculate_solid_shaft_combined_stress(0, 300, 40, 355)
    assert result["result"]["bending_stress_mpa"] == 0
    assert result["result"]["torsional_shear_stress_mpa"] > 0


def test_required_solid_shaft_diameter_known_value():
    result = calculate_required_solid_shaft_diameter(500, 300, 355, 2.0)
    allowable = 355 / 2.0
    equivalent_load = math.hypot(32_000 * 500, math.sqrt(3) * 16_000 * 300)
    expected = (equivalent_load / (math.pi * allowable)) ** (1 / 3)
    assert result["result"]["allowable_equivalent_stress_mpa"] == pytest.approx(allowable)
    assert result["result"]["minimum_theoretical_diameter_mm"] == pytest.approx(expected)


@pytest.mark.parametrize(
    "bending,torque,yield_strength,safety_factor",
    [(0, 0, 355, 2), (500, -1, 355, 2), (500, 300, 0, 2), (500, 300, 355, 0)],
)
def test_rejects_invalid_required_shaft_diameter_inputs(bending, torque, yield_strength, safety_factor):
    with pytest.raises(CalculationError):
        calculate_required_solid_shaft_diameter(bending, torque, yield_strength, safety_factor)


@pytest.mark.parametrize("diameter", [1e-200, 1e200])
def test_rejects_shaft_diameter_outside_supported_numeric_range(diameter):
    with pytest.raises(CalculationError):
        calculate_solid_shaft_torsional_stress(100, diameter)


@pytest.mark.parametrize("diameter", [1e-200, 1e200])
def test_rejects_combined_shaft_diameter_outside_supported_numeric_range(diameter):
    with pytest.raises(CalculationError):
        calculate_solid_shaft_combined_stress(100, 100, diameter, 355)


def test_package_exports_all_calculation_functions():
    import engineer_ai

    expected = {
        "calculate_motor_torque",
        "calculate_gear_output",
        "calculate_solid_shaft_torsional_stress",
        "calculate_solid_shaft_combined_stress",
        "calculate_required_solid_shaft_diameter",
    }
    assert expected.issubset(set(engineer_ai.__all__))
    assert all(callable(getattr(engineer_ai, name)) for name in expected)


def test_combined_stress_includes_non_approval_screening_checklist():
    result = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    screening = result["screening"]
    assert screening["nominal_static_yield_comparison"] == "equivalent_stress_below_yield_strength"
    assert screening["design_approval"] == "not_approved"
    assert "Evaluate fatigue using verified material fatigue data and applicable criteria." in screening["required_follow_up_checks"]
    assert "Account for stress concentrations at keyways, shoulders, fillets, grooves, and fits." in screening["required_follow_up_checks"]


def test_combined_shaft_report_is_deterministic_and_preserves_input_units():
    result = calculate_solid_shaft_combined_stress(500, 300, 40, 355)
    report = result["report_markdown"]

    assert "bending_moment_nm = 500 N·m" in report
    assert "torque_nm = 300 N·m" in report
    assert "diameter_mm = 40 mm" in report
    assert "yield_strength_mpa = 355 MPa" in report
    assert "von_mises_equivalent_stress_mpa" in report
    assert "yield_safety_factor" in report
    for name, value in result["result"].items():
        assert f"{name} = {value:.6g}" in report
    assert "Design approval: NOT APPROVED" in report
    assert "Evaluate fatigue using verified material fatigue data" in report
    assert "Account for stress concentrations" in report
    assert result["status"] == "calculated_not_independently_approved"


def test_non_combined_calculations_do_not_add_unnecessary_report_duplication():
    result = calculate_motor_torque(5, 1500)
    assert "report_markdown" not in result
