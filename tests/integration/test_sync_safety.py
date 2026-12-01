from pathlib import Path
from jup.commands.sync import sync_logic
from jup.config import get_config, get_skills_lock, save_skills_lock
from jup.models import SkillSource
from jup.core.constants import LOCAL_SOURCE_TYPE


def test_sync_does_not_delete_source_when_in_agent_dir(isolated_env, tmp_path):
    # isolated_env already monkeypatches HOME and JUP_CONFIG_DIR
    # and chdirs to tmp_path

    agent_dir = Path("agent_global").resolve()
    agent_dir.mkdir(parents=True)

    local_agent_dir = Path("agent_local").resolve()
    local_agent_dir.mkdir(parents=True)

    # Create a skill inside the agent dir (the "unmanaged" scenario)
    skill_dir = agent_dir / "my-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text("info")

    config = get_config()
    config.agents = [".agents"]
    # Mock agent location to our tmp path
    from jup.models import AgentProvider

    config.custom_agents[".agents"] = AgentProvider(
        name=".agents",
        global_location=str(agent_dir),
        local_location=str(local_agent_dir),
    )

    lock = get_skills_lock(config)
    lock.sources[str(skill_dir)] = SkillSource(
        repo=str(skill_dir),
        source_type=LOCAL_SOURCE_TYPE,
        source_path=str(skill_dir),
        source_layout="single",
        skills=["my-skill"],
    )
    save_skills_lock(config, lock)

    # Run sync - it should NOT delete or unlink my-skill/SKILL.md
    sync_logic(verbose=True, config=config)

    assert (skill_dir / "SKILL.md").exists(), "Sync deleted the source file!"
