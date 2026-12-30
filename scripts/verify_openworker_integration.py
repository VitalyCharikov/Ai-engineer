#!/usr/bin/env python3
"""Verify ENGINEER AI persona bundles against an installed OpenWorker source tree.

Run with OpenWorker on PYTHONPATH, e.g.:
  PYTHONPATH=/path/to/openworker python scripts/verify_openworker_integration.py
This checks persona installation/consent defaults and the native board's assignment,
worker hand-off, verification and lead-acceptance state machine. It does not call an
LLM or claim that worker sessions have executed engineering analysis.
"""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import asyncio

from coworker.personas.registry import PersonaRegistry
from coworker.server.manager import SessionManager
from coworker.sessions import SessionRecord
from coworker.teams import Actor, Role, TeamStore

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = ROOT / "openworker" / "personas"
EXPECTED = {
    "engineer-ai-lead": "lead",
    "engineer-ai-drive": "worker",
    "engineer-ai-gear": "worker",
    "engineer-ai-strength": "worker",
    "engineer-ai-diagnostic": "worker",
    "engineer-ai-verification": "worker",
}


def verify_personas() -> None:
    with TemporaryDirectory(prefix="engineer-ai-personas-") as tmp:
        registry = PersonaRegistry(state_path=Path(tmp) / "state.json")
        installed: dict[str, dict] = {}
        for bundle in sorted(BUNDLES.iterdir()):
            for summary in registry.install_from_dir(bundle):
                installed[summary["id"]] = summary
        assert set(installed) == set(EXPECTED), sorted(installed)
        for persona_id, team in EXPECTED.items():
            agent = registry.agent(persona_id)
            assert agent.name == persona_id
            assert agent.team == team, (persona_id, agent.team)
            assert agent.system_prompt.strip()
            assert "engineer-ai" in installed[persona_id]["mcp"]
            # Third-party personas must not be enabled without explicit consent.
            assert not registry.is_enabled(perso...[truncated]