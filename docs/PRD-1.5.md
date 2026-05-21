# PRD: Jup 1.5 - Robust State Reconciliation & Terminology Simplification

## Problem Statement

Users are experiencing confusion and data-loss risks due to:
1.  **Confusing Terminology**: Terms like "Harness", "Agent", and "Provider" are used inconsistently across the CLI and documentation.
2.  **Scope Inconsistency**: Critical commands like `remove` do not support scope flags (`--user`/--local`), making local project management impossible.
3.  **Destructive Deduplication**: Adding overlapping skill sources (e.g., a specific skill vs. a collection from the same repo) causes accidental deletion of stored files.
4.  **Amnesic Sync**: The `sync` command fails to clean up orphaned symlinks when skills are removed from the lockfile or agents are deactivated.
5.  **Brittle Paths**: Local sources use absolute paths in the lockfile, making it non-portable across machines.

## Solution

Jup 1.5 transforms the tool from a simple "copy-paste" assistant into a **State Reconciliation Engine**. It adopts intuitive "Agent" terminology, enforces strict scoping, and implements a three-phase "Reconcile" loop (Update -> Cleanup -> Fulfill) to ensure the local environment always matches the lockfile precisely and safely.

## User Stories

1.  As an agent developer, I want to use the term `agent` instead of `harness` in all CLI commands, so that the tool's purpose is immediately clear.
2.  As a project lead, I want `jup` to store local paths relative to the project root in the lockfile, so that my team can share the same `skills.lock` across different machines.
3.  As a power user, I want to use `--user` or `--local` on *any* management command (add, remove, list, sync), so I have absolute control over which scope I am modifying.
4.  As a user, I want `jup` to detect if I'm adding a skill from a repo that's already managed, so that it doesn't delete my existing files or create duplicate entries.
5.  As a user, I want `jup` to automatically remove symlinks from my Gemini/Claude folders when I remove a skill from `jup`, so my agent directories stay clean.
6.  As a user, I want `jup` to support skills located at the root of a GitHub repository, so I'm not limited to repositories with a `skills/` subdirectory.
7.  As a safety-conscious developer, I want `jup` to only delete files it "owns," so I don't lose manual work I've done in my agent's skill folders.

## Implementation Decisions

### 1. Terminology Refactoring
-   Rename internal `Harness` models to `AgentProvider`.
-   Update all CLI help text, aliases, and command parameters to prefer `agent`.
-   Maintain backward compatibility for `harness` configuration keys but mark them as deprecated.

### 2. Scope Standardization
-   Modify `add`, `remove`, `list`, and `sync` to support explicit `--user` and `--local` flags.
-   Ensure `remove` correctly resolves the lockfile based on the provided scope.

### 3. State Reconciliation Loop (Sync 2.0)
-   **Phase 1: Update**: Refresh remote origins (git pull).
-   **Phase 2: Cleanup (Orphan Removal)**: 
    -   Identify all files in active Agent destinations.
    -   Compare against the current `SkillsLock`.
    -   Remove any files/links that are no longer managed.
-   **Phase 3: Fulfillment**: Link/Copy active skills to destinations.

### 4. Robust Origin Management
-   Implement `OriginIdentityService` to canonicalize GitHub URLs, slugs, and local paths.
-   Update `add` logic to "merge" or "promote" overlapping subpaths rather than overwriting.
-   Convert absolute local paths to relative paths (prefixed with `./`) for `local` scope entries in the lockfile.

### 5. Managed Verification
-   Introduce a `.jup-managed` metadata file or utilize the lockfile's "previously synced" state to verify ownership before deletion.

## Testing Decisions

-   **Deduplication Tests**: Verify that adding a repo and then a sub-path within it preserves both entries (or merges them correctly) without `rmtree` errors.
-   **Portability Tests**: Mock a project root and verify that `local` scope entries are saved as relative paths.
-   **Orphan Cleanup Tests**: Add a skill, sync it, remove it, and verify that the symlink in the agent directory is deleted.
-   **Root-Skill Tests**: Verify that a GitHub repo with a root-level `SKILL.md` is correctly identified and synced.

## Out of Scope

-   Automatic migration of existing absolute paths in `user` scope lockfiles (users must re-add or manually fix).
-   Full content-integrity hashing (postponed to 2.0).
-   Background watch-mode for auto-syncing.

## Further Notes

-   The transition from `harness` to `agent` should be handled gracefully in the TUI as well.
-   `jup agent` should be the preferred command for managing providers.
