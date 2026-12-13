import logging
import os
from pathlib import Path

from core.cli import printDict
from core.schema import Schema
from core.paths import getTmpDir
from core.module import module_register
from core.context import ctx
from properties import *

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from modules.unpacker import UnpackerModule

logger = logging.getLogger(__name__)


def dump(args):
    pathOrName = args.path_or_schema_name

    if not os.path.exists(pathOrName):
        packPath = getTmpDir() / pathOrName / 'pack'
        if not packPath.exists():
            print(f'{RC}Pack "{packPath}" does not exists{DC}') 
            raise SystemExit(1)
    else:
        packPath = Path(pathOrName)

    ctx.schema = schema = Schema(tryLoad=True)
    unpacker:UnpackerModule = module_register.get('unpacker')

    # open pack for reading
    unpacker.invoke(raw_open=True, path=packPath)

    packConfig = unpacker.packConfig.get()
    packHeader = unpacker.pack._header

    print(f'PACK VERSION: {GC}{packHeader.version}{DC}\n'
          f'{BC}PACK CONFIG:{DC}')
    printDict(packConfig, indent=1)

    unpacker.pack.close()
