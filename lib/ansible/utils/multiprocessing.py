# Copyright (c) 2019 Matt Martz <matt@sivel.net>
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import multiprocessing

FORKSERVER_PRELOAD_MODULES = [
    # IMPORTANT: This must be first to prevent thread creation during preload
    'ansible.executor.process.forkserver_guard',
    'ansible._internal._errors',
    'ansible.constants',
    'ansible.context',
    'ansible.errors',
    'ansible.executor.process.context',
    'ansible.executor.task_executor',
    'ansible.executor.task_result',
    'ansible.inventory.host',
    'ansible.module_utils.common.text.converters',
    'ansible.module_utils.compat.paramiko',
    'ansible.modules',
    'ansible.parsing.dataloader',
    'ansible.playbook.play_context',
    'ansible.playbook.role.include',
    'ansible.playbook.role_include',
    'ansible.playbook.task',
    'ansible.playbook.task_include',
    'ansible.plugins.action.normal',
    'ansible.plugins.cache',
    'ansible.plugins.cache.memory',
    'ansible.plugins.connection',
    'ansible.plugins.connection.ssh',
    'ansible.plugins.doc_fragments',
    'ansible.plugins.doc_fragments.connection_pipelining',
    'ansible.plugins.doc_fragments.shell_common',
    'ansible.plugins.loader',
    'ansible.plugins.shell',
    'ansible.plugins.shell.powershell',
    'ansible.plugins.shell.sh',
    'ansible.template',
    'ansible.utils.collection_loader',
    'ansible.utils.context_objects',
    'ansible.utils.display',
    'ansible.utils.ssh_functions',
]

# Explicit multiprocessing context using the fork start method
# This exists as a compat layer now that Python3.8 has changed the default
# start method for macOS to ``spawn`` which is incompatible with our
# code base currently
#
# This exists in utils to allow it to be easily imported into various places
# without causing circular import or dependency problems
context = multiprocessing.get_context('forkserver')
context.set_forkserver_preload(FORKSERVER_PRELOAD_MODULES)
