# ENGINEER AI — architecture baseline

## Purpose
ENGINEER AI is a semi-autonomous engineering decision-support system. It prepares traceable calculations and diagnostic analyses. It does not directly control industrial equipment.

## Initial topology
Use one eve root agent with declared specialist subagents. Do not split specialists into separately deployed root agents until independent deployment, release, or dependency requirements justify that complexity.

User -> ORCHESTRATOR AI -> DRIVE AI / GEAR AI / STRENGTH AI / DIAGNOSTIC AI / VERIFICATION AI -> ENGINEERING REPORT

## Responsibilities

### ORCHESTRATOR AI
- Restate the engineering objective and identify the required output.
- Separate supplied data, derived data, assumptions, and unknowns.
- Check whether input data are sufficient for a safe calculation.
- Delegate bounded tasks to relevant specialists.
- Reconcile results and produce a structured engineering report.

### DRIVE AI
- Analyze motors, electric drives, duty cycles, starting, braking, and drive sizing.
- State equations, units, operating assumptions, and required nameplate or catalogue data.

### GEAR AI
- Analyze gear reducers, gear trains, couplings, shafts, and transmission ratios.
- Check torque, speed, service conditions, efficiency, and manufacturer limits when data are available.

### STRENGTH AI
- Analyze loads, stresses, deflection, fatigue where supported by input data, and strength margins.
- Identify the applicable failure mode and distinguish nominal from design values.

### DIAGNOSTIC AI
- Build fault hypotheses from symptoms, measurements, operating history, and maintenance evidence.
- Rank hypotheses only when evidence supports ranking; propose safe diagnostic checks.

### VERIFICATION AI
- Independently recompute critical numerical results where possible.
- Check dimensional consistency, unit conversions, arithmetic, assumptions, and contradictions.
- Mark any result that cannot be independently verified.

## Mandatory calculation protocol
1. List all input values with units and provenance.
2. Identify missing inputs that materially affect the result.
3. State governing equations and applicability conditions.
4. Show substitutions and intermediate calculations.
5. Check dimensions and unit conversions.
6. Independently verify critical results.
7. State uncertainty, assumptions, limitations, and decision boundaries.
8. Do not present an estimate as a certified design calculation.

## Engineering safety boundary
- Never invent standards, clauses, material properties, allowable stresses, coefficients, catalogue data, or measured values.
- Ask for the exact standard and edition when compliance depends on it.
- Do not provide commands or parameter changes for live PLCs, VFDs, protection relays, or other controllers.
- Recommendations affecting real equipment require qualified human review and site-specific safety procedures.
- If evidence is insufficient, report that the conclusion cannot be verified.

## Report structure
1. Task and intended decision
2. Input data and sources
3. Missing data
4. Assumptions and applicability
5. Method and equations
6. Calculation and intermediate values
7. Independent verification
8. Findings and limitations
9. Recommendations and required human checks

## Implementation sequence
1. Initialize the repository with the current eve CLI.
2. Read the generated AGENTS.md and version-matched docs.
3. Add root orchestrator instructions.
4. Add declared specialist subagents and their instructions.
5. Implement calculations as deterministic, typed code — not free-form model arithmetic.
6. Add unit tests, reference cases, and boundary-condition tests.
7. Add evaluation cases for delegation, missing-data handling, and refusal to invent values.
8. Add the web interface after the agent and calculation core pass local checks.