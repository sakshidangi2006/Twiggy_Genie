"""In-process conversation state with expiry and bounded memory use.

Note: this store is process-local. A multi-worker deployment should replace it
with Redis or another shared store before enabling multiple backend workers.
"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any

CONVERSATION_TTL_SECONDS = 60 * 60
PREVIEW_TTL_SECONDS = 300
MAX_CONVERSATIONS = 2_000


@dataclass
class ConversationState:
    history: list[Any] = field(default_factory=list)
    pending_preview: dict | None = None
    active_cart_id: str | None = None
    updated_at: float = field(default_factory=time.monotonic)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


_conversations: dict[tuple[str, str], ConversationState] = {}


def get_conversation_state(
    user_id: str,
    conversation_id: str,
) -> ConversationState:
    """Get or create state, pruning expired and least-recently-used entries."""
    now = time.monotonic()

    expired_keys = [
        key
        for key, state in _conversations.items()
        if now - state.updated_at > CONVERSATION_TTL_SECONDS
    ]
    for key in expired_keys:
        _conversations.pop(key, None)

    key = (str(user_id), str(conversation_id))
    state = _conversations.get(key)

    if state is None:
        if len(_conversations) >= MAX_CONVERSATIONS:
            oldest_key = min(
                _conversations,
                key=lambda item: _conversations[item].updated_at,
            )
            _conversations.pop(oldest_key, None)
        state = ConversationState()
        _conversations[key] = state

    if state.pending_preview:
        expires_at = state.pending_preview.get("expires_at", 0)
        if now >= expires_at:
            state.pending_preview = None

    state.updated_at = now
    return state
