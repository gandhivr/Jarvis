# Project Glossary - JARVIS

Terminology and acronym definitions utilized throughout the JARVIS codebase.

---

## Technical Glossary

* **HUD (Heads-Up Display)**: The futuristic, semi-transparent user interface style of the desktop client.
* **Sidecar**: A binary/application compiled separately that is bundled with and executed by a Tauri application (in this case, the FastAPI Python executable).
* **WAL (Write-Ahead Logging)**: A SQLite journal mode that allows multiple read queries to occur concurrently while a write operation is active.
* **CSP (Content Security Policy)**: Security configuration headers/rules that restrict script executions, connection domains, and assets from being loaded into desktop web views.
* **Ollama**: An engine for running large language models locally on user machines.
* **Whisper STT (Speech-to-Text)**: Local model for transcribing voice inputs into text segments.
* **Edge TTS (Text-to-Speech)**: Local or fast endpoint engine for synthesizing text back into spoken voices.
* **Dynamic Project Generator**: The engine inside [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py) that calls cloud models to draft complete project files dynamically based on prompts.
* **Universal Coder Service**: The code generation engine inside [`coder.py`](file:///d:/jarvis/services/api/jarvis/services/coder.py) that writes single script files.
* **Project Brain**: A persistent intelligence layer consisting of structured knowledge files (`brain/`) detailing project rules, decisions, patterns, and architectural designs.
