import modules
import operations
from core import app_config, schema
from core.module import module_register
from core.context import ctx
from core.logger import clean
from properties import *
import argparse
import logging
import sys

logger = logging.getLogger(__name__)


def parseArgs(args):
    if len(sys.argv) == 1:
        print(f'SBT v{VERSION} | Copyright {C_YEARS} {COPYRIGHT} ({LINK})')
        clean() # logging cleanup
        return
    
    ctx.parser = parser = argparse.ArgumentParser()
    parser.add_argument('-v', '--verbose', action='store_true', help='verbose output')
    ctx.subparsers = subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # register base params
    app_config.registerBaseSettings()
    schema.registerBaseSettings()

    # register modules
    module_register.register(modules.scan.ScanModule())
    module_register.register(modules.cryptography.CryptographyModule())
    module_register.register(modules.packer.PackerModule())
    module_register.register(modules.unpacker.UnpackerModule())
    module_register.register(modules.archiver_internal.ArchiverInternalModule())
    module_register.register(modules.cloud.CloudModule())
    module_register.register(modules.cloud_google_drive.CloudGoogleDriveModule())
    # init operations
    ctx.operations = [
        operations.BackupOperation(),
        operations.RestoreOperation(),
        operations.ManageOperation()
    ]

    app_config.config.load()

    if app_config.config.get('experimental'):
        logger.warning('Experimental mode is enabled')
    
    # parse command
    try:
        args = ctx.args = parser.parse_args()
    except SystemExit as e:
        clean() # logging cleanup
        raise

    # verbose output logs
    if args.verbose:
        logging.getLogger().setLevel(
            logging.DEBUG
        )

    try:
        args.func(ctx.args)
    except Exception as e:
        if e is SystemExit and e.code == 0:
            return
        
        logger.critical(f'the tool a bit cooked! raise SystemExit exception: {e}', 
                        exc_info=(DEBUG or args.verbose))
        raise SystemExit(1)
    finally:
        clean() # logging cleanup
