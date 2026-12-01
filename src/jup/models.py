from enum import StrEnum
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime


class SyncMode(StrEnum):
    LINK = "link"
    COPY = "copy"


class ScopeType(StrEnum):
    USER = "user"
    LOCAL = "local"


class AgentProvider(BaseModel):
    name: str
    global_location: str
    local_location: str


class JupConfig(BaseModel):
    scope: ScopeType = Field(default=ScopeType.USER)
    agents: List[str] = Field(default_factory=list)
    custom_agents: Dict[str, AgentProvider] = Field(default_factory=dict)
    sync_mode: SyncMode = Field(default=SyncMode.LINK, alias="sync-mode")

    @field_validator("scope", mode="before")
    @classmethod
    def map_global_to_user(cls, v: str) -> str:
        if v == "global":
            return "user"
        return v

    @model_validator(mode="before")
    @classmethod
    def map_harnesses_to_agents(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "harnesses" in data and "agents" not in data:
                data["agents"] = data.pop("harnesses")
            if "custom_harnesses" in data and "custom_agents" not in data:
                data["custom_agents"] = data.pop("custom_harnesses")
        return data


class SkillSource(BaseModel):
    repo: Optional[str] = None
    source_type: str = "github"
    source_path: Optional[str] = None
    source_layout: Optional[str] = None
    category: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    version: Optional[str] = None
    source: Optional[str] = None
    last_updated: Optional[str] = None  # ISO format datetime
    last_install_date: Optional[datetime] = None


class SkillsLock(BaseModel):
    version: str = Field(default="0.0.0")
    sources: Dict[str, SkillSource] = Field(default_factory=dict)


# Pre-defined registry of agents based on known paths, extensible later.
# Includes support for GitHub Copilot, Claude Code, Cursor, Codex, Gemini CLI, Antigravity.
DEFAULT_AGENTS: Dict[str, AgentProvider] = {
    "copilot": AgentProvider(
        name="copilot",
        global_location="~/.copilot/skills",
        local_location="./.agents/skills",
    ),
    "claude": AgentProvider(
        name="claude",
        global_location="~/.claude/skills",
        local_location="./.agents/skills",
    ),
    "cursor": AgentProvider(
        name="cursor",
        global_location="~/.cursor/skills",
        local_location="./.agents/skills",
    ),
    "codex": AgentProvider(
        name="codex",
        global_location="~/.codex/skills",
        local_location="./.agents/skills",
    ),
    "gemini": AgentProvider(
        name="gemini",
        global_location="~/.gemini/skills",
        local_location="./.agents/skills",
    ),
    "antigravity": AgentProvider(
        name="antigravity",
        global_location="~/.gemini/antigravity/skills",
        local_location="./.agents/skills",
    ),
    ".agents": AgentProvider(
        name=".agents",
        global_location="~/.agents/skills",
        local_location="./.agents/skills",
    ),
}
