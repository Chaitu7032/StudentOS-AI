import json
from collections.abc import AsyncGenerator
from typing import Any

from google import genai
from google.genai import types

from app.config import get_settings
from app.security.validators import safe_error_message
from app.services.prompts import build_system_prompt, sanitize_user_input

settings = get_settings()


def _build_history(messages: list[dict[str, str]]) -> list[dict[str, Any]]:
    history = []
    for msg in messages[-20:]:
        role = "user" if msg["role"] == "user" else "model"
        history.append({"role": role, "parts": [{"text": msg["content"]}]})
    return history


async def stream_chat_response(
    user_message: str,
    learning_mode: str,
    history: list[dict[str, str]],
    rag_context: str | None = None,
    web_context: str | None = None,
    citations: list[dict] | None = None,
) -> AsyncGenerator[str, None]:
    """Stream Gemini response as Server-Sent Events data chunks."""
    if not settings.gemini_api_key:
        yield _sse({"error": "GEMINI_API_KEY is not configured on the server."})
        yield _sse("[DONE]")
        return

    sanitized = sanitize_user_input(user_message)
    system_prompt = build_system_prompt(
        learning_mode=learning_mode,
        rag_context=rag_context,
        web_context=web_context,
    )

    if citations:
        yield _sse({"citations": citations})

    chat_history = _build_history(history)

    try:
        async with genai.Client(api_key=settings.gemini_api_key).aio as client:
            chat = client.chats.create(
                model=settings.gemini_model,
                history=chat_history,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.7,
                    top_p=0.95,
                    max_output_tokens=8192,
                ),
            )
            async for chunk in await chat.send_message_stream(sanitized):
                if chunk.text:
                    yield _sse({"content": chunk.text})
    except Exception as exc:
        yield _sse({"error": safe_error_message(exc)})

    yield _sse("[DONE]")


def _sse(data: dict[str, Any] | str) -> str:
    if isinstance(data, str):
        return f"data: {json.dumps(data)}\n\n"
    return f"data: {json.dumps(data)}\n\n"
