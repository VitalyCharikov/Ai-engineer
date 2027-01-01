# ENGINEER AI personas for OpenWorker

This bundle defines one engineering team lead and five specialist worker personas using OpenWorker's native persona-manifest format. It is a configuration bundle, not a separate runtime.

## Installation

1. Install and configure the ENGINEER AI MCP server as described in `docs/integrations/openworker.md`.
2. Verify that the server exposes all five tools: `motor_shaft_torque`, `gearbox_output`, `solid_shaft_torsional_stress`, `solid_shaft_combined_stress` and `required_solid_shaft_diameter`.
3. Install each persona bundle from `openworker/personas/` in OpenWorker's Personas settings.
4. Review each persona's capability and consent summary. The bundles request only `todo`, `search` and the named `engineer-ai` MCP server. Do not grant shell, git, connectors or broader capabilities unless a task explicitly requires them.
5. Enable the lead and worker personas only after reviewing and approving their permissions.
6. Start a session with ENGINEER AI Lead, create a team, and assign bounded board items to the matching specialists.

## Team layout

- `engineer-ai-lead`: scopes the case, coordinates specialists, reconciles findings and owns final review.
- `engineer-ai-drive`: motor, VFD, electrical drive and operating-point analysis.
- `engineer-ai-gear`: gearbox, ratio, efficiency and mechanical interface analysis.
- `engineer-ai-strength`: load paths, strength and failure-mode analysis.
- `engineer-ai-diagnostic`: evidence-led fault diagnosis and root-cause analysis.
- `engineer-ai-verification`: independent checks of inputs, units, arithmetic, assumptions and conclusions.

## Runtime protocol

Create separate work items with explicit acceptance criteria. Assign each item to its matching worker. Treat a worker session as staffed, not as proof that analysis has completed. Review worker outputs in the board's review state, request revisions when evidence is incomplete, and accept results only after checking units, assumptions and limitations. Keep independent verification separate from the originating specialist's work.

## Current capability limits

The MCP server provides five deterministic calculations: motor shaft torque, gearbox output, solid-shaft torsional stress, combined static bending/torsion stress, and theoretical solid-shaft diameter sizing. Other specialist roles are reasoning and evidence-review roles, not independently validated calculation engines. The integration does not establish catalogue suitability, thermal rating, fatigue life, service factors, bearing life or standards compliance. It does not control industrial equipment. All real-world engineering decisions require qualified human review.

The integration verifier exercises OpenWorker's actual persona registry, staffing gate, durable worker sessions, board assignment and event-driven wake queue. It stubs the final model-turn delivery boundary and does not claim a live LLM analysis.
