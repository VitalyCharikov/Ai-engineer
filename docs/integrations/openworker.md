# OpenWorker integration

## Decision
OpenWorker is the agent runtime and team/work-board layer. ENGINEER AI remains the engineering domain product: specialist roles, calculation rules, evidence requirements and verification policy. OpenWorker is integrated as an external runtime, not copied into this repository or used as a substitute for the calculation core.

## First integration slice

- `engineer_ai.calculations` contains deterministic, dependency-light calculations.
- `engineer_ai.mcp_server` exposes those calculations as MCP tools over stdio.
- OpenWorker can launch the server as a local MCP tool provider using the command below.
- Six role prompts live under `prompts/agents/`. Native OpenWorker persona bundles now live under `openworker/personas/`: one team lead and five specialist workers. They use OpenWorker's manifest format and its native team board/assignment/review workflow. Install and consent to each persona using the steps in `openworker/README.md`.

## Setup

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e ".[mcp,test]"
```

Add the server to OpenWorker’s global MCP configuration file (`~/.config/coworker/mcp.json`). OpenWorker also supports a workspace-level `.coworker/mcp.json`, but only after that workspace has been trusted. Preserve any existing entries in the file:

```json
{
  "mcpServers": {
    "engineer-ai": {
      "transport": "stdio",
      "command": "<absolute-path-to-this-repository>/.venv/bin/engineer-ai-mcp",
      "args": [],
      "cwd": "<absolute-path-to-this-repository>",
      "enabled": true
    }
  }
}
```

On Windows, use the virtual environment's `Scripts\\engineer-ai-mcp.exe` path. The path above is OpenWorker’s documented default on Linux/macOS. On Windows, use the application state directory configured by your OpenWorker installation. Do not overwrite existing MCP server entries. Keep the MCP process local and do not expose it to an untru...[truncated]