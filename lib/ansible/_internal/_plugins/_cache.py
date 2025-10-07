from __future__ import annotations

import functools
import json
import json.encoder
import json.decoder
import typing as t

from ansible import constants as C
from ansible.plugins import loader as plugin_loader

from .._wrapt import ObjectProxy
from .._json._profiles import _cache_persistence


def _rebuild_plugin_interposer(state):
    """Rebuild a PluginInterposer from pickled state."""
    obj = object.__new__(PluginInterposer)
    obj.__setstate__(state)
    return obj


class PluginInterposer(ObjectProxy):
    """Proxies a Cache plugin instance to implement transparent encapsulation of serialized Ansible internal data types."""

    _PAYLOAD_KEY = '__payload__'
    """The key used to store the serialized payload."""

    def __getstate__(self):
        """Pickle the cache plugin instance and optionally its data."""
        cache_data = {}

        # Only serialize cache data for non-persistent caches
        if not self.__wrapped__._persistent:
            try:
                for key in self.__wrapped__.keys():
                    try:
                        cache_data[key] = self.__wrapped__.get(key)
                    except Exception:
                        pass
            except Exception:
                pass

        return {
            'cache_data': cache_data,
            'plugin_name': self.__wrapped__._load_name,
            'plugin_state': self.__wrapped__.__getstate__() if hasattr(self.__wrapped__, '__getstate__') else self.__wrapped__.__dict__.copy(),
        }

    def __setstate__(self, state):
        """Restore the cache plugin instance and optionally its data."""
        from ansible.plugins import loader as plugin_loader

        plugin_name = state.get('plugin_name')
        plugin_state = state.get('plugin_state')

        # Get the cache plugin class (not an instance)
        cache_plugin_class = plugin_loader.cache_loader.get(plugin_name, class_only=True)

        # Create a new instance without calling __init__
        cache_plugin = object.__new__(cache_plugin_class)

        # Restore the plugin's state
        if hasattr(cache_plugin, '__setstate__'):
            cache_plugin.__setstate__(plugin_state)
        else:
            cache_plugin.__dict__.update(plugin_state)

        object.__setattr__(self, '__wrapped__', cache_plugin)

        # Restore cache data for non-persistent caches
        if not cache_plugin._persistent:
            for key, value in state.get('cache_data', {}).items():
                try:
                    self.set(key, value)
                except Exception:
                    pass

    def __reduce_ex__(self, protocol):
        """Support pickling using __getstate__ and __setstate__."""
        return (
            _rebuild_plugin_interposer,
            (self.__getstate__(),),
        )

    def get(self, key: str) -> dict[str, object]:
        return self._decode(self.__wrapped__.get(self._get_key(key)))

    def set(self, key: str, value: dict[str, object]) -> None:
        self.__wrapped__.set(self._get_key(key), self._encode(value))

    def keys(self) -> t.Sequence[str]:
        return [k for k in (self._restore_key(k) for k in self.__wrapped__.keys()) if k is not None]

    def contains(self, key: t.Any) -> bool:
        return self.__wrapped__.contains(self._get_key(key))

    def delete(self, key: str) -> None:
        self.__wrapped__.delete(self._get_key(key))

    @classmethod
    def _restore_key(cls, wrapped_key: str) -> str | None:
        prefix = cls._get_wrapped_key_prefix()

        if not wrapped_key.startswith(prefix):
            return None

        return wrapped_key[len(prefix) :]

    @classmethod
    @functools.cache
    def _get_wrapped_key_prefix(cls) -> str:
        return f's{_cache_persistence._Profile.schema_id}_'

    @classmethod
    def _get_key(cls, key: str) -> str:
        """Augment the supplied key with a schema identifier to allow for side-by-side caching across incompatible schemas."""
        return f'{cls._get_wrapped_key_prefix()}{key}'

    def _encode(self, value: dict[str, object]) -> dict[str, object]:
        return {self._PAYLOAD_KEY: json.dumps(value, cls=_cache_persistence.Encoder)}

    def _decode(self, value: dict[str, t.Any]) -> dict[str, object]:
        return json.loads(value[self._PAYLOAD_KEY], cls=_cache_persistence.Decoder)
