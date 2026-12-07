import os
from pathlib import Path
import shutil

from core.config_registry import D
from core.module import Module
from core.pack import Pack, PackConfig
from core.paths import getTmpDir
from .body import *

class UnpackerModule(Module):
    name = 'unpacker'
    description = 'This module opens local pack and restores it\'s content\n' \
                  '\n' \
                  'Invoke args:\n' \
                  '- `path` [str?] -> pack path override; when set, restoreFolder must be set manually\n' \
                  '- `raw_open` [bool?] -> open pack without unpacking it'

    archiverType = [
        'internal'
    ]
    archiverModules = [
        'archiver.internal'
    ]

    restoredFolder:Path
    packPath:Path
    packConfig:PackConfig
    packStream:VFile
    pack:Pack
    restoreToRestored = False

    def entry(self):
        if self.invokeArgs.get('path'):
            self.packPath =  self.invokeArgs.get('path')
        else:
            self.packPath = getTmpDir() / ctx.schema.name / 'pack'
            
            self.restoredFolder = getTmpDir() / ctx.schema.name / 'restored'
            if self.restoredFolder.exists():
                shutil.rmtree(self.restoredFolder)
            os.makedirs(self.restoredFolder, exist_ok=True)

        self.packConfig = PackConfig()
        self.packConfig.schema = ctx.schema

        entry()

    def registerCommandArguments(self):
        self.argGroup.add_argument('-p', '--password', help='Set password')

    def registerSchemaParams(self):
        ...

    def registerAppConfigs(self):
        self.app_config_registry.register(
            'restore.allow_local_replace',
            bool,
            False,
            'Allow replace local files with files from pack; otherwise restored files/folders will have "-restored" suffix'
        )
        self.app_config_registry.register(
            'restore.restore_to_restored_if_path_invalid',
            bool,
            True,
            'Restore to "restored" folder if target path is invalid'
        )
