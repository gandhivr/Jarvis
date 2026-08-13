# Roadmap - JARVIS Project

Future improvements and phases planned for JARVIS.

---

## Completed Phases

### Phase 1: Core Platform Foundation
- [x] Establish React desktop interface using Tauri.
- [x] Build Python FastAPI backend with service wrapper frameworks.
- [x] Set up base SQLite configurations.

### Phase 2: Router & API Robustness
- [x] Design intelligent routing to local/cloud models.
- [x] Implement failover key rotation for Gemini/OpenAI key strings.
- [x] Configure connection timeouts and persistent browser profiles.

---

## Active & Upcoming Phases

### Phase 3: Project Brain Integration (Current)
- [x] Define agent roles in `AGENTS.md`.
- [x] Create project intelligence files in `brain/` directory.
- [x] Incorporate automated reading/updating scripts for the Memory Agent to sync project files dynamically post-tasks.

### Phase 4: Multi-Agent Automation [DONE]
- [x] Add explicit coordinate loops allowing Architect, Developer, Reviewer, and QA agents to cooperate on complex tasks.
- [x] Automate validation workflows via CLI execution and self-healing.

### Phase 5: Voice & Front-End HUD Upgrades [DONE]
- [x] Optimize Whisper STT model weights for lower CPU usage.
- [x] Style visual elements in HUD with smooth SVG transitions.

### Phase 6: Background Watcher, Self-Healing Daemon & Command Guard [DONE]
- [x] Create workspace file watcher daemon executing compilation verification.
- [x] Build automated LLM self-healing routines to repair syntax errors inline.
- [x] Integrate security Command Guard safety checks blocking risky shell operations.

### Phase 8: Local Semantic Memory & Codebase Vector RAG [DONE]
- [x] Add `CodebaseChunk` SQLAlchemy model with binary BLOB embeddings in SQLite.
- [x] Implement `generate_embeddings()` in LLMService for OpenAI, Gemini, and Ollama providers.
- [x] Create `CodebaseIndexerService` with sliding-window chunking, incremental workspace indexing, and NumPy cosine similarity search.
- [x] Trigger baseline codebase indexing on startup in `main.py` lifespan.
- [x] Integrate watcher to re-index modified files and prune deleted file chunks in real-time.
- [x] Register `[CODERAG:query]` tool tag in orchestrator with `process_coderag_query`.
- [x] Auto-inject `[Codebase RAG Context]` into chat LLM context for coding queries.
- [x] Inject RAG context into `CoderService.write_code()` for project-aware code generation.
- [x] Write comprehensive unit tests in `test_indexer.py` covering chunking, indexing, vector search, and orchestrator integration.

### Phase 9: WhatsApp Messaging Automation & Integration [DONE]
- [x] Integrate natural language intent parsing for WhatsApp messages in the Orchestrator.
- [x] Implement browser-based WhatsApp Web automation using Playwright with persistent session profiles.
- [x] Develop a visible headed mode fallback to prompt for QR code scanning.
- [x] Implement native fallback protocol (`whatsapp://send`) in case automation is disabled or fails.

### Phase 7: Calendar Synchronization & Productivity Orchestration [DONE]
- [x] Classify `google_calendar_token` and `outlook_calendar_token` as encrypted secret keys in `profiles.py`.
- [x] Register `[CALSYNC:provider]` tool pattern in the orchestrator.
- [x] Implement natural language intent detection for calendar sync queries (Google, Outlook, Microsoft, primary).
- [x] Implement `sync_calendar` action handler in `_execute_tool_tags` with token retrieval, decryption, and `ExternalCalendarService` invocation.
- [x] Add `process_calendar_sync_query` method with graceful error handling for missing/empty tokens.
- [x] Implement full `ExternalCalendarService` for Google Calendar and Outlook/Graph API sync.
- [x] Write `test_calendar_agent.py` with 15 passing tests covering intent detection and sync flows.
