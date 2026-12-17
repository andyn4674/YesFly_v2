# Observe a flyer checking a proposed flight

- **Status:** Ready
- **Owner:** Orchestrator
- **Participant:** Project owner
- **Dependencies:** [Flight map implementation](flight-map-design-implementation.md), a running demo, and a recreational flyer who can try it

The project owner will try the demo. The verified local stack is running on `http://127.0.0.1:8085` on the development machine.

Run the session on a phone or at a desktop first without explaining the layout. Have the participant place a pin and complete a check at 150 ft AGL and Jan 15, 2027 at 18:00 UTC. Then have them change an input and try a point outside the demo boundary.

If a consistent result is needed, use the app's coordinate entry. Latitude `30.20`, longitude `-97.68` at the initial time and altitude triggers both synthetic rules. Latitude `30.18`, longitude `-97.60` is outside coverage.

## Ask after each check

- What did the screen tell you?
- Where did the result come from?
- What would you do next?

Record where the participant hesitated, what they thought unknown coverage meant, and whether they noticed the input change cleared the result. Capture observed behavior and short feedback without personal details. Link the resulting fixes or product decisions in the task log.
