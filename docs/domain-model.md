# Jup Domain Model

`jup` is a tool designed to manage and synchronize AI agent skills across multiple development environments. This document outlines the domain model using Domain-Driven Design (DDD) principles.

## 1. Ubiquitous Language

| Term | Definition |
| :--- | :--- |
| **Skill** | A discrete capability for an AI agent, physically represented by a directory containing a `SKILL.md` file. |
| **Origin** | The source of truth for one or more skills (e.g., a GitHub Repository or a Local Directory). |
| **Agent** | A target consumer of skills (e.g., Gemini, Claude Code, GitHub Copilot). Formerly referred to as "Harness". |
| **Provider** | A definition of an Agent's expected skill storage locations. |
| **Destination** | The physical directory within an Agent's workspace where a Skill is fulfilled. |
| **Scope** | The operational context: `user` (global) or `local` (project-specific). |
| **Sync** | The process of reconciling the state of **Managed Skills** in target **Agent** destinations. |
| **Lockfile** | The authoritative record (`skills.lock`) tracking managed skills and their origins. |
| **Central Storage** | The internal cache (`~/.jup/skills`) where remote origins are cloned. |
| **Sync Mode** | The mechanism used to fulfill skills: `link` (symbolic link) or `copy`. |

---

## 2. Bounded Contexts

### Skill Inventory Context
Manages the registry of what is currently "managed" by `jup`.
- **Entities**: `Skill`, `Origin`.
- **Core Logic**: Deduplicating origins, resolving portable identities for local paths.

### Skill Fulfillment Context
Handles the physical distribution and "garbage collection" of skill files.
- **Actions**: Git sync, Symlinking, Copying, Cleanup of orphaned/inactive links.
- **Core Logic**: Path validation, sync-mode enforcement.

### Configuration Context
Defines the user's environment and agent preferences.
- **Core Logic**: Merging default and custom agent providers.

---

## 3. Tactical Building Blocks

### Aggregates

#### `SkillsLock` (Aggregate Root)
The primary consistency boundary for managed skills.
- **Root**: `SkillsLock`
- **Members**: `Origin` (Entities)
- **Invariants**:
  - **Portable Identity**: Local origins must be stored using paths relative to the project root (if in `local` scope) to ensure portability.
  - **No Overlap**: If an origin is a sub-path of an existing origin, they must be merged or the narrower one must be promoted.
  - **Atomicity**: All writes must be protected by advisory file locking.

#### `JupConfig` (Aggregate Root)
- **Invariants**:
  - **Scope Consistency**: Commands must explicitly respect the active scope (defaulting to the one specified in the config if not overridden by `--user` or `--local`).

### Entities

#### `Origin`
- **Identity**: A portable URI or relative path.
- **Attributes**: `version` (immutable until updated), `last_updated`, `skills` (the subset of skills tracked from this origin).

#### `AgentProvider`
- **Identity**: Agent name (e.g., `gemini`).
- **Attributes**: `global_location`, `local_location`.

### Value Objects

#### `SyncMode` (`link` | `copy`)
#### `ScopeType` (`user` | `local`)

---

## 4. Domain Services

- **`SyncService`**: Performs a three-phase reconciliation:
    1. **Update**: Refresh remote origins in Central Storage.
    2. **Cleanup**: Remove symlinks from Agent destinations that are no longer in the Lockfile (Orphan Removal).
    3. **Fulfill**: Place active skills into active Agent destinations.
- **`OriginIdentityService`**: Resolves diverse inputs (URLs, relative paths, owner/repo) into a canonical `Origin` identity.

---

## 5. Business Rules & Invariants

1. **Deduplication**: Adding a skill that already exists in the Lockfile from the same Origin should update metadata, not create a duplicate.
2. **Safe Cleanup**: `jup` should only delete files in an Agent's destination if it can verify they were managed by `jup` (e.g., via a `.jup-managed` marker or by checking against the previous lockfile state).
3. **Ghost Prevention**: When an Agent is deactivated in the config, its destination directory should be cleaned of managed skills during the next `sync`.
