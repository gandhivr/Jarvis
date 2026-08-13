"""Example JARVIS plugin."""

from typing import Any

from jarvis.plugins.base import JarvisPlugin


class Plugin(JarvisPlugin):
    name = "example"
    version = "1.0.0"
    description = "Example plugin demonstrating the plugin API"
    capabilities = ["greet", "echo"]

    async def on_load(self) -> None:
        pass

    async def invoke(self, action: str, params: dict[str, Any]) -> Any:
        if action == "greet":
            return {"message": f"Hello, {params.get('name', 'sir')}."}
        if action == "echo":
            return {"echo": params.get("text", "")}
        raise ValueError(f"Unknown action: {action}")
