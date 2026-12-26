# Twiggy Genie — Consolidated Backend Package v2

This package combines Backend Batch 1 and Batch 2. It contains the complete `app/` source tree plus `scripts/evaluate.py`.

## Included

### Batch 1
- REST cart creation rejects closed restaurants.
- REST cart add/update paths run the dietary/allergen validator.
- REST and MCP order previews use the authenticated user's saved profile address; MCP preview no longer accepts an AI-supplied address.
- Order placement checks the saved address against the signed preview.
- REST order placement stores `User.latitude` and `User.longitude` correctly.
- REST and MCP placement lock the cart row to reduce concurrent duplicate placement.
- Chat API returns a generic client error and logs the exception server-side.
- Authenticated profile endpoints: `GET /api/v1/profile/me`, `PATCH /api/v1/profile/me`.
- Authenticated order history: `GET /api/v1/orders/?limit=20&offset=0`.

### Batch 2
- Conversation state expires after inactivity and the process-local store is capped at 2,000 conversations.
- A successful cart mutation invalidates an earlier pending order preview.
- Each request is capped at eight MCP tool calls in addition to the four Gemini tool rounds.
- Dataset-driven evaluation runner supports single-turn and multi-turn JSON intents and reports success rate, constraint violations, tool calls, and latency.

## Install
Back up the current `backend/app` directory, then replace it with this package's `app/` directory. Copy the included `scripts/` folder into `backend/`. Keep `.env` untouched and never include it in Git.

## Limitations / verification status
- Python syntax compilation passed for all included application and evaluation Python files.
- No full integration run against the user's Neon database, Gemini API, MCP transport, or frontend has been performed. Do not treat this as production-verified.
- Conversation state is process-local. Use Redis/shared storage before running multiple workers or backend instances.
- The evaluator needs the challenge sample-intents JSON file. It cannot report actual model cost because the chat API does not currently expose token usage.
- This package intentionally does not include requirements.txt or `.env`; existing dependencies and secrets are preserved.
