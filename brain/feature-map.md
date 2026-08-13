# Feature Map - JARVIS

Mapping features to source files and database schemas.

---

## Feature Directory

### 1. Code Generation (Universal Coder)
* **Description**: Writes complete single-file scripts with validation compile checks and visual design suggestions.
* **Core Files**:
  - Code writer: [`coder.py`](file:///d:/jarvis/services/api/jarvis/services/coder.py)
  - Execution validation: `py_compile`, tempfile constructs
  - Design suggestions: `skills/ui-ux-pro-max/scripts/search.py`

### 2. Dynamic Project Writer
* **Description**: AI drafts multi-file codebases based on requirements using separator tag format and parsing fallbacks.
* **Core Files**:
  - Generator: [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py#L518) (within `create_project`)
  - Parser helper: [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py#L46) (within `_parse_project_files`)
  - Verification: [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py#L150) (within `_verify_project_files`)

### 3. API Key Rotation
* **Description**: Multi-key lists split by comma with automated failovers on rate-limit exclusions.
* **Core Files**:
  - Key management: [`llm.py`](file:///d:/jarvis/services/api/jarvis/services/llm.py) (within `LLMService` API calls)

### 4. Calendar Sync
* **Description**: Synchronizes Google Calendar events and Microsoft Outlook events into local storage.
* **Core Files**:
  - Coordinator: [`external_calendar.py`](file:///d:/jarvis/services/api/jarvis/services/external_calendar.py)
  - Data mapping: `jarvis/db.py` models

### 5. Intent Processing & OS Command Execution
* **Description**: Processes user prompts, translates intents (LAUNCH, PROJECT, CODER, etc.), and executes actions.
* **Core Files**:
  - Intent matching: [`orchestrator.py`](file:///d:/jarvis/services/api/jarvis/services/orchestrator.py)
  - OS execution: [`automation.py`](file:///d:/jarvis/services/api/jarvis/services/automation.py)
