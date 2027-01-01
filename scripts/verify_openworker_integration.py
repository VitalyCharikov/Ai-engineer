#!/usr/bin/env python3
"""Verify ENGINEER AI persona bundles and native OpenWorker team plumbing.

This exercises persona installation, consent defaults, board lifecycle, real worker
session creation, assignment, and event-driven wake routing. The final model-turn
delivery boundary is captured, so this does not claim that an LLM completed analysis.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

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
            assert not registry.is_enabled(persona_id), persona_id
            assert set(installed[persona_id]["tools"]) == {"todo", "search"}, persona_id
            assert installed[persona_id]["mcp"] == ["engineer-ai"], persona_id
            assert installed[persona_id]["recommended_mode"] == "interactive", persona_id
            assert "verification.verified" in agent.system_prompt, persona_id
            assert "design_approval: not_approved" in agent.system_prompt, persona_id
            assert "Never describe a calculation as approved" in agent.system_prompt, persona_id
        print("PASS: 6 OpenWorker personas install, resolve, and remain disabled pending consent")


def verify_board_workflow() -> None:
    with TemporaryDirectory(prefix="engineer-ai-board-") as tmp:
        board = TeamStore(Path(tmp) / "board.sqlite")
        try:
            lead = Actor("lead-session", Role.LEAD, persona="engineer-ai-lead")
            workers = {
                key: Actor(f"{key}-session", Role.WORKER, persona=f"engineer-ai-{key}")
                for key in ("drive", "gear", "strength", "diagnostic", "verification")
            }
            source_ids: list[int] = []
            for key in ("drive", "gear", "strength", "diagnostic"):
                item = board.create_item(
                    "engineering-case", lead,
                    title=f"{key.title()} assessment",
                    criteria="Document inputs, units, assumptions, evidence and limitations.",
                )
                board.assign("engineering-case", lead, item["id"], workers[key].id)
                board.transition("engineering-case", workers[key], item["id"], "in_progress")
                board.comment("engineering-case", workers[key], item["id"],
                              f"{key} analysis completed; evidence and limitations recorded.")
                board.transition("engineering-case", workers[key], item["id"], "review")
                source_ids.append(item["id"])

            verify = board.create_item(
                "engineering-case", lead,
                title="Independent verification of specialist findings",
                criteria="Independently check all source items, units, arithmetic, assumptions and unresolved risks.",
                verifies=source_ids[0],
            )
            board.assign("engineering-case", lead, verify["id"], workers["verification"].id)
            board.transition("engineering-case", workers["verification"], verify["id"], "in_progress")
            board.comment("engineering-case", workers["verification"], verify["id"],
                          "Verification pass recorded; no result is accepted without source evidence.")
            board.transition("engineering-case", workers["verification"], verify["id"], "review")
            for item_id in source_ids + [verify["id"]]:
                board.transition("engineering-case", lead, item_id, "done",
                                 comment="Accepted by lead after review gate.")
                assert board.get_item("engineering-case", item_id, actor=lead)["state"] == "done"
            print("PASS: 4 domain-specialist work items + independent verification traverse native board gates")
        finally:
            board.close()


def verify_live_worker_sessions() -> None:
    with TemporaryDirectory(prefix="engineer-ai-live-team-") as tmp:
        base = Path(tmp)
        workspace = base / "workspace"
        workspace.mkdir()
        manager = SessionManager(workspace=workspace, data_dir=base / "state", model="test-model")
        try:
            for bundle in sorted(BUNDLES.iterdir()):
                manager.personas.install_from_dir(bundle)
            for persona_id in EXPECTED:
                manager.personas.set_enabled(persona_id, True)

            manager.session_store.save(SessionRecord(
                session_id="engineer-lead-test",
                workspace=manager.default_workspace,
                model=manager.model,
                mode="interactive",
                messages=[],
                agent="engineer-ai-lead",
            ))
            members = [
                {"persona": "engineer-ai-drive", "name": "drive", "reason": "Motor and drive assessment"},
                {"persona": "engineer-ai-gear", "name": "gear", "reason": "Gearbox and transmission assessment"},
                {"persona": "engineer-ai-diagnostic", "name": "diagnostic", "reason": "Evidence-led fault diagnosis"},
                {"persona": "engineer-ai-strength", "name": "strength", "reason": "Mechanical strength and failure-mode assessment"},
                {"persona": "engineer-ai-verification", "name": "verifier", "reason": "Independent verification"},
            ]
            created = manager.create_team("engineer-lead-test", members)
            assert created.get("approved") is True, created
            assert len(created["workers"]) == len(members), created
            team = manager.teams.for_lead_session("engineer-lead-test")
            assert team is not None and len(team.workers) == len(members)

            for worker in created["workers"]:
                record = manager.session_store.load(worker["session_id"])
                assert record is not None and record.agent == worker["persona"]
                assert record.messages == []
                membership = manager.teams.for_worker_session(worker["session_id"])
                assert membership is not None

            board = manager.board_create_items("engineer-lead-test", [
                {"title": "Motor drive assessment", "criteria": "Inputs, units, operating point, equations and limits documented."},
                {"title": "Gearbox assessment", "criteria": "Ratio, efficiency, output speed and torque verified."},
                {"title": "Fault diagnosis", "criteria": "Hypotheses separated from evidence; missing measurements listed."},
                {"title": "Mechanical strength assessment", "criteria": "Loads, stresses, failure modes, assumptions and missing data documented."},
                {"title": "Independent verification", "criteria": "Check source findings, units, arithmetic and assumptions."},
            ])
            assert board.get("approved") is True, board
            assert len(board["items"]) == 5
            lead_actor = Actor(team.lead_actor, Role.LEAD)
            for item, worker in zip(board["items"], created["workers"]):
                assigned = manager.team_store.assign(team.space, lead_actor, item["id"], worker["actor"])
                assert assigned
                current = manager.team_store.get_item(team.space, item["id"], actor=lead_actor)
                assert current["assignee"] == worker["actor"]

            delivered: list[tuple[str, str, dict]] = []
            async def capture_delivery(session_id, message, *, source=None, wake=None, wake_info=None):
                delivered.append((session_id, message, source or {}))
                return True

            manager.deliver_to_session = capture_delivery
            async def dispatch_pending_work():
                return await manager.team_tick()

            dispatched = asyncio.run(dispatch_pending_work())
            worker_session_ids = {worker["session_id"] for worker in created["workers"]}
            routed_session_ids = {session_id for session_id, _, _ in delivered}
            assert dispatched >= len(members), (dispatched, delivered)
            assert worker_session_ids.issubset(routed_session_ids), (worker_session_ids, routed_session_ids)
            for session_id, message, source in delivered:
                if session_id in worker_session_ids:
                    assert message.strip(), (session_id, message)
                    assert source.get("connector") == "board", source
            print("PASS: OpenWorker staffing gate pre-spawns 5 durable worker sessions and assigns 5 board items")
            print("PASS: native team_tick routes assigned board work to all 5 worker-session delivery boundaries")
        finally:
            asyncio.run(manager.aclose())


if __name__ == "__main__":
    verify_personas()
    verify_board_workflow()
    verify_live_worker_sessions()
