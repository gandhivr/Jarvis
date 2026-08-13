# Implementation Plan: Phase 9 - WhatsApp Messaging Automation & Integration

This plan details the implementation strategy for Phase 9, allowing JARVIS to send messages to WhatsApp contacts and phone numbers using Playwright browser automation and persistent session profiles.

## User Review Required

> [!IMPORTANT]
> - **QR Code Authentication:** The first time JARVIS automates WhatsApp Web, you will need to scan a QR code to authenticate the browser session. We will handle this by launching the browser in **headed (visible) mode** if no active session is detected, so the WhatsApp Web login screen pops up on your desktop.
> - **Session Persistence:** Once logged in, your session cookies and storage will be saved securely inside your local profile directory (`AppData/Roaming/Jarvis/browser_profile`). Subsequent messages will run fully in the background (headless mode) without requiring you to log in again.

---

## Proposed Changes

### 1. Configuration Settings

#### [MODIFY] [config.py](file:///d:/jarvis/services/api/jarvis/core/config.py)
- Add the following settings:
  - `whatsapp_headless: bool = True` (toggle background/headless mode).
  - `whatsapp_wait_timeout_seconds: int = 45` (timeout for loading chat screens).

---

### 2. Intent Routing & Orchestration

#### [MODIFY] [orchestrator.py](file:///d:/jarvis/services/api/jarvis/services/orchestrator.py)
- Register the tool pattern: `[WHATSAPP:recipient|message_text]` in `TOOL_PATTERNS`.
- Update `_detect_and_inject_tag` with plain-language intent mapping patterns:
  - `send whatsapp message to [recipient] saying [message]`
  - `message [recipient] on whatsapp: [message]`
  - `whatsapp [recipient] [message]`
- Implement `process_whatsapp_query(recipient: str, message: str) -> dict` calling the automation service.
- Register response formatting and confirmation lines in `_reply_for_tool_results` and `_execute_tool_tags`.
- Update `TOOL_SYSTEM_PROMPT` to instruct JARVIS on how to output the WhatsApp tag.

---

### 3. WhatsApp Automation Logic

#### [MODIFY] [automation.py](file:///d:/jarvis/services/api/jarvis/services/automation.py)
- Implement `send_whatsapp_message(recipient: str, message: str) -> dict` in `AutomationService`:
  - Sanitize the recipient to identify if it is a phone number (digits only, e.g., `+919876543210`) or a contact name.
  - Launch a persistent Playwright browser context using the local profile directory.
  - Check if the session is authenticated. If the QR code is visible, launch in headed mode (`headless=False`) so the user can scan the QR code to authenticate.
  - If it is a phone number:
    - Navigate directly to `https://web.whatsapp.com/send?phone=PHONE&text=MESSAGE`.
    - Wait for the "Send" button selector (`span[data-icon="send"]`) or text area.
    - Click send and wait for completion.
  - If it is a contact name:
    - Navigate to `https://web.whatsapp.com/`.
    - Search for the contact name in the left search input.
    - Click the contact list item.
    - Type the message and click the send button.
  - Add native URI fallback (`whatsapp://send?phone=...`) using `os.system` / `webbrowser` if Playwright is not enabled or fails.

---

## Verification Plan

### Automated Tests
- Create `test_whatsapp_agent.py` to verify:
  - Natural language queries are correctly parsed into `[WHATSAPP:recipient|message]`.
  - Recipient phone numbers and contact names are extracted accurately.
  - Exception and validation cases (e.g. empty message) are intercepted safely.

### Manual Verification
- Query JARVIS in the chat: *"Send WhatsApp message to +1234567890 saying Hello from JARVIS!"*.
- Confirm that the Playwright window opens on screen (headed) showing the QR code on the first attempt.
- Scan the QR code, let it log in, and verify that the message is successfully sent.
- Query a second message and verify it executes in headless mode in the background.