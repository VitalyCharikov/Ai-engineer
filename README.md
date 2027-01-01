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

## Engineering principles

1. Do not invent input data, material properties, coefficients, catalogue values or standards.
2. Distinguish user-provided data, calculated values, assumptions and unknowns.
3. Show formulas, units, substitutions and intermediate results.
4. Independently verify critical calculations before accepting conclusions.
5. State limitations and request missing data when they materially affect the result.
6. Do not issue commands to real equipment, drives or controllers.

## Deterministic result verification

`engineer_ai.verify_calculation_result(tool_name, source_inputs, payload)` checks the exact input echo and unit contract, rejects missing or non-finite outputs, independently recomputes each published numeric result, and prevents a calculation payload from claiming design approval. The MCP server invokes it automatically before releasing any successful calculation result to OpenWorker; mismatches fail closed with `verification_failed`. A successful integrity check is not engineering approval and does not replace review of assumptions, operating conditions, fatigue, standards or omitted failure modes.

The MCP tools document explicit input units, and the OpenWorker personas enforce a strict unit contract: workers must not silently convert values and must compare echoed tool inputs with source values before using a result.

## License

MIT. See [LICENSE](LICENSE).
