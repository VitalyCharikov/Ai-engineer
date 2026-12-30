"""End-to-end stdio MCP test for OpenWorker-compatible server transport."""

import asyncio
import json
import sys

import pytest

mcp = pytest.importorskip("mcp")
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def _exercise_server():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "engineer_ai.mcp_server"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            names = {tool.name for tool in listed.tools}
            assert names == {"motor_shaft_torque", "gearbox_output"}

            result = await session.call_tool(
                "gearbox_output",
                {
                    "input_power_kw": 15,
                    "input_speed_rpm": 1500,
                    "ratio": 30,
                    "efficiency": 0.95,
                },
            )
            payload = json.loads(result.content[0].text)
            assert payload["result"]["output_torque_nm"] == pytest.approx(2721.75)

            invalid = await se