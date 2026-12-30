import math
import pytest

from engineer_ai.calculations import (
    CalculationError,
    calculate_gear_output,
    calculate_motor_torque,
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
