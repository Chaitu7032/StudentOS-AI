import json
import logging
from collections.abc import AsyncGenerator
from typing import Any

from app.config import get_settings
from app.security.validators import safe_error_message
from app.services.prompts import build_system_prompt, sanitize_user_input

settings = get_settings()
logger = logging.getLogger(__name__)


def _get_client():
    from google import genai

    return genai.Client(api_key=settings.gemini_api_key)


def _build_contents(
    messages: list[dict[str, str]], current_message: str
) -> list[Any]:
    from google.genai import types

    contents: list[types.Content] = []
    for msg in messages[-20:]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])],
            )
        )
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=current_message)],
        )
    )
    return contents


async def stream_chat_response(
    user_message: str,
    learning_mode: str,
    history: list[dict[str, str]],
    rag_context: str | None = None,
    web_context: str | None = None,
    citations: list[dict] | None = None,
) -> AsyncGenerator[str, None]:
    """Stream Gemini response as Server-Sent Events data chunks with model fallback."""
    if not settings.gemini_api_key:
        yield _sse({"error": "GEMINI_API_KEY is not configured on the server."})
        yield _sse("[DONE]")
        return

    client = _get_client()
    sanitized = sanitize_user_input(user_message)
    system_prompt = build_system_prompt(
        learning_mode=learning_mode,
        rag_context=rag_context,
        web_context=web_context,
    )

    if citations:
        yield _sse({"citations": citations})

    from google.genai import types

    contents = _build_contents(history, sanitized)
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.7,
        top_p=0.95,
        max_output_tokens=8192,
    )

    models_to_try = [settings.gemini_model]
    if (
        settings.gemini_fallback_model
        and settings.gemini_fallback_model != settings.gemini_model
    ):
        models_to_try.append(settings.gemini_fallback_model)

    last_exc: Exception | None = None
    for idx, model_name in enumerate(models_to_try):
        yielded_any = False
        try:
            response = await client.aio.models.generate_content_stream(
                model=model_name,
                contents=contents,
                config=config,
            )
            async for chunk in response:
                if chunk.text:
                    yielded_any = True
                    yield _sse({"content": chunk.text})
            last_exc = None
            break
        except Exception as exc:
            last_exc = exc
            if yielded_any or idx == len(models_to_try) - 1:
                break
            logger.warning(
                "Primary Gemini model %s failed (%s); falling back to %s",
                model_name,
                exc,
                models_to_try[idx + 1],
            )

    if last_exc is not None:
        yield _sse({"error": safe_error_message(last_exc)})

    yield _sse("[DONE]")


def _sse(data: dict[str, Any] | str) -> str:
    if isinstance(data, str):
        return f"data: {json.dumps(data)}\n\n"
    return f"data: {json.dumps(data)}\n\n"
