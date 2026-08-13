"""Universal Coder JARVIS plugin."""

from typing import Any
from jarvis.plugins.base import JarvisPlugin
from jarvis.services.coder import CoderService


class Plugin(JarvisPlugin):
    name = "coder"
    version = "1.0.0"
    description = "Universal Coder Agent to generate source code in any language"
    capabilities = ["write_code", "explain_code"]

    async def on_load(self) -> None:
        self.coder = CoderService()

    async def invoke(self, action: str, params: dict[str, Any]) -> Any:
        if action == "write_code":
            prompt = params.get("prompt")
            language = params.get("language", "Python")
            file_path = params.get("file_path")
            if not prompt:
                raise ValueError("Parameter 'prompt' is required")
            res = await self.coder.write_code(prompt, language, file_path)
            return res
            
        if action == "explain_code":
            code = params.get("code")
            if not code:
                raise ValueError("Parameter 'code' is required")
            # Simple explanation using LLM
            messages = [
                {
                    "role": "system",
                    "content": "You are JARVIS, a helpful programming expert. Explain the following code briefly and clearly.",
                },
                {"role": "user", "content": code},
            ]
            explanation = await self.coder.llm.chat(messages, timeout=30.0)
            return {"explanation": explanation}
            
        raise ValueError(f"Unknown action: {action}")
