"""
Groq LLM client with a single retry layer.

The Groq SDK is created with ``max_retries=0`` so retries happen here,
in one place. Timeouts are explicit for every request.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any

from groq import APIConnectionError, APIStatusError, APITimeoutError, Groq

# Groq limits reset per minute. Backoff is shorter than arXiv.
RETRY_BACKOFF_SECONDS = [5, 10, 20]
DEFAULT_TIMEOUT_SECONDS = 30.0


class LLMError(RuntimeError):
    """A model call failed after retries or with a non-retryable error."""


class LLMStreamError(LLMError):
    """A streamed call failed, possibly after emitting partial text."""

    def __init__(self, message: str, partial_text: str = "") -> None:
        super().__init__(message)
        self.partial_text = partial_text


@dataclass
class LLMResult:
    """Result of one LLM call."""

    text: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    model: str


@dataclass
class AssistantTurn:
    """
    One assistant turn from the model.

    message: the message dict to append to the conversation.
    text: the assistant's text content (may be empty).
    tool_calls: list of {id, name, arguments[, parse_error]}.
    """

    message: dict[str, Any]
    text: str
    tool_calls: list[dict[str, Any]]


def _get_client() -> Groq:
    """Create a Groq client from the environment variable."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise LLMError("GROQ_API_KEY is not set. Add it to your .env file.")

    # Retries live in this module, not in the SDK. The timeout keeps a
    # stalled connection from hanging the whole agent run.
    return Groq(
        api_key=api_key,
        timeout=DEFAULT_TIMEOUT_SECONDS,
        max_retries=0,
    )


def _is_retryable_status(status: int) -> bool:
    """Rate limits and server errors are safe to retry."""
    return status == 429 or 500 <= status < 600


def _is_retryable_exception(error: BaseException) -> bool:
    if isinstance(error, APIStatusError):
        return _is_retryable_status(error.status_code)
    return isinstance(error, (APIConnectionError, APITimeoutError))


def _wait_before_retry(attempt: int, max_retries: int, reason: str) -> None:
    wait = RETRY_BACKOFF_SECONDS[min(attempt, len(RETRY_BACKOFF_SECONDS) - 1)]
    print(f"[groq] {reason}. Waiting {wait}s. Attempt {attempt + 1}/{max_retries}.")
    time.sleep(wait)


def _parse_tool_arguments(raw_arguments: Any) -> tuple[dict[str, Any], str | None]:
    """
    Parse tool arguments into a dict.

    Returns ``(arguments, error)``. On failure, arguments is an empty dict
    and error is a model-readable message. The agent loop turns the error
    into a tool result instead of crashing.
    """
    if raw_arguments is None or raw_arguments == "":
        return {}, None
    if isinstance(raw_arguments, dict):
        return raw_arguments, None
    if not isinstance(raw_arguments, str):
        return {}, "tool arguments must be a JSON object"

    try:
        parsed = json.loads(raw_arguments)
    except json.JSONDecodeError as exc:
        return {}, f"invalid JSON at position {exc.pos}: {exc.msg}"

    if not isinstance(parsed, dict):
        return {}, f"tool arguments must be a JSON object, got {type(parsed).__name__}"
    return parsed, None


def chat(
    system: str,
    user: str,
    model: str = "qwen/qwen3.8-27b",
    temperature: float = 0.2,
    max_tokens: int = 300,
    max_retries: int = 3,
    reasoning_effort: str | None = None,
) -> LLMResult:
    """
    Call the Groq chat API.

    Retries on 429/5xx and connection errors. Raises LLMError otherwise.
    Returns LLMResult with text and token counts.
    """
    client = _get_client()
    last_error: BaseException | None = None

    for attempt in range(max_retries + 1):
        try:
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if reasoning_effort is not None:
                kwargs["reasoning_effort"] = reasoning_effort

            response = client.chat.completions.create(**kwargs)
            choice = response.choices[0]
            usage = response.usage

            return LLMResult(
                text=(choice.message.content or "").strip(),
                input_tokens=getattr(usage, "prompt_tokens", 0),
                output_tokens=getattr(usage, "completion_tokens", 0),
                total_tokens=getattr(usage, "total_tokens", 0),
                model=model,
            )

        except (APIStatusError, APIConnectionError, APITimeoutError) as exc:
            if not _is_retryable_exception(exc):
                raise
            last_error = exc
            if attempt == max_retries:
                break
            status = getattr(exc, "status_code", None)
            reason = f"HTTP {status}" if status is not None else type(exc).__name__
            _wait_before_retry(attempt, max_retries, reason)

    raise LLMError(f"Groq call failed after {max_retries + 1} attempts.") from last_error


def chat_with_tools(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    model: str = "qwen/qwen3.8-27b",
    temperature: float = 0.2,
    max_tokens: int = 1024,
    max_retries: int = 3,
) -> AssistantTurn:
    """
    Call Groq with a list of tools.

    Returns an AssistantTurn. Invalid tool arguments do not raise here;
    they are reported on the individual tool call so the loop can send a
    readable error back to the model.
    """
    client = _get_client()
    last_error: BaseException | None = None
    response: Any = None

    for attempt in range(max_retries + 1):
        try:
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "tools": tools,
                "tool_choice": "auto",
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            response = client.chat.completions.create(**kwargs)
            break
        except (APIStatusError, APIConnectionError, APITimeoutError) as exc:
            if not _is_retryable_exception(exc):
                raise
            last_error = exc
            if attempt == max_retries:
                break
            status = getattr(exc, "status_code", None)
            reason = f"HTTP {status}" if status is not None else type(exc).__name__
            _wait_before_retry(attempt, max_retries, reason)

    if response is None:
        raise LLMError(f"Groq tool call failed after {max_retries + 1} attempts.") from last_error

    msg = response.choices[0].message

    tool_calls: list[dict[str, Any]] = []
    raw_tool_calls = getattr(msg, "tool_calls", None) or []
    for tool_call in raw_tool_calls:
        arguments, parse_error = _parse_tool_arguments(tool_call.function.arguments)
        parsed_call: dict[str, Any] = {
            "id": tool_call.id,
            "name": tool_call.function.name,
            "arguments": arguments,
        }
        if parse_error is not None:
            parsed_call["parse_error"] = parse_error
            parsed_call["raw_arguments"] = tool_call.function.arguments
        tool_calls.append(parsed_call)

    # Build the assistant message for the conversation history.
    assistant_message: dict[str, Any] = {
        "role": "assistant",
        "content": msg.content,
    }
    if raw_tool_calls:
        assistant_message["tool_calls"] = [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments,
                },
            }
            for tool_call in raw_tool_calls
        ]

    return AssistantTurn(
        message=assistant_message,
        text=(msg.content or "").strip(),
        tool_calls=tool_calls,
    )


def _read_chunk(chunk: Any, text_parts: list[str]) -> Any:
    """Print one streamed chunk and return its usage, if present."""
    usage = None
    choices = getattr(chunk, "choices", None) or []

    if choices:
        delta = getattr(choices[0], "delta", None)
        piece = getattr(delta, "content", None) if delta else None
        if piece:
            print(piece, end="", flush=True)
            text_parts.append(piece)

        finish_reason = getattr(choices[0], "finish_reason", None)
        if finish_reason is not None:
            x_groq = getattr(chunk, "x_groq", None)
            if x_groq is not None:
                usage = getattr(x_groq, "usage", None)

    # Some chunks have empty choices but carry usage (rare).
    if not choices and getattr(chunk, "x_groq", None):
        usage = getattr(chunk.x_groq, "usage", None)

    return usage


def chat_stream(
    system: str,
    user: str,
    model: str = "qwen/qwen3.8-27b",
    temperature: float = 0.2,
    max_tokens: int = 300,
    max_retries: int = 3,
    reasoning_effort: str | None = None,
) -> LLMResult:
    """
    Streaming variant of chat.

    Prints tokens to stdout as they arrive and returns the full LLMResult
    only after the stream finishes cleanly. A stream that fails after
    emitting text raises LLMStreamError; partial text is never returned as
    a successful summary.
    """
    client = _get_client()
    last_error: BaseException | None = None

    for attempt in range(max_retries + 1):
        text_parts: list[str] = []
        usage = None

        try:
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }
            if reasoning_effort is not None:
                kwargs["reasoning_effort"] = reasoning_effort

            stream = client.chat.completions.create(**kwargs)
            for chunk in stream:
                chunk_usage = _read_chunk(chunk, text_parts)
                if chunk_usage is not None:
                    usage = chunk_usage

            full_text = "".join(text_parts).strip()
            if not full_text:
                raise LLMStreamError("Groq returned an empty streamed response")

            print()  # newline after streaming finishes

            return LLMResult(
                text=full_text,
                input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
                output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
                total_tokens=getattr(usage, "total_tokens", 0) if usage else 0,
                model=model,
            )

        except Exception as exc:
            partial = "".join(text_parts).strip()
            if partial:
                raise LLMStreamError(
                    f"Groq stream failed after partial output: {type(exc).__name__}: {exc}",
                    partial_text=partial,
                ) from exc

            if not isinstance(exc, LLMStreamError) and not _is_retryable_exception(exc):
                raise LLMError(f"Groq stream failed: {type(exc).__name__}: {exc}") from exc

            last_error = exc
            if attempt == max_retries:
                break

            status = getattr(exc, "status_code", None)
            reason = f"HTTP {status}" if status is not None else type(exc).__name__
            _wait_before_retry(attempt, max_retries, reason)

    raise LLMError(
        f"Groq stream failed after {max_retries + 1} attempts: {last_error}"
    ) from last_error
