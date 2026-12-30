# OpenWorker integration

## Decision
OpenWorker is the agent runtime and team/work-board layer. ENGINEER AI remains the engineering domain product: specialist roles, calculation rules, evidence requirements and verification policy. OpenWorker is integrated as an external runtime, not copied into this repository or used as a substitute for the calculation core.

## First integration slice

- `engineer_ai.calculations` contains deterministic, dependency-light calculations.
- `engineer_ai.mcp_server` exposes those calculations as MCP tools over stdio.
- OpenWorker can launch the server as a local MCP tool provider using the command below.
- Role instructions live under `prompts/agents/` and are intended to be installed as OpenWorker personas/skills after a separate compatibility review.

## Setup

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e ".[mcp,test]"
```

Add the server to OpenWorker’s global MCP configuration file (`~/.config/coworker/mcp.json`). OpenWorker also supports a workspace-level `.coworker/mcp.json`, but only after that workspace has been trusted. Preserve any existing entries in th