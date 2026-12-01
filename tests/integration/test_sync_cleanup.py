import os
from pathlib import Path
from typer.testing import CliRunner
from jup.main import app
from jup.config import get_config, get_skills_storage_dir

runner = CliRunner()

def test_sync_orphan_cleanup(isolated_env, tmp_path):
    # 1. Create a mock repo and skill
    repo_dir = tmp_path / "mock_repo"
    repo_dir.mkdir()
    (repo_dir / "skill-a").mkdir()
    (repo_dir / "skill-a" / "SKILL.md").write_text("Skill A content")
    (repo_dir / "skill-b").mkdir()
    (repo_dir / "skill-b" / "SKILL.md").write_text("Skill B content")

    # 2. Mock Agent directory
    agent_dir = tmp_path / "agent_skills"
    agent_dir.mkdir()

    # 3. Configure jup to use this agent
    # We use config set to add the agent and then we need to mock its location
    # Or more easily, we can just use the custom_agents in the config object
    # But let's use the CLI to be more realistic.
    # Actually, jup currently doesn't have a CLI to add custom agents easily,
    # they are usually hardcoded or in config.
    
    # Let's mock the get_all_agents to return our test agent
    from unittest.mock import patch
    from jup.models import AgentProvider, DEFAULT_AGENTS
    
    all_agents = DEFAULT_AGENTS.copy()
    all_agents["test-agent"] = AgentProvider(
        name="test-agent",
        global_location=str(agent_dir),
        local_location=str(agent_dir)
    )

    with patch("jup.config.get_all_agents") as mock_config_agents, \
         patch("jup.core.sync.get_all_agents") as mock_sync_agents, \
         patch("jup.commands.remove.get_all_agents") as mock_remove_agents:
        mock_config_agents.return_value = all_agents
        mock_sync_agents.return_value = all_agents
        mock_remove_agents.return_value = all_agents
        
        # Set config
        runner.invoke(app, ["config", "set", "agents", "test-agent"])
        
        # 4. Add skills
        # We'll use local source to avoid git clone
        result = runner.invoke(app, ["add", str(repo_dir)])
        if result.exit_code != 0:
            print(f"Add output: {result.stdout}")
            print(f"Add error: {result.exception}")
        assert result.exit_code == 0
        assert "Successfully added 2 local skills" in result.stdout
        
        # Verify they are synced to agent_dir
        assert (agent_dir / "skill-a").is_symlink()
        assert (agent_dir / "skill-b").is_symlink()
        
        # 5. Remove one skill
        result = runner.invoke(app, ["remove", "skill-a", "--yes"])
        assert result.exit_code == 0
        
        # 6. Sync
        result = runner.invoke(app, ["sync"])
        assert result.exit_code == 0
        
        # VERIFY: skill-a should be gone, skill-b should remain
        # In current implementation, skill-a will still be there!
        skill_a_exists = (agent_dir / "skill-a").exists() or (agent_dir / "skill-a").is_symlink()
        skill_b_exists = (agent_dir / "skill-b").exists()
        
        print(f"Skill A exists: {skill_a_exists}")
        print(f"Skill B exists: {skill_b_exists}")
        
        # This assertion is expected to FAIL before the fix
        assert not skill_a_exists, "Orphaned skill-a should have been cleaned up"
        assert skill_b_exists, "Skill-b should still be there"

def test_deactivated_agent_cleanup(isolated_env, tmp_path):
    # 1. Create mock repo
    repo_dir = tmp_path / "mock_repo"
    repo_dir.mkdir()
    (repo_dir / "skill-c").mkdir()
    (repo_dir / "skill-c" / "SKILL.md").write_text("Skill C content")

    # 2. Mock Agent directory
    agent_dir = tmp_path / "agent_skills"
    agent_dir.mkdir()

    from unittest.mock import patch
    from jup.models import AgentProvider, DEFAULT_AGENTS
    
    test_agent = AgentProvider(
        name="test-agent",
        global_location=str(agent_dir),
        local_location=str(agent_dir)
    )
    all_agents = DEFAULT_AGENTS.copy()
    all_agents["test-agent"] = test_agent

    with patch("jup.config.get_all_agents") as mock_agents:
        mock_agents.return_value = all_agents
        
        # Set agent and add skill
        runner.invoke(app, ["config", "set", "agents", "test-agent"])
        result = runner.invoke(app, ["add", str(repo_dir)])
        assert result.exit_code == 0
        
        assert (agent_dir / "skill-c").is_symlink()

        # Now remove the agent from active agents
        runner.invoke(app, ["config", "set", "agents", ""]) # No agents
        
        # Sync again
        runner.invoke(app, ["sync"])
        
        # VERIFY: skill-c should be gone from the now-inactive agent_dir
        # Only if it points to jup storage. 
        # Wait, our local add might not point to jup storage if it's not downloaded.
        # Let's check where it points.
        link_target = (agent_dir / "skill-c").resolve()
        print(f"Link target: {link_target}")
        
        skill_c_exists = (agent_dir / "skill-c").exists() or (agent_dir / "skill-c").is_symlink()
        assert not skill_c_exists, "Skill-c should have been cleaned up from deactivated agent"
