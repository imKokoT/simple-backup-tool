import logging
from .backend import TarBackend
from core.context import ctx
from core.module import module_register
from properties import *

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from . import ArchiverInternalModule
    from modules.packer import PackerModule 
    from modules.unpacker import UnpackerModule

logger = logging.getLogger(__name__)


def entry():
    module:ArchiverInternalModule = ctx.currentModule
    schema = ctx.schema
    args = ctx.args

    if module.invokeArgs['mode'] == 'compress':
        compress()
    elif module.invokeArgs['mode'] == 'setup-decompress':
        setup_decompress()


def compress():
    module:ArchiverInternalModule = ctx.currentModule
    packer:PackerModule = module_register.get('packer')
    schema = ctx.schema

    packConfig = packer.packConfig
    compressFormat:str = schema.get('packer.format')

    if compressFormat not in module.supportedFormats:
        logger.error(f'{module.name} does not support format {compressFormat}; '
                    f'supported formats: {', '.join(module.supportedFormats)}')
        raise SystemExit(1)

    # open archive
    pack = packer.pack
    logger.info(f'open {compressFormat.upper()} archive with {module.name}')
    pack.open(TarBackend(module.invokeArgs['stream']))
    
    pack.pack_data(packConfig)

    pack.dumpConfig(packConfig)
    pack.close()


def setup_decompress():
    module:ArchiverInternalModule = ctx.currentModule
    unpacker:UnpackerModule = module_register.get('unpacker')
    schema = ctx.schema

    # open archive
    pack = unpacker.pack
    pack.open(TarBackend(module.invokeArgs['stream']))
    unpacker.packConfig = pack.readConfig()
