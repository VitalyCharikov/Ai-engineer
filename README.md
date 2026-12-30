# ENGINEER AI

A multi-agent engineering decision-support system focused on calculation accuracy, traceability, and independent verification.

## Planned specialist agents

- **ORCHESTRATOR AI** — clarifies the engineering task, validates input completeness, delegates work, and assembles the report.
- **DRIVE AI** — electric motors, drives, operating modes, and drive calculations.
- **GEAR AI** — gear reducers and mechanical transmissions.
- **STRENGTH AI** — loads, stresses, strength, and mechanical integrity.
- **DIAGNOSTIC AI** — structured fault diagnosis and cause analysis.
- **VERIFICATION AI** — independent checks of calculations, units, assumptions, and contradictions.

## Engineering principles

1. Do not invent input data, material properties, coefficients, catalogue values, or standards.
2. Distinguish user-provided data, calculated values, assumptions, and unknowns.
3. Show formulas, units, substitutions, and intermediate results.
4. Independently verify critical calculations before accepting conclusions.
5. State limitations and request missing data when they materially affect the result.
6. Do not issue commands to real equipment, drives, or controllers.

## Planned technology

- TypeScript and Vercel Eve for agent orchestration.
- Python for the calculation core.
- Next.js for the web interface.

The architecture and implementation are under development. No calculation module should be treated as validated until it has automated tests and independent engineering review.

## License

MIT. See [LICENSE](LICENSE).
