# ENGINEER AI

A multi-agent engineering decision-support system focused on calculation accuracy, traceability, and independent verification. OpenWorker is used as the agent runtime; ENGINEER AI owns the engineering domain logic and calculation core.

## Architecture

- **OpenWorker** — agent runtime, team coordination and task execution.
- **ORCHESTRATOR AI** — scopes tasks, checks input completeness and assembles reports.
- **DRIVE AI** — motors and electric drives.
- **GEAR AI** — reducers and mechanical transmissions.
- **STRENGTH AI** — loads and mechanical integrity.
- **DIAGNOSTIC AI** — evidence-based fault analysis.
- **VERIFICATION AI** — independent arithmetic, units and assumption checks.
- **Python calculation core** — deterministic engineering calculations exposed to OpenWorker through MCP.

## Quick start: calculation core

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e ".[mcp,test]"
pytest -q
```

## OpenWorker connection

See [OpenWorker integration](docs/integrations/openworker.md) for the MCP setup and safety boundary.

## Planned next steps

1. Add independently ve