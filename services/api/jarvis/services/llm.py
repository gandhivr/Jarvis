"""LLM routing: Ollama and OpenAI."""

import json
import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx
from openai import APIError, AsyncOpenAI, RateLimitError

from jarvis.core.config import get_settings
from jarvis.core.exceptions import OfflineError, ProviderError

logger = logging.getLogger("jarvis.services.llm")

SYSTEM_PROMPT = """You are JARVIS, an advanced AI desktop assistant inspired by Iron Man's JARVIS.
You help the user with productivity, computer control, research, and organization.
Be concise, capable, and professional with a subtle wit.
When you can perform an action via tools, explain what you did clearly.
Keep responses short and direct unless detail is requested."""

# Module-level singletons — reuse connections across requests
_openai_client: AsyncOpenAI | None = None
_ollama_client: httpx.AsyncClient | None = None


def _get_openai_client(api_key: str) -> AsyncOpenAI:
    global _openai_client
    if _openai_client is None or _openai_client.api_key != api_key:
        _openai_client = AsyncOpenAI(api_key=api_key)
    return _openai_client


def _get_ollama_client() -> httpx.AsyncClient:
    global _ollama_client
    if _ollama_client is None or _ollama_client.is_closed:
        _ollama_client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=5.0, read=600.0, write=10.0, pool=5.0),
            limits=httpx.Limits(max_connections=5, max_keepalive_connections=2),
        )
    return _ollama_client


class LLMService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def is_ollama_available(self) -> bool:
        try:
            client = _get_ollama_client()
            r = await client.get(f"{self.settings.ollama_base_url}/api/tags", timeout=3.0)
            return r.status_code == 200
        except Exception:
            return False

    def _get_gemini_keys(self) -> list[str]:
        val = self.settings.gemini_api_key or ""
        return [k.strip() for k in val.split(",") if k.strip()]

    def _get_openai_keys(self) -> list[str]:
        val = self.settings.openai_api_key or ""
        return [k.strip() for k in val.split(",") if k.strip()]

    async def is_openai_available(self) -> bool:
        return bool(self._get_openai_keys()) and not self.settings.offline_mode

    async def is_gemini_available(self) -> bool:
        if self.settings.offline_mode:
            return False
        keys = self._get_gemini_keys()
        return any(k.startswith("AIzaSy") or k.startswith("AQ.") for k in keys)

    def classify_query(self, prompt: str) -> str:
        """Classify query complexity.
        Returns 'local' for simple commands/conversations, and 'cloud' for complex research/coding."""
        clean = prompt.lower().strip()
        
        # 1. Very short messages/greetings/basic status checks
        words = clean.split()
        if len(words) <= 4:
            greetings = {"hi", "hello", "hey", "hola", "yo", "greetings", "good morning", "good evening", "good afternoon"}
            if any(g in clean for g in greetings) or "status" in clean or "system" in clean or "uptime" in clean:
                return "local"
        
        # 2. Cloud/Complex keywords: code generation, deep explanations, search requests (checked first)
        cloud_keywords = [
            "explain", "how do i", "how does", "what is the difference",
            "write code", "implement", "create a script", "programming", "python", "javascript", "html", "css",
            "calculator", "portfolio", "write a script", "write a page", "autopilot", "architect", "reviewer",
            "developer", "qa report", "implementation plan", "code review", "refactor", "optimize",
            "search", "web", "google", "lookup", "find online", "find info on",
            "summary of", "summarize the article", "translate", "write an essay",
            "compare", "pros and cons", "quantum", "physics", "math", "calculate"
        ]
        if any(kw in clean for kw in cloud_keywords):
            return "cloud"

        # 3. Local control / OS commands / System metrics keywords
        local_keywords = [
            "open", "launch", "run", "close", "kill", "terminate",
            "folder", "file", "directory", "desktop", "music", "play", "stop",
            "volume", "mute", "unmute", "calendar", "meeting", "reminder",
            "schedule", "note", "memo", "write note", "reminder for", "remind me",
            "screenshot", "ocr", "read screen", "display", "monitor", "stats",
            "restart", "shutdown", "cpu", "ram", "usage", "system", "memory"
        ]
        if any(kw in clean for kw in local_keywords):
            return "local"
            
        # Default fallback: route to cloud for maximum intelligence if not sure
        return "cloud"

    async def resolve_provider(self, prompt: str | None = None) -> str:
        provider = self.settings.llm_provider

        # Fast path — no network ping needed
        if provider == "ollama":
            return "ollama"
        if provider == "openai" and await self.is_openai_available():
            return "openai"
        if provider == "gemini" and await self.is_gemini_available():
            return "gemini"

        if self.settings.offline_mode:
            if await self.is_ollama_available():
                return "ollama"
            raise OfflineError("Offline mode: Ollama unavailable")

        # Auto mode — dynamic classification based on prompt complexity
        if provider == "auto":
            if prompt:
                classification = self.classify_query(prompt)
                if classification == "local" and await self.is_ollama_available():
                    logger.info("Intelligent routing: local query routed to Ollama")
                    return "ollama"
            if await self.is_openai_available():
                return "openai"
            if await self.is_gemini_available():
                return "gemini"
            if await self.is_ollama_available():
                return "ollama"
            raise ProviderError("No LLM provider available")


    async def chat(
        self,
        messages: list[dict[str, str]],
        tools: list[dict] | None = None,
        timeout: float | None = None,
        num_predict: int | None = None,
    ) -> str:
        prompt = None
        if messages:
            for m in reversed(messages):
                if m.get("role") == "user":
                    prompt = m.get("content")
                    break
        provider = await self.resolve_provider(prompt)
        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}, *messages]
        
        provider_setting = self.settings.llm_provider
        is_explicit = provider_setting in ("openai", "gemini", "ollama")

        if provider == "openai":
            try:
                return await self._chat_openai(full_messages, tools, timeout, num_predict)
            except Exception as e:
                if is_explicit:
                    raise ProviderError(f"OpenAI API error: {e}") from e
                logger.warning("OpenAI failed (%s), trying Ollama fallback", e)
                if await self.is_ollama_available():
                    return await self._chat_ollama(full_messages, timeout, num_predict)
                raise ProviderError(
                    "OpenAI quota or billing issue. Add credits at platform.openai.com "
                    "or install Ollama for free local AI."
                ) from e
        elif provider == "gemini":
            try:
                return await self._chat_gemini(full_messages, tools, timeout, num_predict)
            except Exception as e:
                if is_explicit:
                    raise ProviderError(f"Gemini API error: {e}") from e
                logger.warning("Gemini failed (%s), trying Ollama fallback", e)
                if await self.is_ollama_available():
                    return await self._chat_ollama(full_messages, timeout, num_predict)
                raise ProviderError(f"Gemini API error: {e}") from e
        return await self._chat_ollama(full_messages, timeout, num_predict)

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
    ) -> AsyncIterator[str]:
        prompt = None
        if messages:
            for m in reversed(messages):
                if m.get("role") == "user":
                    prompt = m.get("content")
                    break
        provider = await self.resolve_provider(prompt)
        full_messages = [{"role": "system", "content": SYSTEM_PROMPT}, *messages]

        if provider == "openai":
            async for token in self._stream_openai(full_messages):
                yield token
        elif provider == "gemini":
            async for token in self._stream_gemini(full_messages):
                yield token
        else:
            async for token in self._stream_ollama(full_messages):
                yield token

    async def _chat_openai(
        self,
        messages: list[dict],
        tools: list[dict] | None,
        timeout: float | None = None,
        num_predict: int | None = None,
    ) -> str:
        keys = self._get_openai_keys()
        if not keys:
            raise ProviderError("No OpenAI API keys configured")

        last_error = None
        for key in keys:
            try:
                client = _get_openai_client(key)
                kwargs: dict[str, Any] = {
                    "model": self.settings.openai_model,
                    "messages": messages,
                }
                if tools:
                    kwargs["tools"] = tools
                    kwargs["tool_choice"] = "auto"
                if timeout:
                    kwargs["timeout"] = timeout
                if num_predict:
                    kwargs["max_tokens"] = num_predict

                response = await client.chat.completions.create(**kwargs)
                choice = response.choices[0]
                if choice.message.tool_calls:
                    return json.dumps(
                        [{"name": tc.function.name, "arguments": tc.function.arguments} for tc in choice.message.tool_calls]
                    )
                return choice.message.content or ""
            except Exception as e:
                logger.warning("OpenAI key failover triggered due to error: %s", e)
                last_error = e
        raise ProviderError(f"All OpenAI keys failed. Last error: {last_error}")

    async def _stream_openai(self, messages: list[dict]) -> AsyncIterator[str]:
        keys = self._get_openai_keys()
        if not keys:
            raise ProviderError("No OpenAI API keys configured")

        last_error = None
        for key in keys:
            try:
                client = _get_openai_client(key)
                stream = await client.chat.completions.create(
                    model=self.settings.openai_model,
                    messages=messages,
                    stream=True,
                )
                async for chunk in stream:
                    delta = chunk.choices[0].delta.content
                    if delta:
                        yield delta
                return
            except Exception as e:
                logger.warning("OpenAI streaming key failover triggered due to error: %s", e)
                last_error = e
        raise ProviderError(f"All OpenAI streaming keys failed. Last error: {last_error}")

    async def _chat_gemini(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        timeout: float | None = None,
        num_predict: int | None = None,
    ) -> str:
        keys = self._get_gemini_keys()
        valid_keys = [k for k in keys if k.startswith("AIzaSy") or k.startswith("AQ.")]
        if not valid_keys:
            raise ProviderError("No valid Gemini API keys configured")

        contents = []
        system_instruction = SYSTEM_PROMPT
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "system":
                system_instruction = content
            else:
                gemini_role = "model" if role == "assistant" else "user"
                contents.append({
                    "role": gemini_role,
                    "parts": [{"text": content}]
                })

        payload = {
            "contents": contents,
            "systemInstruction": {
                "parts": [{"text": system_instruction}]
            }
        }
        if num_predict:
            payload["generationConfig"] = {"maxOutputTokens": num_predict}

        last_error = None
        for key in valid_keys:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_model}:generateContent?key={key}"
            try:
                async with httpx.AsyncClient(timeout=timeout or 30.0) as client:
                    r = await client.post(url, json=payload)
                    if r.status_code in (429, 403) or "quota" in r.text.lower() or "limit" in r.text.lower() or "exhausted" in r.text.lower():
                        logger.warning("Gemini key rate limit or quota exceeded (HTTP %d): %s. Failover triggered...", r.status_code, r.text)
                        last_error = ProviderError(f"Gemini API error ({r.status_code}): {r.text}")
                        continue
                    if r.status_code != 200:
                        raise ProviderError(f"Gemini API error ({r.status_code}): {r.text}")
                    data = r.json()
                    try:
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                        return text
                    except (KeyError, IndexError) as e:
                        raise ProviderError(f"Unexpected response format from Gemini: {data}") from e
            except Exception as e:
                logger.warning("Gemini key error occurred: %s. Trying next key...", e)
                last_error = e
        raise ProviderError(f"All Gemini keys failed. Last error: {last_error}")

    async def _stream_gemini(self, messages: list[dict]) -> AsyncIterator[str]:
        keys = self._get_gemini_keys()
        valid_keys = [k for k in keys if k.startswith("AIzaSy") or k.startswith("AQ.")]
        if not valid_keys:
            raise ProviderError("No valid Gemini API keys configured")

        contents = []
        system_instruction = SYSTEM_PROMPT
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "system":
                system_instruction = content
            else:
                gemini_role = "model" if role == "assistant" else "user"
                contents.append({
                    "role": gemini_role,
                    "parts": [{"text": content}]
                })

        payload = {
            "contents": contents,
            "systemInstruction": {
                "parts": [{"text": system_instruction}]
            }
        }

        last_error = None
        for key in valid_keys:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_model}:streamGenerateContent?key={key}"
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    async with client.stream("POST", url, json=payload) as response:
                        if response.status_code in (429, 403):
                            logger.warning("Gemini streaming key rate limit/quota (HTTP %d). Failover triggered...", response.status_code)
                            last_error = ProviderError(f"Gemini streaming error ({response.status_code})")
                            continue
                        if response.status_code != 200:
                            raise ProviderError(f"Gemini streaming error ({response.status_code})")
                        
                        async for line in response.aiter_lines():
                            if not line:
                                continue
                            cleaned = line.strip().lstrip("[, ").rstrip(",]")
                            if not cleaned.startswith("{"):
                                continue
                            try:
                                data = json.loads(cleaned)
                                text = data["candidates"][0]["content"]["parts"][0]["text"]
                                if text:
                                    yield text
                            except Exception:
                                continue
                        return
            except Exception as e:
                logger.warning("Gemini streaming key error: %s. Trying next key...", e)
                last_error = e
        raise ProviderError(f"All Gemini streaming keys failed. Last error: {last_error}")

    async def _chat_ollama(
        self,
        messages: list[dict],
        timeout: float | None = None,
        num_predict: int | None = None,
    ) -> str:
        payload = {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": num_predict or 512,
                "temperature": 0.7,
            },
        }
        client = _get_ollama_client()
        r = await client.post(
            f"{self.settings.ollama_base_url}/api/chat",
            json=payload,
            timeout=timeout or 600.0,
        )
        if r.status_code != 200:
            raise ProviderError(f"Ollama error: {r.text}")
        data = r.json()
        return data.get("message", {}).get("content", "")

    async def _stream_ollama(self, messages: list[dict]) -> AsyncIterator[str]:
        payload = {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": True,
            "options": {
                "num_predict": 512,
                "temperature": 0.7,
            },
        }
        client = _get_ollama_client()
        async with client.stream(
            "POST",
            f"{self.settings.ollama_base_url}/api/chat",
            json=payload,
        ) as response:
            async for line in response.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                content = data.get("message", {}).get("content")
                if content:
                    yield content

    async def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Generate high-dimensional vector embeddings for a list of texts."""
        if not texts:
            return []
        
        provider = await self.resolve_provider()
        if provider == "openai":
            return await self._get_embeddings_openai(texts)
        elif provider == "gemini":
            return await self._get_embeddings_gemini(texts)
        elif provider == "ollama":
            return await self._get_embeddings_ollama(texts)
        
        raise ProviderError(f"No active provider available for embeddings. Active provider resolved to {provider}")

    async def _get_embeddings_openai(self, texts: list[str]) -> list[list[float]]:
        keys = self._get_openai_keys()
        if not keys:
            raise ProviderError("No OpenAI API keys configured")
        
        last_error = None
        for key in keys:
            try:
                client = _get_openai_client(key)
                response = await client.embeddings.create(
                    input=texts,
                    model=self.settings.openai_embedding_model
                )
                sorted_data = sorted(response.data, key=lambda x: x.index)
                return [x.embedding for x in sorted_data]
            except Exception as e:
                logger.warning("OpenAI embedding key failover triggered due to error: %s", e)
                last_error = e
        raise ProviderError(f"All OpenAI embedding keys failed. Last error: {last_error}")

    async def _get_embeddings_gemini(self, texts: list[str]) -> list[list[float]]:
        keys = self._get_gemini_keys()
        valid_keys = [k for k in keys if k.startswith("AIzaSy") or k.startswith("AQ.")]
        if not valid_keys:
            raise ProviderError("No valid Gemini API keys configured")

        model_name = f"models/{self.settings.gemini_embedding_model}"
        requests = [
            {
                "model": model_name,
                "content": {"parts": [{"text": t}]}
            }
            for t in texts
        ]
        payload = {"requests": requests}

        last_error = None
        for key in valid_keys:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_embedding_model}:batchEmbedContents?key={key}"
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    r = await client.post(url, json=payload)
                    if r.status_code != 200:
                        raise ProviderError(f"Gemini embedding API error ({r.status_code}): {r.text}")
                    data = r.json()
                    embeddings = [item["values"] for item in data["embeddings"]]
                    return embeddings
            except Exception as e:
                logger.warning("Gemini embedding key error occurred: %s. Trying next key...", e)
                last_error = e
        raise ProviderError(f"All Gemini embedding keys failed. Last error: {last_error}")

    async def _get_embeddings_ollama(self, texts: list[str]) -> list[list[float]]:
        client = _get_ollama_client()
        model_name = self.settings.ollama_embedding_model
        
        try:
            payload = {
                "model": model_name,
                "input": texts
            }
            r = await client.post(
                f"{self.settings.ollama_base_url}/api/embed",
                json=payload,
                timeout=60.0
            )
            if r.status_code == 200:
                data = r.json()
                if "embeddings" in data:
                    return data["embeddings"]
        except Exception as e:
            logger.debug("Ollama /api/embed batch call failed, trying sequential /api/embeddings: %s", e)

        results = []
        for t in texts:
            payload = {
                "model": model_name,
                "prompt": t
            }
            r = await client.post(
                f"{self.settings.ollama_base_url}/api/embeddings",
                json=payload,
                timeout=30.0
            )
            if r.status_code != 200:
                # Fallback to chat model
                payload["model"] = self.settings.ollama_model
                r = await client.post(
                    f"{self.settings.ollama_base_url}/api/embeddings",
                    json=payload,
                    timeout=30.0
                )
                if r.status_code != 200:
                    raise ProviderError(f"Ollama embedding error: {r.text}")
            data = r.json()
            results.append(data["embedding"])
        return results
