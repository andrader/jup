# Jup Domain Model

`jup` is a tool designed to manage and synchronize AI agent skills across multiple development environments ("harnesses"). This document outlines the domain model using Domain-Driven Design (DDD) principles.

## 1. Ubiquitous Language

| Term | Definition |
| :--- | :--- |
| **Skill** | A discrete capability for an AI agent, physically represented by a directory containing a `SKILL.md` file. |
| **Source** | The origin of one or more skills, which can be a **GitHub Repository** or a **Local Directory**. |
| **Harness** | A target environment or tool that consumes skills (e.g., Gemini, Claude Code, GitHub Copilot). |
| **Provider** | A definition of a Harness's expected skill storage locations (global and local). |
| **Scope** | The operational context: `user` (global settings/storage) or `local` (project-specific). |
| **Sync** | The process of reconciling the state of **Managed Skills** in target **Harness** directories. |
| **Lockfile** | The authoritative record (`skills.lock`) tracking managed skills, their sources, and metadata. |
| **Central Storage** | The internal cache (`~/.jup/skills`) where GitHub sources are cloned before being synced. |
| **Sync Mode** | The mechanism used to place skills into harnesses: `link` (symbolic link) or `copy`. |

---

## 2. Bounded Contexts

### Skill Inventory Context
Responsible for managing the lifecycle of skills within the `jup` ecosystem.
- **Actions**: Add source, Remove source, List managed skills, Search registry.
- **Core Logic**: Validating `SKILL.md` presence, deduplicating skills across sources.

### Skill Fulfillment Context
Responsible for the physical distribution and updating of skill content.
- **Actions**: Git clone/pull, Symlinking, Copying, Cleaning inactive harnesses.
- **Core Logic**: Update tracking, path traversal protection, sync-mode enforcement.

### Configuration Context
Responsible for defining the user's environment and preferences.
- **Actions**: Set scope, Toggle harnesses, Define custom providers, Set sync mode.
- **Core Logic**: Merging default and custom harness definitions.

---

## 3. Tactical Building Blocks

### Aggregates

#### `SkillsLock` (Aggregate Root)
The primary consistency boundary for what is "installed" in the system.
- **Root**: `SkillsLock`
- **Members**: `SkillSource` (Entities)
- **Invariants**:
  - A skill must belong to a registered `SkillSource`.
  - Modification of the lockfile must be atomic and thread-safe (via advisory locking).

#### `JupConfig` (Aggregate Root)
Defines the operational parameters for the current session.
- **Root**: `JupConfig`
- **Members**: `HarnessConfig` (Entities), `SyncMode` (Value Object), `ScopeType` (Value Object).
- **Invariants**:
  - `Scope` determines the base directory for all synchronization operations.
  - Active harnesses must exist in the provider registry.

### Entities

#### `SkillSource`
Represents an external origin of skills.
- **Identity**: Unique identifier (GitHub slug `owner/repo` or absolute local path).
- **Attributes**: `version` (commit/tag), `last_updated` (timestamp), `category`, `skills` (list of names).

#### `HarnessConfig`
Represents a specific agent environment's layout.
- **Identity**: Harness name (e.g., `gemini`).
- **Attributes**: `global_location`, `local_location`.

### Value Objects

#### `SyncMode`
Encapsulates the strategy for file distribution.
- **Types**: `link`, `copy`.

#### `ScopeType`
Encapsulates the isolation level.
- **Types**: `user` (global), `local`.

---

## 4. Domain Services

- **`SyncService`**: Coordinates the multi-step process of updating sources, cleaning stale targets, and fulfilling active targets.
- **`DiscoveryService`**: Encapsulates the logic for scanning file systems or GitHub trees to identify valid skill directories.
- **`LockingService`**: Provides cross-process synchronization to prevent lockfile corruption.

---

## 5. Infrastructure Boundaries

- **`AtomicFileStore`**: Handles safe persistence by writing to temporary files before renaming.
- **`GitClient`**: Abstracts the underlying `git` commands for cloning and pulling.
- **`HarnessRegistry`**: A static/configurable dictionary mapping harness names to their `HarnessConfig`.
