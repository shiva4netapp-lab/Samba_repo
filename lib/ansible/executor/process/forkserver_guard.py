# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""
Thread guard for forkserver preload phase.

This module prevents threads from being created during the forkserver preload
phase, which is critical for fork safety. Threads created before a fork can
leave orphaned locks in child processes, causing deadlocks.

This module should be imported first in FORKSERVER_PRELOAD_MODULES.
"""

from __future__ import annotations

import _thread
import sys
import threading
import types


def _blocked_thread_function(*args, **kwargs):
    """Raises an error when called, preventing thread creation."""
    raise RuntimeError(
        "Thread creation blocked during forkserver preload. "
        "Threads cannot be created before the forkserver has forked, "
        "as they would leave orphaned locks in child processes."
    )


# Dummy Thread class - just make __init__ raise an error
_DummyThread = type('_DummyThread', (), {'__init__': _blocked_thread_function})


class _BlockedModule(types.ModuleType):
    """
    Module wrapper that blocks specific attributes and provides lazy access to others.

    This avoids the overhead of copying all attributes while still blocking dangerous ones.
    """

    def __init__(self, name, real_module, blocked_attrs):
        super().__init__(name)
        self._real_module = real_module
        self._blocked_attrs = blocked_attrs

    def __getattr__(self, name):
        if name in ('_real_module', '_blocked_attrs'):
            return object.__getattribute__(self, name)
        if name in self._blocked_attrs:
            return self._blocked_attrs[name]
        return getattr(self._real_module, name)

    def __dir__(self):
        return dir(self._real_module)


def _create_dummy_threading():
    """
    Create a dummy threading module that prevents thread creation.

    This is similar to the old _dummy_thread concept - we create a module
    that blocks Thread creation but allows other threading APIs.
    """
    return _BlockedModule('threading', threading, {'Thread': _DummyThread})


def _create_dummy_thread():
    """
    Create a dummy _thread module that prevents thread creation.

    Guards against low-level thread creation via the _thread C extension.
    """
    return _BlockedModule('_thread', _thread, {
        'start_new_thread': _blocked_thread_function,
        'start_new': _blocked_thread_function,
        'start_joinable_thread': _blocked_thread_function,
    })


def disable_guard() -> None:
    """
    Disable the thread guard, allowing normal thread creation.

    This restores the real threading and _thread modules.
    """
    sys.modules['threading'] = threading
    sys.modules['_thread'] = _thread


def enable_guard() -> None:
    """
    Enable the thread guard, blocking thread creation.

    This replaces threading and _thread with dummy versions.
    """
    sys.modules['threading'] = _create_dummy_threading()
    sys.modules['_thread'] = _create_dummy_thread()


enable_guard()
