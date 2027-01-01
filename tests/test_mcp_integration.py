"""End-to-end stdio MCP test for OpenWorker-compatible server transport."""
import asyncio
import json
import sys

import pytest

pytest.importorskip("mcp")
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def _exercise_server():
    params = StdioServerParameters(command=sys.executable, args=["-m", "engineer_ai.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            assert {tool.name for tool in listed.tools} == {"motor_shaft_torque", "gearbox_output", "solid_shaft_torsional_stress", "solid_shaft_combined_stress", "required_solid_shaft_diameter"}

            result = await session.call_tool(
                "gearbox_output",
                {"input_power_kw": 15, "input_speed_rpm": 1500, "ratio": 30, "efficiency": 0.95},
            )
            payload = json.loads(result.content[0].text)
            assert payload["result"]["output_torque_nm"] == pytest.approx(2721.75)
            assert payload["verification"]["verified"] is True
            assert payload["verification"]["tool"] == "gearbox_output"

            shaft = await session.call_tool(
                "solid_shaft_torsional_stress", {"torque_nm": 100, "diameter_mm": 50}
            )
            shaft_payload = json.loads(shaft.content[0].text)
            assert shaft_payload["result"]["maximum_torsional_shear_stress_mpa"] == pytest.approx(
                16_000 * 100 / (3.141592653589793 * 50**3)
            )
            assert shaft_payload["verification"]["verified"] is True
            assert shaft_payload["verification"]["tool"] == "solid_shaft_torsional_stress"

            combined = await session.call_tool(
                "solid_shaft_combined_stress",
                {
                    "bending_moment_nm": 500,
                    "torque_nm": 300,
                    "diameter_mm": 40,
                    "yield_strength_mpa": 355,
                },
            )
            combined_payload = json.loads(combined.content[0].text)
            assert combined_payload["result"]["yield_safety_factor"] > 0
            assert combined_payload["verification"]["verified"] is True
            assert combined_payload["verification"]["design_approval"] == "not_approved"
            assert "report_markdown" in combined_payload
            assert "Design approval: NOT APPROVED" in combined_payload["report_markdown"]
            assert combined_payload["input_echo"] == {
                "bending_moment_nm": 500.0,
                "torque_nm": 300.0,
                "diameter_mm": 40.0,
                "yield_strength_mpa": 355.0,
            }
            assert combined_payload["input_units"]["bending_moment_nm"] == "N·m"
            assert combined_payload["input_units"]["torque_nm"] == "N·m"

            sizing = await session.call_tool(
                "required_solid_shaft_diameter",
                {
                    "bending_moment_nm": 500,
                    "torque_nm": 300,
                    "yield_strength_mpa": 355,
                    "target_safety_factor": 2.0,
                },
            )
            sizing_payload = json.loads(sizing.content[0].text)
            assert sizing_payload["result"]["minimum_theoretical_diameter_mm"] > 0
            assert sizing_payload["verification"]["verified"] is True
            assert sizing_payload["verification"]["tool"] == "required_solid_shaft_diameter"

            motor = await session.call_tool(
                "motor_shaft_torque", {"power_kw": 5, "speed_rpm": 1500}
            )
            motor_payload = json.loads(motor.content[0].text)
            assert motor_payload["result"]["torque_nm"] == pytest.approx(31.8333333333)
            assert motor_payload["verification"]["verified"] is True
            assert motor_payload["verification"]["tool"] == "motor_shaft_torque"

            invalid = await session.call_tool("motor_shaft_torque", {"power_kw": -1, "speed_rpm": 1500})
            invalid_payload = json.loads(invalid.content[0].text)
            assert invalid_payload["status"] == "invalid_input"


def test_mcp_stdio_round_trip():
    asyncio.run(_exercise_server())


async def _check_tool_descriptions():
    params = StdioServerParameters(command=sys.executable, args=["-m", "engineer_ai.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            descriptions = {tool.name: (tool.description or "") for tool in listed.tools}
            assert "N·m (not N·mm)" in descriptions["solid_shaft_torsional_stress"]
            assert "N·m (not N·mm)" in descriptions["solid_shaft_combined_stress"]
            assert "Do not convert moments to N·mm" in descriptions["required_solid_shaft_diameter"]
            assert "report_markdown" in descriptions["solid_shaft_combined_stress"]


def test_mcp_tool_descriptions_state_strict_units():
    asyncio.run(_check_tool_descriptions())
