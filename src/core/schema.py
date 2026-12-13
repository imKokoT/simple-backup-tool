from typing import Set
from core.config_registry import ConfigRegistry
from core.paths import *
from properties import *
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.error import YAMLError
import logging

logger = logging.getLogger(__name__)
schema_config_registry = ConfigRegistry('schema_config_registry')


class Schema:
    """Loaded schema file"""
    name:str
    path:Path
    _values:dict[str, object] = {}

    def __init__(self, path:Path = None, tryLoad:bool = False):
        self.path = path
        self._tryLoad = tryLoad
        if path:
            self.name = path.stem
            self.load()
    
    def get(self, key:str):
        if key not in self._values:
            if schema_config_registry.get(key).required:
                logger.error(f'loaded schema requires "{key}" parameter!')
                raise SystemExit(1)
            self._values[key] = schema_config_registry.get(key).default
        return self._values[key]

    def set(self, name:str, value):
        key = schema_config_registry.get(name)
        key.validate(value)
        self._values[name] = value

    def load(self):
        self._loadFile(self.path, visited=set())

    def _loadFile(self, path:Path, visited:Set[Path]):
        logger.debug(f'loading schema "{path}"')

        path = path.resolve()
        if path in visited:
            logger.error(f'include cycle detected: {path}')
            raise SystemExit(1)
        visited.add(path)

        if not path.exists():
            if self._tryLoad:
                logger.warning(f'schema {path} does not exist; the empty one will be used')
                return
            logger.error(f'schema {path} does not exist')
            raise SystemExit(1)

        try:
            with path.open("r", encoding="utf-8") as f:
                data = yaml.load(f)
        except YAMLError as e:
            logger.error(f"invalid schema: {path}\nError: {e}")
            raise SystemExit(1)

        if not isinstance(data, dict):
            logger.error(f"schema\'s root must be a mapping: {path}")
            raise SystemExit(1)

        # include
        includes = data.get("include", [])
        schema_config_registry.get('include').validate(includes)
        
        if isinstance(includes, str):
            includes = [includes]

        for name in includes:
            include_path = (getAppDir() / "schemas" / f"{name}.yaml")
            self._loadFile(include_path, visited)

        # apply overrides
        for k, v in data.items():
            if k == "include": continue
            if k not in schema_config_registry.keys():
                logger.warning(f'unknown schema config key "{k}" in {path}')
                continue
            self.set(k, v)

    def dump(self, **kwargs):
        '''dump schema to file from set values'''
        data = CommentedMap()

        data.yaml_set_start_comment(
            f"The schema template was generated with SBT V{VERSION}"
        )

        for k,v in self._values.items():
            data[k] = v
            ck = schema_config_registry.get(k)

            data.yaml_set_comment_before_after_key(
                ck.name,
                before=f'\n'
            )

            if ck.description and not kwargs.get('disable_comments'):
                if '\n' in ck.description:
                    data.yaml_set_comment_before_after_key(
                        ck.name,
                        before=f'{str(ck.description)}'
                    )
                else:
                    data.yaml_add_eol_comment(str(ck.description), ck.name)

        with self.path.open("w", encoding="utf-8") as f:
            yaml.dump(data, f)

        logger.debug(f"dumped schema to {self.path}")

def registerBaseSettings():
    """build-in schemas parameters"""
    schema_config_registry.register(
        name='include',
        type=(list[str], str),
        default=None,
        description='Include other schema params from config directory; requires schema\'s name'
    )
    schema_config_registry.register(
        name='password',
        type=str,
        default=None
    )
    schema_config_registry.register(
        name='app_config_override',
        type=dict,
        default=None,
        description='override app config params for this session; works only for operation-related params'
    )
