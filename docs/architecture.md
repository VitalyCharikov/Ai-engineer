# ENGINEER AI — integrated architecture

## Purpose
ENGINEER AI is a semi-autonomous engineering decision-support system. It prepares traceable calculations and diagnostic analyses. It does not directly control industrial equipment.

## Runtime topology
OpenWorker provides the agent runtime, task board and execution environment. ENGINEER AI provides engineering roles, calculation tools, validation policy and final engineering report structure.

User -> OpenWorker Lead / ORCHESTRATOR AI -> DRIVE AI / GEAR AI / STRENGTH AI / DIAGNOSTIC AI -> ENGINEERING CALCULATION MCP -> VERIFICATION AI -> ENGINEERING REPORT

Keep one root orchestrator with specialist workers unless deployment, release or dependency boundaries justify separate roots. The deterministic calculation core is separate from language-model reasoning and is exposed over local MCP stdio.

## Responsibilities

### ORCHESTRATOR AI
- Restate the engineering objective and identify the required output.
- Separate supplied data, derived data, assumptions and unknowns.
- Check whether input data are sufficient for a safe calculation.
- Delegate bounded tasks to relevant specialists.
- Reconcile results and produce a structured en
