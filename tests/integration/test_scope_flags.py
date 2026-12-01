import pytest
from typer.testing import CliRunner
from jup.main import app
from jup.config import get_skills_lock, save_skills_lock, JupConfig, get_scope_dir
from jup.models import SkillSource, ScopeType
import shutil
from pathlib import Path

runner = CliRunner()

def test_add_remove_list_sync_scope_flags(mock_jup_dir, tmp_path):
    # Setup local and user lockfiles
    user_config = JupConfig(scope=ScopeType.USER)
    local_config = JupConfig(scope=ScopeType.LOCAL)
    
    # Ensure directories exist
    get_scope_dir(user_config).mkdir(parents=True, exist_ok=True)
    get_scope_dir(local_config).mkdir(parents=True, exist_ok=True)

    # 1. Test 'add' with --user and --local
    # Mock a local skill directory
    skill_dir = tmp_path / "test-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text("test skill")

    # Add to user scope even if default might be local (or vice versa)
    result = runner.invoke(app, ["add", str(skill_dir), "--user"])
    assert result.exit_code == 0
    
    user_lock = get_skills_lock(user_config)
    local_lock = get_skills_lock(local_config)
    
    assert str(skill_dir.resolve()) in user_lock.sources
    assert str(skill_dir.resolve()) not in local_lock.sources

    # Add to local scope
    result = runner.invoke(app, ["add", str(skill_dir), "--local"])
    assert result.exit_code == 0
    
    local_lock = get_skills_lock(local_config)
    assert str(skill_dir.resolve()) in local_lock.sources

    # 2. Test 'list' with --user and --local
    result = runner.invoke(app, ["list", "--user"])
    assert result.exit_code == 0
    assert "User" in result.stdout
    assert "test-skill" in result.stdout or "test-s" in result.stdout

    result = runner.invoke(app, ["list", "--local"])
    assert result.exit_code == 0
    assert "Local" in result.stdout
    assert "test-skill" in result.stdout or "test-s" in result.stdout

    # 3. Test 'remove' with --local while default is user
    # Force default scope to USER in config file if possible, or just assume it is default
    with patch("jup.commands.remove.get_config") as mock_get_config:
        mock_get_config.return_value = JupConfig(scope=ScopeType.USER)
        
        # This should remove from LOCAL because of the flag
        result = runner.invoke(app, ["remove", "test-skill", "--local", "--yes"])
        assert result.exit_code == 0
        
        local_lock = get_skills_lock(local_config)
        assert str(skill_dir.resolve()) not in local_lock.sources
        
        user_lock = get_skills_lock(user_config)
        assert str(skill_dir.resolve()) in user_lock.sources

    # 4. Test 'sync' with --user
    # (Sync is harder to verify without complex setup, but we can check it doesn't crash)
    result = runner.invoke(app, ["sync", "--user"])
    assert result.exit_code == 0

from unittest.mock import patch

def test_mutually_exclusive_flags(mock_jup_dir):
    result = runner.invoke(app, ["list", "--user", "--local"])
    assert result.exit_code != 0
    assert "mutually exclusive" in result.stdout

    result = runner.invoke(app, ["add", "some/repo", "--user", "--local"])
    assert result.exit_code != 0
    assert "mutually exclusive" in result.stdout

    result = runner.invoke(app, ["remove", "some-skill", "--user", "--local", "--yes"])
    assert result.exit_code != 0
    assert "mutually exclusive" in result.stdout

    result = runner.invoke(app, ["sync", "--user", "--local"])
    assert result.exit_code != 0
    assert "mutually exclusive" in result.stdout
