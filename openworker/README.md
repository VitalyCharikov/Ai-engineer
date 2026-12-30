# ENGINEER AI personas for OpenWorker

This bundle defines one engineering team lead and five specialist worker personas using OpenWorker's native persona-manifest format. It is a configuration bundle, not a separate agent runtime.

## Install

1. Install and configure the ENGINEER AI MCP server first. Follow `docs/integrations/openworker.md` and verify that the MCP server is enabled and exposes `motor_shaft_torque` and `gearbox_output`.
2. In OpenWorker, open **Personas** settings and install each persona bundle from its directory under `openworker/personas/` (or install the containing repository directory if your OpenWorker build supports bundle import).
3. Review the capability/consent summary for every persona. The manifests request only `todo` and `search` built-in tools plus the named `engineer-ai` MCP server. Do not grant shell, git, connectors, or broader capabilities unless a task explicitly requires them.
4. Enable the lead and worker personas after reviewing consent. Start a session with **ENGINEER AI Lead**, create a team, and staff the specialist workers from the board.
5. Assign separate analysis items and a linked verification item. The lead must review evidence before closing work.

## Team layout

- `engineer-ai-lead`: decomposes the case, staffs and coordinates specialists, reconciles conflicting findings, and owns final review.
- `engineer-ai-drive`: motor, VFD, electrical drive and operating-point analysis.
- `engineer-ai-gear`: gearbox, ratio, efficiency and mechanical interface analysis.
- `engineer-ai-strength`: load paths, strength and failure-mode analysis.
- `engineer-ai-diagnostic`: evidence-led fault diagnosis and root-cause analysis.
- `engineer-ai-verification`: independent check of inputs, units, arithmetic, assumptions and conclusions.

## Important boundaries

The current MCP server provides only two deterministic calculations: motor shaft torque and gearbox output. The other specialist roles are reasoning and evidence-review roles, ...[truncated]