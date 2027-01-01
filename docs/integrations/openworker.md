# OpenWorker integration

## Architecture

OpenWorker is the agent runtime and team/work-board layer. ENGINEER AI owns the engineering domain logic: specialist roles, calculation rules, evidence requirements and verification policy. OpenWorker is an external runtime, not a replacement for the deterministic calculation core.

## Integration slice

- `engineer_ai.calculations` provides five deterministic calculations: motor torque, gearbox output, solid-shaft torsion, combined bending/torsion and theoretical shaft-diameter sizing.
- `engineer_ai.mcp_server` exposes all five calculations over local MCP stdio.
- Six native OpenWorker persona bundles live under `openworker/personas/`: one lead and five specialists.
- The lead decomposes work and reviews results. Specialists return bounded findings with units, assumptions and evidence. Verification is a separate review task.

## Calculation scope

The MCP server exposes five deterministic tools:

- `motor_shaft_torque`: nominal torque from mechanical shaft power and speed.
- `gearbox_output`: output speed, power and torque from ratio and efficiency.
- `solid_shaft_torsional_stress`: elastic torsional shear stress for a solid circular shaft.
- `solid_shaft_combined_stress`: nominal bending stress, torsional shear stress, von Mises equivalent stress and yield safety factor for a solid circular shaft.
- `required_solid_shaft_diameter`: theoretical minimum diameter for specified static bending, torque, yield strength and target safety factor.

All shaft calculations require explicit geometry and loads. The combined-stress tool assumes a ductile material and uses the von Mises criterion for nominal static elastic stress. It does not assess fatigue, stress concentrations, keyways, shoulders, deflection, shock loads or standards-specific design factors. A computed yield safety factor is not a complete design approval. The diameter tool returns a theoretical strength-only value, not a standard catalogue size or a complete shaft design.

## Install the calculation server

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[mcp,test]"
```

Add the server to OpenWorker's global MCP configuration (`~/.config/coworker/mcp.json`). A workspace-level `.coworker/mcp.json` is supported only after the workspace is trusted. Preserve existing entries:

```json
{
  "mcpServers": {
    "engineer-ai": {
      "transport": "stdio",
      "command": "<absolute-repository-path>/.venv/bin/engineer-ai-mcp",
      "args": [],
      "cwd": "<absolute-repository-path>",
      "enabled": true
    }
  }
}
```

On Windows, use `<absolute-repository-path>\\.venv\\Scripts\\engineer-ai-mcp.exe` and the application state directory configured by that OpenWorker installation. Do not overwrite existing MCP server entries. Keep this MCP process local; do not expose it as a network service.

## Install and enable personas

1. Install the six bundles from `openworker/personas/` using OpenWorker's Personas settings.
2. Review the requested capabilities for each persona. The bundles request the built-in `todo` and `search` tools and the named `engineer-ai` MCP server only.
3. Enable personas only after explicit human review and consent. The integration verifier checks that newly installed personas remain disabled by default.
4. Start a session with ENGINEER AI Lead, staff the available specialists, create bounded board items and assign each item to the matching worker.
5. Keep independent verification separate. The lead reviews and accepts work; workers do not approve their own results.

## Verification

Run the calculation and MCP tests:

```bash
pytest -q
```

With an OpenWorker source checkout available on `PYTHONPATH`, run the native integration verifier:

```bash
PYTHONPATH=/path/to/openworker python scripts/verify_openworker_integration.py
```

The verifier checks persona installation and consent defaults, board lifecycle, durable worker-session creation, assignment and event-driven worker wake routing. It captures the final model-turn delivery boundary; it does not call an LLM or claim that workers completed live engineering analysis.

### Result-integrity gate

The MCP server runs `verify_calculation_result` on every successful calculation before returning the tool response to OpenWorker. The gate checks exact source-input echoes and unit labels, validates the result shape and finite values, and independently recomputes the numerical outputs. A mismatch fails closed: the server returns `status: verification_failed` and `result_released: false`, without exposing the unverified calculation as a usable result. A successful response includes `verification.verified: true`, the tool identity and checked output fields. Invalid-input responses remain explicit and are not passed off as verified calculations.

This gate protects the MCP response boundary. It does not independently validate physical assumptions, the model's interpretation of real equipment, or the completeness of an engineering design. Its `verified` flag means arithmetic and payload integrity passed; it is not design approval.

## Engineering and safety limits

The deterministic MCP surface contains five calculations: motor shaft torque, gearbox output, elastic solid-shaft torsional stress, combined static bending/torsion stress with a von Mises yield safety factor, and theoretical solid-shaft diameter sizing. Other specialist roles provide evidence-led reasoning and review; they do not gain additional validated calculation capabilities by virtue of their persona. The prototype does not verify catalogue limits, thermal duty, fatigue, service factors, bearing life or standards compliance. It does not control PLCs, VFDs, protection relays or production equipment. Results are decision support and require qualified engineering review before real-world use.

## Run locally without a paid model API

OpenWorker can use a local Ollama model. This avoids Vercel AI Gateway or another metered provider, but inference consumes the host's CPU/RAM and smaller models are less reliable at complex engineering reasoning.

1. Install Ollama and start its local service.
2. Pull a tool-capable model, for example:

   ```bash
   ollama pull qwen2.5:1.5b
   ```

3. Register the local OpenAI-compatible endpoint with OpenWorker:

   ```bash
   openworker machine keys set provider:ollama \
     'api_key=ollama' \
     'base_url=http://127.0.0.1:11434/v1'
   ```

4. Run a task with the local model and the ENGINEER AI MCP server:

   ```bash
   openworker run \
     --workspace /absolute/path/to/Ai-engineer \
     --model ollama:qwen2.5:1.5b \
     --mcp \
     --mcp-config /absolute/path/to/mcp.json \
     --prompt 'Use ENGINEER AI motor_shaft_torque for 5 kW at 1500 rpm.'
   ```

For unattended CLI runs, choose an approval mode explicitly. In OpenWorker headless mode, `auto-approve` requires an active configured reviewer; without one, approval-required tool calls fail closed because no person is available to answer. `bypass-approvals` bypasses approval gates entirely and is suitable only for a controlled test whose enabled tool set has been deliberately restricted and reviewed (for example, this local calculation MCP plus `todo` and `search`). Never use bypass mode with shell, broad file-system, git-write, connector or production-control tools. Keep interactive approval as the default for normal desktop use.

The local model is a no-fee execution option, not a substitute for independent engineering verification. Treat its explanations as drafts and use deterministic ENGINEER AI calculations as the numerical source of truth.

### Strict unit handling

The MCP schema and all six ENGINEER AI persona manifests explicitly require numeric inputs in the exact units named by each parameter. In particular, parameters ending in `_nm` accept N·m, not N·mm; `_mm` accepts mm; `_mpa` accepts MPa; `_kw` accepts kW; and `_rpm` accepts rpm. Workers must compare echoed tool inputs with the source values before using a result. The MCP server independently enforces the same check and returns a verification record on every successful calculation. The combined shaft-stress tool additionally returns a deterministic `report_markdown` field generated by Python from echoed inputs, calculated values, screening status, assumptions and limitations. The strength specialist, lead and verifier are instructed to preserve that evidence verbatim rather than recalculate or rewrite numerical results.
