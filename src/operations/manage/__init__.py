import logging
import os

from core.paths import getAppDir

from .tools import openWithinEditor
from core.module import Operation
from . import schema_manage
from . import launcher
from . import pack_manage

logger = logging.getLogger(__name__)


class ManageOperation(Operation):
    name = 'manage'
    description = 'Helper to manage application'
    actions = [
        'install-launcher',
        'uninstall-launcher',

        'create-schema',
        'open-schema',
        'list-schemas',
        'verify-schema',

        'dump-pack',

        'config',
    ]

    def registerCommandArguments(self):
        os.makedirs(getAppDir() / 'schemas', exist_ok=True)

        self.action_parsers = self.subparser.add_subparsers(
            dest="action",
            help=f'Possible values: {', '.join(self.actions)}',
            required=True,
        )

        # --- schema manage ---
        createSchema = self.action_parsers.add_parser('create-schema', help='Create a schema from existing template')
        createSchema.set_defaults(func=schema_manage.create)
        
        openSchema = self.action_parsers.add_parser('open-schema', help='Open an existing schema for editing')
        openSchema.add_argument('schema_name')
        openSchema.set_defaults(func=schema_manage.openSchema)

        listSchemas = self.action_parsers.add_parser('list-schemas', help='Show available schemas')
        listSchemas.set_defaults(func=schema_manage.listSchemas)

        verifySchema = self.action_parsers.add_parser('verify-schema', help='Verify schema syntax/parameters/values')
        verifySchema.add_argument('path_or_schema_name')
        verifySchema.set_defaults(func=schema_manage.verifySchema)

        # --- pack manage ---
        dumpPack = self.action_parsers.add_parser('dump-pack', help='Dump pack\'s metadata')
        dumpPack.add_argument('path_or_schema_name')
        dumpPack.set_defaults(func=pack_manage.dump)

        # --- app config ---
        openConfig = self.action_parsers.add_parser('config', help='Open the app configuration for editing')
        openConfig.set_defaults(
            func=lambda args: openWithinEditor(getAppDir() / 'config.yaml')
        )

        # --- launcher script installation ---
        installLauncher = self.action_parsers.add_parser('install-launcher')
        installLauncher.set_defaults(func=launcher.install)

        uninstallLauncher = self.action_parsers.add_parser('uninstall-launcher')
        uninstallLauncher.set_defaults(func=launcher.uninstall)

    def run(self, args):
        ...
