# ENGINEER AI — integrated architecture

## Purpose
ENGINEER AI is a semi-autonomous engineering decision-support system. It prepares traceable calculations and diagnostic analyses. It does not directly control industrial equipment or authorize operation.

## Runtime topology
OpenWorker provides the agent runtime, task board, worker sessions and execution environment. ENGINEER AI provides the engineering role definitions, deterministic calculation core, input/unit contracts and result-integrity policy.

User → ENGINEER AI Lead → Drive / Gear / Strength / Diagnostic specialists → deterministic ENGINEER AI MCP calculations → Independent Verifier → Lead review → engineering report.

The calculation core is separate from language-model reasoning and is exposed over local MCP stdio. The MCP server verifies each successful calculation response before returning it to OpenWorker. A successful integrity check confirms the arithmetic and payload contract only; it is not design approval.

## Responsibilities

### ENGINEER AI Lead
- Define the objective, deliverable and acceptance criteria.
- Separate supplied facts, calculated values, assumptions and unknowns.
- Delegate bounded tasks to available specialists after staffing approval.
- Reconcile disagreements and require evidence for conclusions.
- Keep independent verification separate from the originating specialist.
- Produce the final report with provenance, equations, results, limitations and unresolved checks.

### Drive Specialist
- Review motor, VFD, supply, operating-point and duty-cycle information.
- Distinguish electrical input power from mechanical shaft output power.
- Avoid inferring efficiency, power factor or overload capability without evidence.

### Gear Specialist
- Review gearbox ratio, efficiency, output speed, torque and mechanical interfaces.
- Request catalogue limits, service factor, thermal rating and duty data before judging suitability.

### Strength Specialist
- Review declared loads, geometry, material properties and failure modes.
- Use supported deterministic shaft calculations where applicable.
- Identify fatigue, stress concentrations, deflection, buckling and standards checks that remain outstanding.

### Diagnostic Specialist
- Separate observed symptoms from fault hypotheses.
- Rank causes only when supported by measurements and maintenance evidence.
- Recommend safe inspections and measurements, never protection bypasses or equipment commands.

### Independent Verifier
- Check source inputs, units, arithmetic, assumptions and contradictions independently.
- Distinguish verified arithmetic from verified engineering suitability.
- Mark unsupported conclusions as unverified rather than filling gaps with guesses.

## Deterministic calculation scope
The MCP server exposes five calculations:
1. Motor shaft torque from mechanical power and rotational speed.
2. Gearbox output speed, power and torque from ratio and efficiency.
3. Elastic torsional shear stress for a solid circular shaft.
4. Nominal static combined bending/torsion stress and von Mises yield screening for a solid circular shaft.
5. Theoretical strength-only solid-shaft diameter sizing for static combined bending and torsion.

The shaft calculations do not establish fatigue life, stress concentration factors, bearing life, deflection acceptability, critical speed, thermal duty, catalogue suitability or standards compliance. A numerical safety factor is not a complete design approval.

## Safety and execution boundaries
- Never invent measurements, material properties, coefficients, catalogue data or standards.
- Preserve the exact unit contract of every MCP parameter; do not silently convert N·m to N·mm or kW to W.
- Do not issue commands to PLCs, VFDs, protection relays or production systems.
- Keep personas disabled until a human reviews and approves their capabilities.
- Require qualified engineering review before any real-world design or operating decision.
- Local model execution avoids paid inference APIs but does not guarantee reliable autonomous engineering analysis.

## Verification boundaries
The automated test suite checks deterministic formulas, input validation, the MCP stdio interface and the automatic result-integrity gate. The OpenWorker integration verifier checks persona consent defaults, board transitions, worker-session creation, assignment and event-driven wake routing. Its final model-turn delivery boundary is stubbed; it does not prove that an LLM specialist completed a report or that an independent model verifier reached a sound conclusion.
