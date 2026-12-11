import pytest
import os
import shutil
import sys
from ruamel.yaml import YAML
from pathlib import Path
from tests.integration.tools import run_sbt
from src.core.paths import getAppDir

# Paths to templates
TEMPLATE_DIR = Path("tests/tools/template")
SCHEMA_DIR = Path("tests/tools/template/schemas")
SCHEMAS = [
    "standard.yaml",
    "encryption-aes.yaml",
    "encryption-chacha20poly1305.yaml",
]
yaml = YAML()


@pytest.fixture(scope="module")
def module_env(tmp_path_factory):
    """
    Module-scoped fixture to provide a shared environment for all tests in this module.
    This ensures that state (backups, configs, etc.) persists between test functions.
    """
    base_dir = tmp_path_factory.mktemp("sbt_integration_env")
    if sys.platform == 'win32':
        os.environ["APPDATA"] = str(base_dir)
    elif sys.platform == 'linux':
        os.environ["HOME"] = str(base_dir)
    return base_dir

def get_schema_info(schema_path: Path):
    with open(schema_path, 'r') as f:
        data = yaml.load(f)
    return data

@pytest.mark.parametrize("schema_rel_path", SCHEMAS)
def test_verify_schema(module_env, schema_rel_path, monkeypatch):
    """test verify schema with command `sbt manage verify-schema [schema_name]`"""
    schema_path = SCHEMA_DIR / schema_rel_path
    schema_name = schema_path.stem
    
    # Copy schema to app config directory
    app_dir = getAppDir()
    schema_dest_dir = app_dir / "schemas"
    schema_dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(schema_path, schema_dest_dir / schema_path.name)
    
    # Run command
    result = run_sbt("manage", "verify-schema", schema_name)
    
    assert result.returncode == 0
    assert "verified successfully" in result.stdout

@pytest.mark.parametrize("schema_rel_path", SCHEMAS)
def test_backup_workflow(module_env, schema_rel_path, monkeypatch):
    """test backup workflow with command `sbt --locally backup [schema_name]`"""
    schema_path = SCHEMA_DIR / schema_rel_path
    schema_name = schema_path.stem
    
    # Copy schema to app config directory
    app_dir = getAppDir()
    schema_dest_dir = app_dir / "schemas"
    schema_dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(schema_path, schema_dest_dir / schema_path.name)
    
    # Run command
    result = run_sbt("--locally", "backup", schema_name)
    assert result.returncode == 0

@pytest.mark.parametrize("schema_rel_path", SCHEMAS)
def test_dump_pack(module_env, schema_rel_path, monkeypatch):
    """test dump pack with command `sbt manage dump-pack [schema_name]`"""
    schema_path = SCHEMA_DIR / schema_rel_path
    schema_name = schema_path.stem
    schema_data = get_schema_info(schema_path)

    # Copy schema to app config directory
    app_dir = getAppDir()
    schema_dest_dir = app_dir / "schemas"
    schema_dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(schema_path, schema_dest_dir / schema_path.name)
    
    # Prepare restore command
    cmd = ["manage", "dump-pack", schema_name]
    if "password" in schema_data:
        cmd.insert(0, schema_data["password"])
        cmd.insert(0, '-p')
    
    # Run command
    result = run_sbt(*cmd)
    assert result.returncode == 0
    assert "pack version" in str(result.stdout).lower()
    
    # Check if targets from schema are mentioned in stdout
    schema_data = get_schema_info(schema_path)
    for target in schema_data.get("targets", []):
        target_path = Path(target)
        # Check if target name or full path is in stdout
        assert target_path.name in result.stdout or str(target_path) in result.stdout

@pytest.mark.parametrize("schema_rel_path", SCHEMAS)
def test_restore_workflow(module_env, schema_rel_path, monkeypatch):
    """test restore workflow with command `sbt --locally -p [password] restore [schema_name]`"""
    schema_path = SCHEMA_DIR / schema_rel_path
    schema_name = schema_path.stem
    schema_data = get_schema_info(schema_path)
    
    # Copy schema to app config directory
    app_dir = getAppDir()
    schema_dest_dir = app_dir / "schemas"
    schema_dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(schema_path, schema_dest_dir / schema_path.name)
    
    # Prepare restore command
    cmd = ["--locally", "restore", schema_name]
    if "password" in schema_data:
        cmd.insert(0, schema_data["password"])
        cmd.insert(0, '-p')
    
    # Run command
    result = run_sbt(*cmd, input=[
        'n', # allow replace
        'y'  # restore to restored
    ])
    assert result.returncode == 0
    
    # Find where it was restored. 
    # According to docs, it might be in a 'restored' folder in the TMP directory.
    restored_dirs = list(module_env.glob("**/restored"))
    assert len(restored_dirs) > 0, "No restored directory found"
    
    # Use the first restored directory found
    restored_dir = restored_dirs[0]
    
    # Verify restored data
    for target in schema_data.get("targets", []):
        target_path = Path(target + '(0)')
        
        if target_path.is_file():
            # Find file in restored directory
            found_files = list(restored_dir.rglob(target_path.name))
            assert len(found_files) > 0, f"Restored file {target_path.name} not found in {restored_dir}"
            
            restored_file = found_files[0]
            with open(target_path, 'r') as f_orig, open(restored_file, 'r') as f_rest:
                assert f_orig.read() == f_rest.read()
                
        elif target_path.is_dir():
            # Check directory content and files within
            found_dirs = list(restored_dir.rglob(target_path.name))
            assert len(found_dirs) > 0, f"Restored directory {target_path.name} not found in {restored_dir}"
            
            restored_subdir = found_dirs[0]
            
            # Verification for target-folder specifically to test .sbtignore
            if target_path.name == "target-folder":
                # Check top-file.txt
                tf_files = list(restored_subdir.rglob("top-file.txt"))
                assert len(tf_files) > 0
                with open(TEMPLATE_DIR / "target-folder/top-file.txt", 'r') as f_orig, open(tf_files[0], 'r') as f_rest:
                    assert f_orig.read() == f_rest.read()

                # Check top-file.log (should be ignored)
                tf_logs = list(restored_subdir.rglob("top-file.log"))
                assert len(tf_logs) == 0, "top-file.log should have been ignored"

                # Check sub-folder/file1.txt
                sf_files = list(restored_subdir.rglob("file1.txt"))
                assert len(sf_files) > 0
                with open(TEMPLATE_DIR / "target-folder/sub-folder/file1.txt", 'r') as f_orig, open(sf_files[0], 'r') as f_rest:
                    assert f_orig.read() == f_rest.read()

                # Check sub-folder/file2.log (should NOT be ignored because of !file2.log)
                sf_logs = list(restored_subdir.rglob("file2.log"))
                assert len(sf_logs) > 0, "file2.log should NOT have been ignored"
                with open(TEMPLATE_DIR / "target-folder/sub-folder/file2.log", 'r') as f_orig, open(sf_logs[0], 'r') as f_rest:
                    assert f_orig.read() == f_rest.read()
                
                # Check excluded-folder (should be ignored)
                ex_folders = list(restored_subdir.rglob("excluded-folder"))
                assert len(ex_folders) == 0, "excluded-folder should have been ignored"
