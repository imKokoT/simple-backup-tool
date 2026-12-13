import logging
from googleapiclient.discovery import build
from httplib2 import ServerNotFoundError
from googleapiclient.errors import HttpError
from google.auth.exceptions import RefreshError

from core.app_config import config
from core.cli import humanSize
from core.context import ctx
from core.vfs import size
from .tools import authenticate, getStorageQuota
from .drive import *

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from . import CloudGoogleDriveModule

logger = logging.getLogger(__name__)


def entry():
    module:CloudGoogleDriveModule = ctx.currentModule
    schema = ctx.schema
    args = ctx.args

    if module.invokeArgs['action'] == 'send':
        send()
    elif module.invokeArgs['action'] == 'download':
        download()


def send():
    module:CloudGoogleDriveModule = ctx.currentModule
    schema = ctx.schema
    args = ctx.args

    logger.info('authenticating Google Drive credentials')
    module.creds = creds = authenticate()
    
    try:
        logger.info('building service')
        module.service = build("drive", "v3", credentials=creds)

        if module.serviceCred and not schema.get('root'):
            logger.error('schema.root is required if you use service credentials')
            raise SystemExit(1)

        if module.serviceCred:
            deleteAllNonShared()

        folderId = getDestination(schema.get('destination'), schema.get('root'))

        # cleanup main backup if related config is true
        # otherwise rename it to .old before upload
        if config.get('backup.delete_old_before_upload'):
            cleanup(folderId)
        else:
            rename(folderId, f'{ctx.schema.name}.archive', f'{ctx.schema.name}.archive.old')

        quota = getStorageQuota()
        availableSpace = quota['limit'] - quota['usage']
        archiveSize = size(getTmpDir() / ctx.schema.name / 'pack')
        logger.debug(f'storage quota: {quota}')

        if archiveSize > availableSpace:
            logger.error(f'archive too large: actual archive size={humanSize(archiveSize)},'
                         f' while available space={humanSize(availableSpace)}')
            raise SystemExit(1)

        logger.info('sending pack to the cloud...')
        sendArchive(folderId)

        logger.info(f'archive was sent to the cloud successfully!')

        # if upload is success deleted .old backup
        # according related setting
        if not config.get('backup.delete_old_before_upload'):
            cleanup(folderId)

    except (HttpError, RefreshError) as e:
        logger.error(f'failed to backup; error: {e}')
        raise SystemExit(1)
    except ServerNotFoundError as e:
        logger.error(f'failed to backup; possibly network error: {e}')
        raise SystemExit(1)


def download():
    module:CloudGoogleDriveModule = ctx.currentModule
    schema = ctx.schema
    args = ctx.args

    # set args to schema
    schema.set('credentials', args.credentials)
    schema.set('destination', args.destination)
    schema.set('cloud', args.cloud)

    logger.info('authenticating Google Drive credentials')
    module.creds = creds = authenticate()

    try:
        logger.info('building service')
        module.service = build("drive", "v3", credentials=creds)

        if module.serviceCred and not schema.get('root'):
            logger.error('schema.root is required if you use service credentials')
            raise SystemExit(1)
        
        folderId = getDestination(schema.get('destination'), schema.get('root'))

        logger.info('downloading pack from the cloud...')
        downloadArchive(folderId)

        logger.info(f'archive was downloaded to a local folder successfully!')

    except (HttpError, RefreshError) as e:
        logger.error(f'failed to restore; error: {e}')
        raise SystemExit(1)
    except ServerNotFoundError as e:
        logger.error(f'failed to restore; possibly network error: {e}')
        raise SystemExit(1)
