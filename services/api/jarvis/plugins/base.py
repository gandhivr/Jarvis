"""Plugin protocol and manager."""

import importlib.util
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from jarvis.core.config import get_settings

logger = logging.getLogger("jarvis.plugins")


class JarvisPlugin(ABC):
    name: str = "unnamed"
    version: str = "0.0.0"
    description: str = ""
    capabilities: list[str] = []

    @abstractmethod
    async def on_load(self) -> None:
        pass

    @abstractmethod
    async def invoke(self, action: str, params: dict[str, Any]) -> Any:
        pass

    async def on_unload(self) -> None:
        pass


class PluginManager:
    def __init__(self) -> None:
        self._plugins: dict[str, JarvisPlugin] = {}

    async def load_all(self) -> None:
        plugins_dir = get_settings().resolved_plugins_dir
        repo_plugins = Path(__file__).resolve().parents[4] / "plugins"
        search_dirs = [plugins_dir]
        if repo_plugins.exists():
            search_dirs.append(repo_plugins)
        seen: set[str] = set()
        for base in search_dirs:
            for path in base.glob("*/plugin.py"):
                if path.parent.name in seen:
                    continue
                seen.add(path.parent.name)
                try:
                    await self.load_plugin(path.parent)
                except Exception as e:
                    logger.exception("Failed to load plugin %s: %s", path, e)

    async def load_plugin(self, plugin_dir: Path) -> JarvisPlugin | None:
        plugin_file = plugin_dir / "plugin.py"
        if not plugin_file.exists():
            return None

        spec = importlib.util.spec_from_file_location(
            f"jarvis_plugin_{plugin_dir.name}",
            plugin_file,
        )
        if not spec or not spec.loader:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        plugin_cls = getattr(module, "Plugin", None)
        if not plugin_cls:
            logger.warning("No Plugin class in %s", plugin_file)
            return None

        instance: JarvisPlugin = plugin_cls()
        await instance.on_load()
        self._plugins[instance.name] = instance
        logger.info("Loaded plugin: %s v%s", instance.name, instance.version)
        return instance

    def list_plugins(self) -> list[dict]:
        return [
            {
                "name": p.name,
                "version": p.version,
                "description": p.description,
                "capabilities": p.capabilities,
            }
            for p in self._plugins.values()
        ]

    async def invoke(self, name: str, action: str, params: dict) -> Any:
        plugin = self._plugins.get(name)
        if not plugin:
            raise KeyError(f"Plugin not found: {name}")
        return await plugin.invoke(action, params)

    async def reload(self) -> None:
        for p in self._plugins.values():
            await p.on_unload()
        self._plugins.clear()
        await self.load_all()
