### Changelog – WebAI to API

#### v0.x.x – Draft

##### Added

- Implemented true real-time streaming support (SSE) for the OpenAI-compatible chat completions endpoint using chunked generation.
- Enhanced message parsing to correctly handle list-based message content in chat requests.
  - Added `get_response_stream` and `get_chat_response` to `SessionManager` to handle stateful conversation tracking.
  - Refactored `/v1/chat/completions` endpoint to use the new chat manager instead of building and sending stateless, monolithic string prompts.
##### Changed

- Updated the default Gemini model to `gemini-3.1-pro` in configuration files and fallback logic.
- Upgraded the `gemini-webapi` dependency to `^1.21.0` and updated lockfile dependencies.
- Refactored the chat completions endpoint (`/v1/chat/completions`) to utilize the new session manager instead of concatenating and sending stateless, monolithic prompts.

##### Fixed

- Added missing `nodriver` and `platformdirs` dependencies to `pyproject.toml` for `g4f` server compatibility.
- Unified server runner functions to implement a consistent and graceful shutdown mechanism.

---

#### v0.4.0 – 2025-06-27

##### Added

- Displayed a user message explaining how to use the `gpt4free` server.

##### Fixed

- Resolved execution issue on Windows 11.
- Improved error handling with appropriate user-facing messages.

##### Changed

- Updated internal libraries and dependencies.

---

#### v0.3.0 – 2025-06-25

##### Added

- Improved server startup information display, including available services and API endpoints.
- Added a new method using the [gpt4free v0.5.5.5](https://github.com/xtekky/gpt4free) library, which also functions as a fallback.
- Introduced support for switching between models using keyboard shortcuts (keys `1` and `2`) in the terminal.
- WebAI-to-API now uses your browser and cookies **only for Gemini**, resulting in faster performance.
- `gpt4free` integration provides access to multiple providers (ChatGPT, Gemini, Claude, DeepSeek, etc.), ensuring continuous availability of various models.

##### Changed

- Updated internal libraries.
- Upgraded to [Gemini API v1.14.0](https://github.com/HanaokaYuzu/Gemini-API).

##### Fixed

- Ensured compatibility with Windows (tested on Windows 11).
