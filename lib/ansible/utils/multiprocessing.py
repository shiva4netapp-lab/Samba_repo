# Copyright (c) 2019 Matt Martz <matt@sivel.net>
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import multiprocessing

FORKSERVER_PRELOAD_MODULES = [
    'ansible.executor.task_executor',
    'ansible.plugins.loader',
    'ansible.constants',
    'ansible.playbook.task',
    'ansible.playbook.play_context',
    'ansible.inventory.host',
    'ansible.parsing.dataloader',
    'ansible.context',
    'ansible.utils.context_objects',
    'ansible.utils.display',
    'ansible.utils.collection_loader',
    'ansible.template',
    'ansible.module_utils.common.text.converters',
    'ansible.errors',
    'ansible._internal._errors',
    'ansible.executor.task_result',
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
