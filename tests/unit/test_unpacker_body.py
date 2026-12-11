import pytest
from pathlib import Path
from unittest.mock import patch
from src.modules.unpacker.body import selectRestorePath, askAnotherPath

class MockPackConfig:
    def __init__(self, target_files, target_folders):
        self.targetFiles = target_files
        self.targetFolders = target_folders

class MockUnpackerModule:
    def __init__(self, target_files, target_folders, restored_folder):
        self.packConfig = MockPackConfig(target_files, target_folders)
        self.restoredFolder = Path(restored_folder)
        self.restoreToRestored = False

def mock_resolve(self):
    return self

@pytest.fixture
def mock_ctx():
    with patch('src.modules.unpacker.body.ctx') as mock_ctx:
        yield mock_ctx

@pytest.fixture
def mock_config():
    with patch('src.modules.unpacker.body.config') as mock_config:
        yield mock_config

@pytest.fixture
def mock_cli():
    with patch('src.modules.unpacker.body.getConfirm') as mock_confirm:
        yield mock_confirm

@pytest.fixture
def mock_paths():
    with patch('src.modules.unpacker.body.canCreate') as mock_can_create, \
         patch('src.modules.unpacker.body.isValid') as mock_is_valid:
        yield mock_can_create, mock_is_valid

def test_select_restore_path_to_restored(mock_ctx, mock_config, mock_cli):
    # Scenario: module.restoreToRestored is True
    target_file = "/abs/path/to/file.txt"
    target_folder = "/abs/path/to/folder"
    restored_folder = "/abs/path/to/restored"
    
    module = MockUnpackerModule([target_file], [target_folder], restored_folder)
    mock_ctx.currentModule = module
    
    with patch.object(Path, 'resolve', autospec=True, side_effect=mock_resolve):
        # Test file
        path = Path(target_file)
        result = selectRestorePath(path, 'file')
        # hex(0) is '0x0', [2:] is '0'
        assert result == Path(restored_folder) / f"file.txt (0)"
        
        # Test folder
        path = Path(target_folder)
        result = selectRestorePath(path, 'folder')
        assert result == Path(restored_folder) / f"folder (0)"

def test_select_restore_path_invalid_path_to_restored(mock_ctx, mock_config, mock_cli):
    # Scenario: restoreToRestored is False, but config.restore.restore_to_restored_if_path_invalid is True
    target_file = "/abs/path/to/file.txt"
    target_folder = "/abs/path/to/folder"
    restored_folder = "/abs/path/to/restored"
    
    module = MockUnpackerModule([target_file], [target_folder], restored_folder)
    mock_ctx.currentModule = module
    mock_config.get.return_value = True
    
    # Path that doesn't exist (parent doesn't exist)
    path = Path("/non/existent/parent/file.txt")
    
    with patch.object(Path, 'exists', return_value=False), \
         patch.object(Path, 'resolve', autospec=True, side_effect=mock_resolve):
        # We need to make sure path.resolve() matches something in targetFiles or targetFolders for the index check
        # If it's not there, it raises ValueError.
        
        # Let's fix the test setup to include the invalid path in targetFiles
        module.packConfig.targetFiles = [str(path)]
        
        result = selectRestorePath(path, 'file')
        assert result == Path(restored_folder) / f"file.txt (0)"

def test_select_restore_path_valid_local_replace(mock_ctx, mock_config, mock_cli):
    # Scenario: restoreToRestored is False, path is valid, allow_local_replace is True
    target_file = "/abs/path/to/file.txt"
    target_folder = "/abs/path/to/folder"
    
    module = MockUnpackerModule([target_file], [target_folder], "/tmp/restored")
    mock_ctx.currentModule = module
    mock_config.get.return_value = True # allow_local_replace = True
    
    # Mocking Path methods to avoid real filesystem access
    path = Path(target_file)
    with patch.object(Path, 'exists', return_value=True), \
         patch.object(Path, 'resolve', autospec=True, side_effect=mock_resolve), \
         patch.object(Path, 'mkdir'):
        result = selectRestorePath(path, 'file')
        assert result == path

def test_select_restore_path_valid_no_replace(mock_ctx, mock_config, mock_cli):
    # Scenario: restoreToRestored is False, path is valid, allow_local_replace is False
    target_file = "/abs/path/to/file.txt"
    target_folder = "/abs/path/to/folder"
    
    module = MockUnpackerModule([target_file], [target_folder], "/tmp/restored")
    mock_ctx.currentModule = module
    mock_config.get.return_value = False # allow_local_replace = False
    
    # Mocking Path methods to avoid real filesystem access
    path = Path(target_file)
    with patch.object(Path, 'exists', return_value=True), \
         patch.object(Path, 'resolve', autospec=True, side_effect=mock_resolve):
        result = selectRestorePath(path, 'file')
        assert result.name == "file-restored.txt"

def test_ask_another_path_to_restored(mock_ctx, mock_cli, mock_paths):
    # Scenario: User chooses to restore into restoredFolder
    module = MockUnpackerModule([], [], "/tmp/restored")
    mock_ctx.currentModule = module
    mock_cli.return_value = True # getConfirm('y', ...) returns True
    
    path = Path("/some/invalid/path")
    result = askAnotherPath(path)
    
    assert result == Path("/tmp/restored") / "path"

def test_ask_another_path_new_path(mock_ctx, mock_cli, mock_paths):
    # Scenario: User chooses to restore into another path and provides it
    module = MockUnpackerModule([], [], "/tmp/restored")
    mock_ctx.currentModule = module
    
    # getConfirm('y', ...) returns False (don't go to restoredFolder)
    # getConfirm('n', ...) returns False (don't cancel, want to provide another path)
    mock_cli.side_effect = [False, False]
    
    # mock_paths[0] is canCreate, mock_paths[1] is isValid
    # First call to canCreate returns False to enter the loop; second returns True
    mock_paths[0].side_effect = [False, True]
    # isValid must return True for the provided input
    mock_paths[1].return_value = True
    
    with patch('builtins.input', return_value='/new/valid/path'), \
         patch('os.path.exists', return_value=False):
        result = askAnotherPath(Path("/some/invalid/path"))
        assert result == Path("/new/valid/path")

def test_ask_another_path_cancel(mock_ctx, mock_cli, mock_paths):
    # Scenario: User chooses NOT to restore into another path
    module = MockUnpackerModule([], [], "/tmp/restored")
    mock_ctx.currentModule = module
    
    # getConfirm('y', ...) returns False
    # getConfirm('n', ...) returns True (cancel)
    mock_cli.side_effect = [False, True]
    
    result = askAnotherPath(Path("/some/invalid/path"))
    assert result is None
