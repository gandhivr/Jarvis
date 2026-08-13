# JARVIS API Design

Base URL: `http://127.0.0.1:8765/api/v1`

Authentication: `X-Jarvis-Key: <local-api-key>` (all routes except `/health`)

## REST Endpoints

### System

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness + version |
| GET | `/status` | Online mode, Ollama/OpenAI availability |
| POST | `/shutdown` | Graceful shutdown (desktop only) |

### Conversation

| Method | Path | Description |
|--------|------|-------------|
| POST | `/chat` | Send message, get assistant reply |
| POST | `/chat/stream` | SSE streaming response |
| GET | `/conversations` | List conversations |
| GET | `/conversations/{id}` | Get conversation with messages |
| DELETE | `/conversations/{id}` | Delete conversation |

### Voice

| Method | Path | Description |
|--------|------|-------------|
| POST | `/voice/transcribe` | Upload audio → text (Whisper) |
| POST | `/voice/speak` | Text → audio file or stream |
| GET | `/voice/wake-word/status` | Wake word listener state |
| POST | `/voice/wake-word/start` | Start "Hey Jarvis" listener |
| POST | `/voice/wake-word/stop` | Stop listener |

### Memory

| Method | Path | Description |
|--------|------|-------------|
| GET | `/memory` | Query long-term memories |
| POST | `/memory` | Store memory |
| DELETE | `/memory/{id}` | Forget memory |

### Profiles & Settings

| Method | Path | Description |
|--------|------|-------------|
| GET | `/profiles` | List user profiles |
| POST | `/profiles` | Create profile |
| PATCH | `/profiles/{id}` | Update profile |
| GET | `/settings` | Get settings (scoped to active profile) |
| PATCH | `/settings` | Update settings |

### Automation

| Method | Path | Description |
|--------|------|-------------|
| POST | `/apps/launch` | Launch application |
| POST | `/apps/focus` | Focus window by title |
| POST | `/files/list` | List directory |
| POST | `/files/read` | Read file (size limits) |
| POST | `/files/write` | Write file |
| POST | `/browser/open` | Open URL in default or controlled browser |
| POST | `/browser/navigate` | Playwright navigate (if enabled) |
| GET | `/search` | Web search query param `q` |

### Productivity

| Method | Path | Description |
|--------|------|-------------|
| GET | `/calendar/events` | List events |
| POST | `/calendar/events` | Create event |
| GET | `/reminders` | List reminders |
| POST | `/reminders` | Create reminder |
| GET | `/notes` | List notes |
| POST | `/notes` | Create note |
| PATCH | `/notes/{id}` | Update note |
| DELETE | `/notes/{id}` | Delete note |

### Vision & Documents

| Method | Path | Description |
|--------|------|-------------|
| POST | `/vision/screenshot` | Capture screen |
| POST | `/vision/analyze` | Screenshot + LLM analysis |
| POST | `/vision/ocr` | Image → text |
| POST | `/documents/pdf/summarize` | PDF → summary |

### System Monitor

| Method | Path | Description |
|--------|------|-------------|
| GET | `/system/metrics` | CPU, RAM, disk, network |

### Plugins

| Method | Path | Description |
|--------|------|-------------|
| GET | `/plugins` | List installed plugins |
| POST | `/plugins/reload` | Reload plugin registry |
| POST | `/plugins/{name}/invoke` | Invoke plugin action |

### Updates

| Method | Path | Description |
|--------|------|-------------|
| GET | `/updates/check` | Check for new version |
| POST | `/updates/download` | Download update package |

## WebSocket

`WS /api/v1/ws`

Events (server → client):

```json
{ "type": "wake_word", "payload": { "detected": true } }
{ "type": "reminder", "payload": { "id": "...", "title": "..." } }
{ "type": "chat_token", "payload": { "conversation_id": "...", "token": "..." } }
{ "type": "system_metric", "payload": { "cpu_percent": 12.5 } }
```

Client → server:

```json
{ "type": "subscribe", "channels": ["wake_word", "reminders"] }
{ "type": "ping" }
```

## Error Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human readable message",
    "details": {}
  }
}
```

## Chat Request / Response

**POST `/chat`**

```json
{
  "message": "Open Chrome and search for weather",
  "conversation_id": "optional-uuid",
  "profile_id": "optional-uuid",
  "use_tools": true
}
```

```json
{
  "conversation_id": "uuid",
  "message_id": "uuid",
  "content": "I've opened Chrome...",
  "tool_calls": [],
  "memories_used": []
}
```
