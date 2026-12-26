
import asyncio
import json
import logging
import os
import re
import time

from decimal import Decimal, InvalidOperation
from functools import lru_cache
from typing import Any

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.agents.conversation import (
    PREVIEW_TTL_SECONDS,
    get_conversation_state,
)
from app.agents.prompts import SYSTEM_PROMPT


load_dotenv()

logger = logging.getLogger(__name__)

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite",
)

MCP_URL = os.getenv(
    "MCP_URL",
    "http://127.0.0.1:8000/mcp/",
)

MAX_TOOL_ROUNDS = 4
MAX_MCP_TOOL_CALLS = 8
MCP_TIMEOUT_SECONDS = 60.0

MAX_GEMINI_RETRIES = 3
GEMINI_RETRY_BASE_DELAY = 1.0
GEMINI_RETRY_MAX_DELAY = 8.0

ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


# ============================================================
# GEMINI CLIENT
# ============================================================

@lru_cache(maxsize=1)
def get_gemini_client():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing from backend/.env"
        )

    return genai.Client(api_key=api_key)


# ============================================================
# GEMINI RETRY HANDLING
# ============================================================

def is_retryable_gemini_error(error: Exception) -> bool:

    status_codes = []

    for attribute in ("status_code", "code"):

        value = getattr(error, attribute, None)

        if value is not None:

            try:
                status_codes.append(int(value))

            except (TypeError, ValueError):
                pass

    response = getattr(error, "response", None)

    if response is not None:

        response_status = getattr(
            response,
            "status_code",
            None,
        )

        if response_status is not None:

            try:
                status_codes.append(
                    int(response_status)
                )

            except (TypeError, ValueError):
                pass

    retryable_statuses = {
        429,
        500,
        502,
        503,
        504,
    }

    if any(
        status in retryable_statuses
        for status in status_codes
    ):
        return True

    error_text = str(error).upper()

    retryable_messages = (
        "RESOURCE_EXHAUSTED",
        "UNAVAILABLE",
        "TOO MANY REQUESTS",
        "SERVICE UNAVAILABLE",
        "INTERNAL SERVER ERROR",
        "GATEWAY TIMEOUT",
    )

    return any(
        marker in error_text
        for marker in retryable_messages
    )


async def generate_gemini_response(
    client,
    contents,
    config,
):

    for attempt in range(MAX_GEMINI_RETRIES + 1):

        try:

            return await client.aio.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config,
            )

        except Exception as error:

            if (
                not is_retryable_gemini_error(error)
                or attempt >= MAX_GEMINI_RETRIES
            ):

                logger.exception(
                    "Gemini generation failed or retries exhausted."
                )

                raise

            delay = min(
                GEMINI_RETRY_BASE_DELAY * (2 ** attempt),
                GEMINI_RETRY_MAX_DELAY,
            )

            logger.warning(
                "Temporary Gemini failure. "
                "Retry %d/%d in %.1f seconds. Error: %s",
                attempt + 1,
                MAX_GEMINI_RETRIES,
                delay,
                error,
            )

            await asyncio.sleep(delay)

    raise RuntimeError(
        "Gemini retry loop ended unexpectedly."
    )


# ============================================================
# ORDER CONFIRMATION
# ============================================================


def is_explicit_confirmation(message: str) -> bool:

    normalized = re.sub(
        r"\s+",
        " ",
        message.strip().lower(),
    )

    normalized = re.sub(
        r"[.!?]+$",
        "",
        normalized,
    )

    accepted_phrases = {
        "yes",
        "yes please",
        "yeah",
        "yep",
        "yup",
        "yup please",
        "sure",
        "sure please",
        "okay",
        "ok",
        "confirm",
        "confirmed",
        "proceed",
        "go ahead",
        "do it",
        "place it",
        "place my order",
        "yes place it",
        "yes, place it",
        "yes confirm",
        "yes, confirm",
    }

    if normalized in accepted_phrases:
        return True

    patterns = [
        r"^(yes|yeah|yep|yup|sure|okay|ok)[,\s]+"
        r"i(?:'d| would) like to order\s+.+$",

        r"^(yes|yeah|yep|yup|sure|okay|ok)[,\s]+"
        r"i(?:'d| would) like to place an order"
        r"(\s+.+)?$",

        r"^(yes|yeah|yep|yup|sure|okay|ok)[,\s]+"
        r"(please\s+)?(place|confirm|submit)\s+"
        r"(my\s+)?order(\s+.+)?$",

        r"^(yes|yeah|yep|yup|sure|okay|ok)[,\s]+"
        r"go ahead(\s+and place my order)?$",
    ]

    return any(
        re.fullmatch(pattern, normalized)
        for pattern in patterns
    )

def get_confirmation_flags(
    preview: dict,
) -> tuple[bool, bool]:

    try:

        total = Decimal(
            str(preview.get("total_amount", 0))
        )

    except (
        InvalidOperation,
        TypeError,
        ValueError,
    ):

        raise ValueError(
            "Invalid preview total amount."
        )

    confirm_over_2000 = (
        total > Decimal("2000")
        or bool(
            preview.get(
                "requires_extra_confirmation",
                False,
            )
        )
    )

    confirm_budget_override = bool(
        preview.get(
            "exceeds_default_budget",
            False,
        )
    )

    return (
        confirm_over_2000,
        confirm_budget_override,
    )


def requires_additional_confirmation(
    preview: dict,
) -> bool:

    over_2000, over_budget = get_confirmation_flags(
        preview
    )

    return over_2000 or over_budget


# ============================================================
# MCP RESPONSE PARSING
# ============================================================

def parse_tool_result(result: Any) -> Any:

    is_error = getattr(
        result,
        "is_error",
        getattr(result, "isError", False),
    )

    text_parts = []

    for item in (
        getattr(result, "content", None) or []
    ):

        item_text = getattr(
            item,
            "text",
            None,
        )

        if item_text:
            text_parts.append(item_text)

    combined_text = "\n".join(text_parts)

    if is_error:

        return {
            "error": (
                combined_text
                or "MCP tool execution failed."
            )
        }

    if not combined_text:

        return {
            "result": "Tool executed successfully."
        }

    try:

        parsed = json.loads(combined_text)

        return (
            parsed
            if isinstance(parsed, dict)
            else {"result": parsed}
        )

    except json.JSONDecodeError:

        return {
            "result": combined_text
        }


# ============================================================
# GEMINI TOOL DECLARATIONS
# ============================================================

def build_tool_declarations(
    mcp_tools,
    allow_place_order: bool,
):

    declarations = []

    for tool in mcp_tools:

        if tool.name not in ALLOWED_TOOLS:
            continue

        if (
            tool.name == "place_order"
            and not allow_place_order
        ):
            continue

        schema = getattr(
            tool,
            "inputSchema",
            getattr(
                tool,
                "input_schema",
                None,
            ),
        )

        if not schema:

            schema = {
                "type": "object",
                "properties": {},
            }

        declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=(
                    tool.description or tool.name
                ),
                parameters_json_schema=schema,
            )
        )

    return declarations


# ============================================================
# GEMINI RESPONSE TEXT
# ============================================================

def extract_response_text(response) -> str:

    try:

        response_text = response.text

        if response_text:
            return response_text.strip()

    except (
        ValueError,
        AttributeError,
    ):
        pass

    candidates = (
        getattr(response, "candidates", None)
        or []
    )

    if candidates:

        content = getattr(
            candidates[0],
            "content",
            None,
        )

        parts = (
            getattr(content, "parts", None)
            or []
        )

        text_parts = [
            part.text
            for part in parts
            if getattr(part, "text", None)
        ]

        if text_parts:

            return "\n".join(
                text_parts
            ).strip()

    return (
        "I couldn't generate a response. "
        "Please try again."
    )


# ============================================================
# CART ID RECOVERY
# ============================================================

def extract_cart_id(
    arguments: dict,
    payload: dict,
) -> str | None:

    cart_id = (
        arguments.get("cart_id")
        or payload.get("cart_id")
        or payload.get("id")
    )

    return (
        str(cart_id)
        if cart_id
        else None
    )


# ============================================================
# ORDER PLACEMENT REPLY
# ============================================================

def build_order_placement_reply(
    payload: dict,
) -> str:

    if payload.get("error"):

        return (
            "I couldn't place your order. "
            + str(payload["error"])
        )

    order_id = (
        payload.get("id")
        or payload.get("order_id")
    )

    status = payload.get(
        "status",
        "PLACED",
    )

    total = payload.get(
        "total_amount"
    )

    reply = (
        "Your order has been placed successfully!"
    )

    if order_id:

        reply += (
            f"\nOrder ID: {order_id}"
        )

    reply += (
        f"\nStatus: {status}"
    )

    if total is not None:

        reply += (
            f"\nTotal: ₹{total}"
        )

    reply += (
        "\nYou can ask me to track your order."
    )

    return reply


# ============================================================
# MCP TOOL EXECUTION
# ============================================================

async def execute_mcp_tool(
    session,
    tool_name: str,
    arguments: dict,
    state,
    user_message: str,
    tool_trace: list,
):

    if tool_name not in ALLOWED_TOOLS:

        return {
            "error": "This tool is not permitted."
        }

    # Recover active cart ID for preview.
    if (
        tool_name == "preview_order"
        and not arguments.get("cart_id")
    ):

        active_cart_id = getattr(
            state,
            "active_cart_id",
            None,
        )

        if active_cart_id:

            arguments["cart_id"] = active_cart_id

    # Enforce confirmation before placing an order.
    if tool_name == "place_order":

        if not is_explicit_confirmation(
            user_message
        ):

            return {
                "error": (
                    "Explicit user confirmation is required."
                )
            }

        pending = state.pending_preview

        if not pending:

            return {
                "error": (
                    "No valid pending order preview exists."
                )
            }

        if time.monotonic() > pending["expires_at"]:

            state.pending_preview = None

            return {
                "error": (
                    "Order preview expired. "
                    "Create a new preview."
                )
            }

        preview = pending["preview"]

        if (
            requires_additional_confirmation(preview)
            and not pending.get(
                "awaiting_extra_confirmation",
                False,
            )
        ):

            return {
                "error": (
                    "Additional explicit confirmation is required."
                )
            }

        # Never trust IDs supplied by Gemini.
        arguments["cart_id"] = pending["cart_id"]

        arguments["confirmation_id"] = (
            pending["confirmation_id"]
        )

        over_2000, budget_override = (
            get_confirmation_flags(preview)
        )

        arguments["confirm_over_2000"] = over_2000

        arguments["confirm_budget_override"] = (
            budget_override
        )

    safe_arguments = {
        key: value
        for key, value in arguments.items()
        if key not in {
            "confirmation_id",
            "token",
            "password",
        }
    }

    logger.info(
        "Calling MCP tool: %s | Arguments: %s",
        tool_name,
        safe_arguments,
    )

    tool_start = time.perf_counter()

    try:

        # MCP operations are never retried here.
        result = await session.call_tool(
            tool_name,
            arguments,
        )

        payload = parse_tool_result(result)

        logger.info(
            "MCP tool %s completed in %.2fs | Error: %s",
            tool_name,
            time.perf_counter() - tool_start,
            bool(payload.get("error")),
        )

        # Cart mutations invalidate any earlier preview. The signed backend
        # token would reject a changed cart too, but clearing state here avoids
        # presenting or attempting to use a stale preview in the conversation.
        if tool_name == "add_to_cart" and not payload.get("error"):
            state.pending_preview = None

        # Remember active cart.
        if tool_name in {
            "add_to_cart",
            "view_cart",
        }:
            cart_id = extract_cart_id(arguments, payload)
            if cart_id:
                state.active_cart_id = cart_id

        # Store server-generated preview.
        if tool_name == "preview_order":

            confirmation_id = payload.get(
                "confirmation_id"
            )

            cart_id = extract_cart_id(
                arguments,
                payload,
            )

            if (
                confirmation_id
                and cart_id
                and not payload.get("error")
            ):

                state.pending_preview = {
                    "preview": payload,
                    "cart_id": cart_id,
                    "confirmation_id": confirmation_id,
                    "expires_at": (
                        time.monotonic()
                        + PREVIEW_TTL_SECONDS
                    ),
                    "awaiting_extra_confirmation": False,
                }

                state.active_cart_id = cart_id

        # Clear pending state after successful placement.
        if (
            tool_name == "place_order"
            and not payload.get("error")
        ):

            state.pending_preview = None
            state.active_cart_id = None

        tool_trace.append({
            "tool": tool_name,
            "status": (
                "error"
                if payload.get("error")
                else "success"
            ),
        })

        return payload

    except Exception:

        logger.exception(
            "MCP tool execution failed: %s",
            tool_name,
        )

        logger.info(
            "MCP tool %s failed after %.2fs",
            tool_name,
            time.perf_counter() - tool_start,
        )

        tool_trace.append({
            "tool": tool_name,
            "status": "error",
        })

        return {
            "error": (
                "The requested operation failed. "
                "Please try again."
            )
        }


# ============================================================
# MAIN GENIE AGENT
# ============================================================

async def run_genie(
    user_id: str,
    bearer_token: str,
    conversation_id: str,
    message: str,
    user_profile: dict,
):

    request_start = time.perf_counter()

    state = get_conversation_state(
        user_id,
        conversation_id,
    )

    async with state.lock:

        state.history.append(
            types.Content(
                role="user",
                parts=[
                    types.Part(text=message)
                ],
            )
        )

        # Expire old previews.
        if (
            state.pending_preview
            and time.monotonic()
            > state.pending_preview["expires_at"]
        ):

            state.pending_preview = None

        safe_profile = {
            "diet": user_profile.get("diet"),
            "allergens": user_profile.get(
                "allergens",
                [],
            ),
            "city": user_profile.get("city"),
            "default_budget": user_profile.get(
                "default_budget"
            ),
        }

        profile_context = (
            "\n\nAUTHENTICATED USER PROFILE:\n"
            + json.dumps(
                safe_profile,
                default=str,
            )
            + "\nUse this profile when relevant. "
            "Never expose private profile details unnecessarily."
        )

        system_instruction = (
            SYSTEM_PROMPT + profile_context
        )

        client = get_gemini_client()

        tool_trace = []

        headers = {
            "Authorization": (
                f"Bearer {bearer_token}"
            )
        }

        # Each request gets its own authenticated MCP session.
        async with httpx.AsyncClient(
            headers=headers,
            timeout=MCP_TIMEOUT_SECONDS,
        ) as http_client:

            async with streamable_http_client(
                MCP_URL,
                http_client=http_client,
            ) as (
                read_stream,
                write_stream,
            ):

                async with ClientSession(
                    read_stream,
                    write_stream,
                ) as session:

                    mcp_init_start = time.perf_counter()

                    await session.initialize()

                    available_tools = (
                        await session.list_tools()
                    )

                    logger.info(
                        "MCP initialization + tool discovery: %.2fs",
                        time.perf_counter() - mcp_init_start,
                    )

                    # ------------------------------------------------
                    # DETERMINISTIC ORDER CONFIRMATION
                    # ------------------------------------------------

                    pending = state.pending_preview

                    if (
                        pending
                        and is_explicit_confirmation(message)
                    ):

                        if (
                            time.monotonic()
                            > pending["expires_at"]
                        ):

                            state.pending_preview = None

                            reply = (
                                "Your order preview has expired. "
                                "Please create a new preview before "
                                "placing the order."
                            )

                            state.history.append(
                                types.Content(
                                    role="model",
                                    parts=[
                                        types.Part(text=reply)
                                    ],
                                )
                            )

                            state.updated_at = (
                                time.monotonic()
                            )

                            return {
                                "reply": reply,
                                "conversation_id": conversation_id,
                                "tool_trace": [],
                            }

                        # Require a second confirmation for
                        # high-value or over-budget orders.
                        if (
                            requires_additional_confirmation(
                                pending["preview"]
                            )
                            and not pending.get(
                                "awaiting_extra_confirmation",
                                False,
                            )
                        ):

                            pending[
                                "awaiting_extra_confirmation"
                            ] = True

                            reply = (
                                "Your order requires additional approval "
                                "because it exceeds ₹2,000 or your default "
                                "budget. Please confirm once more if you "
                                "want me to place this order."
                            )

                            state.history.append(
                                types.Content(
                                    role="model",
                                    parts=[
                                        types.Part(text=reply)
                                    ],
                                )
                            )

                            state.updated_at = (
                                time.monotonic()
                            )

                            return {
                                "reply": reply,
                                "conversation_id": conversation_id,
                                "tool_trace": [],
                            }

                        # Execute place_order directly.
                        # Gemini does not choose whether to place it.
                        placement_result = await execute_mcp_tool(
                            session=session,
                            tool_name="place_order",
                            arguments={},
                            state=state,
                            user_message=message,
                            tool_trace=tool_trace,
                        )

                        reply = build_order_placement_reply(
                            placement_result
                        )

                        state.history.append(
                            types.Content(
                                role="model",
                                parts=[
                                    types.Part(text=reply)
                                ],
                            )
                        )

                        state.updated_at = (
                            time.monotonic()
                        )

                        logger.info(
                            "Deterministic order confirmation completed. "
                            "Total request time: %.2fs",
                            time.perf_counter() - request_start,
                        )

                        return {
                            "reply": reply,
                            "conversation_id": conversation_id,
                            "tool_trace": tool_trace,
                        }

                    # ------------------------------------------------
                    # NORMAL GEMINI CONVERSATION
                    # ------------------------------------------------

                    pending = state.pending_preview

                    allow_place_order = (
                        False
                    )

                    declarations = build_tool_declarations(
                        available_tools.tools,
                        allow_place_order,
                    )

                    if not declarations:

                        raise RuntimeError(
                            "No permitted MCP tools were discovered."
                        )

                    config = types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        tools=[
                            types.Tool(
                                function_declarations=declarations,
                            )
                        ],
                        temperature=0.2,
                    )

                    # Gemini tool-calling loop.
                    for round_number in range(
                        1,
                        MAX_TOOL_ROUNDS + 1,
                    ):

                        gemini_start = time.perf_counter()

                        response = await generate_gemini_response(
                            client=client,
                            contents=state.history,
                            config=config,
                        )

                        logger.info(
                            "Gemini round %d/%d completed in %.2fs",
                            round_number,
                            MAX_TOOL_ROUNDS,
                            time.perf_counter() - gemini_start,
                        )

                        candidates = getattr(
                            response,
                            "candidates",
                            None,
                        )

                        if not candidates:

                            raise RuntimeError(
                                "Gemini returned no response candidates."
                            )

                        candidate = candidates[0]

                        candidate_content = getattr(
                            candidate,
                            "content",
                            None,
                        )

                        if candidate_content is None:

                            raise RuntimeError(
                                "Gemini returned an empty response candidate."
                            )

                        state.history.append(
                            candidate_content
                        )

                        function_calls = [
                            part.function_call
                            for part in (
                                candidate_content.parts or []
                            )
                            if getattr(
                                part,
                                "function_call",
                                None,
                            )
                        ]

                        # Gemini finished without requesting tools.
                        if not function_calls:

                            state.updated_at = (
                                time.monotonic()
                            )

                            logger.info(
                                "Total Genie request time: %.2fs | "
                                "MCP tools: %d",
                                time.perf_counter() - request_start,
                                len(tool_trace),
                            )

                            return {
                                "reply": extract_response_text(
                                    response
                                ),
                                "conversation_id": conversation_id,
                                "tool_trace": tool_trace,
                            }

                        function_responses = []

                        for function_call in function_calls:

                            tool_name = function_call.name

                            arguments = dict(
                                function_call.args or {}
                            )

                            if len(tool_trace) >= MAX_MCP_TOOL_CALLS:
                                tool_result = {
                                    "error": (
                                        "This request reached its tool-call limit. "
                                        "Please narrow the request or continue in a new message."
                                    )
                                }
                            else:
                                tool_result = await execute_mcp_tool(
                                    session=session,
                                    tool_name=tool_name,
                                    arguments=arguments,
                                    state=state,
                                    user_message=message,
                                    tool_trace=tool_trace,
                                )

                            function_responses.append(
                                types.Part.from_function_response(
                                    name=tool_name,
                                    response={
                                        "result": tool_result
                                    },
                                )
                            )

                        state.history.append(
                            types.Content(
                                role="user",
                                parts=function_responses,
                            )
                        )

                    state.updated_at = (
                        time.monotonic()
                    )

                    logger.warning(
                        "Genie reached tool-call limit. "
                        "Total time: %.2fs",
                        time.perf_counter() - request_start,
                    )

                    return {
                        "reply": (
                            "I reached the tool-call limit for "
                            "this request. Please try a simpler request."
                        ),
                        "conversation_id": conversation_id,
                        "tool_trace": tool_trace,
                    }
