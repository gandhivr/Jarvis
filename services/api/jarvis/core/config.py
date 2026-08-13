"""Application configuration."""

import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_data_dir() -> Path:
    if sys.platform == "win32":
        return Path.home() / "AppData" / "Roaming" / "Jarvis"
    return Path.home() / ".config" / "jarvis"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="JARVIS_",
        extra="ignore",
    )

    app_name: str = "JARVIS"
    version: str = "1.0.0"
    host: str = "127.0.0.1"
    port: int = 8765
    debug: bool = False

    data_dir: Path = _default_data_dir()
    db_filename: str = "jarvis.db"
    plugins_dir: Path | None = None
    logs_dir: Path | None = None

    api_key: str | None = None

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-1.5-flash"

    llm_provider: str = "auto"  # auto | ollama | openai | gemini
    offline_mode: bool = False

    whisper_model: str = "base"
    whisper_cpu_threads: int = 4
    enable_workspace_watcher: bool = True
    enable_command_guard: bool = True
    watcher_poll_interval_seconds: int = 10
    wake_word_phrase: str = "hey jarvis"
    tts_voice: str = "en-US-GuyNeural"

    enable_codebase_rag: bool = True
    codebase_rag_extensions: str = ".py,.js,.ts,.tsx,.html,.css,.json,.md"
    openai_embedding_model: str = "text-embedding-3-small"
    gemini_embedding_model: str = "text-embedding-004"
    ollama_embedding_model: str = "nomic-embed-text"

    enable_browser_automation: bool = True
    enable_web_search: bool = True
    max_file_read_bytes: int = 1_048_576
    default_monitor_index: int = 0
    whatsapp_headless: bool = True
    whatsapp_wait_timeout_seconds: int = 45
    research_agent_max_iterations: int = 5
    research_agent_scrape_max_chars: int = 12000

    update_check_url: str = "https://api.github.com/repos/jarvis-ai/jarvis/releases/latest"

    @property
    def database_url(self) -> str:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        db_path = self.data_dir / self.db_filename
        return f"sqlite+aiosqlite:///{db_path.as_posix()}"

    @property
    def resolved_plugins_dir(self) -> Path:
        path = self.plugins_dir or (self.data_dir / "plugins")
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def resolved_logs_dir(self) -> Path:
        path = self.logs_dir or (self.data_dir / "logs")
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
