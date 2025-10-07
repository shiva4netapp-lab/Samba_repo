# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import types
import typing as t

from ansible import context
from ansible.parsing.vault import VaultSecretsContext
from ansible.utils.context_objects import CLIArgs
from ansible.utils.collection_loader import AnsibleCollectionConfig
from ansible.utils.display import Display

if t.TYPE_CHECKING:
    from ansible.parsing.vault import VaultSecretsContext


class WorkerContext:
    """Context object passed to worker processes via pickling."""

    __slots__ = ('id', 'cliargs', 'collection_config', 'plugin_loaders', 'display_verbosity', 'vault_secrets')

    def __init__(
        self,
        id: int,
        cliargs: CLIArgs,
        collection_config: t.Type[AnsibleCollectionConfig],
        plugin_loaders: types.SimpleNamespace,
        display_verbosity: int,
        vault_secrets: VaultSecretsContext | None,
    ):
        self.id = id
        self.cliargs = cliargs
        self.collection_config = collection_config
        self.plugin_loaders = plugin_loaders
        self.display_verbosity = display_verbosity
        self.vault_secrets = vault_secrets

    def __getstate__(self):
        """Dump state for pickling, converting AnsibleCollectionConfig to dict."""
        return {
            'id': self.id,
            'cliargs': self.cliargs,
            'collection_config': self.collection_config.dump(),
            'plugin_loaders': self.plugin_loaders,
            'display_verbosity': self.display_verbosity,
            'vault_secrets': self.vault_secrets,
        }

    def __setstate__(self, state):
        """Restore state from pickling, keeping collection_config as dict for now."""
        self.id = state['id']
        self.cliargs = state['cliargs']
        self.collection_config = AnsibleCollectionConfig
        self.collection_config.load(state['collection_config'])
        self.plugin_loaders = state['plugin_loaders']
        self.display_verbosity = state['display_verbosity']
        self.vault_secrets = state['vault_secrets']

        # Install context immediately during unpickling so loaders are ready
        self.install()

    def install(self):
        context.CLIARGS = self.cliargs

        display = Display()
        display.verbosity = self.display_verbosity

        finder = AnsibleCollectionConfig.collection_finder
        if finder:
            finder._install()

        if self.vault_secrets:
            VaultSecretsContext.initialize(self.vault_secrets)
