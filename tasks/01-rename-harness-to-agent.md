## What to build

Rename all internal `Harness` terminology to `Agent` across the codebase. This is a codebase-wide rebranding to align with community expectations (e.g., "Gemini Agent", "Claude Agent").

- Rename internal models (e.g., `HarnessConfig` to `AgentProvider`).
- Update CLI parameters (e.g., changing `--harness` to `--agent` if applicable).
- Update all CLI help text, print outputs, and aliases to favor `agent`.
- Maintain backward compatibility for existing user configurations: if `harnesses` is present in their config file, parse it correctly but treat it internally as `agents`.

## Acceptance criteria

- [ ] `src/jup/models.py` uses `AgentProvider` (or similar) instead of `HarnessConfig`.
- [ ] Running `jup config set agents gemini` works.
- [ ] Running `jup agent list` works (if harness management commands exist).
- [ ] Existing configurations using the `harnesses` key still load properly without crashing.
- [ ] Help text and stdout messages use "Agent" instead of "Harness".

## Blocked by

None - can start immediately
