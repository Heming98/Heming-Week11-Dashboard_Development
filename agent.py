"""
Agent module used by the Streamlit dashboard.

If `DEEPSEEK_API_KEY` is set in the environment (typically via a `.env` file),
requests are sent to the DeepSeek chat API. Otherwise the agent returns a
deterministic local preview so the dashboard still runs offline.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Literal

from dotenv import load_dotenv

load_dotenv()

AgentMode = Literal["Balanced", "Concise", "Detailed"]

MAX_QUERY_CHARS = 4000

DEFAULT_DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEFAULT_DEEPSEEK_MODEL = "deepseek-chat"


def deepseek_configured() -> bool:
    return bool(os.getenv("DEEPSEEK_API_KEY", "").strip())


def _validate_inputs(query: str, temperature: float, max_tokens: int) -> str:
    cleaned_query = query.strip()
    if not cleaned_query:
        raise ValueError("Please enter a non-empty question.")
    if len(cleaned_query) > MAX_QUERY_CHARS:
        raise ValueError(f"Please shorten your question to {MAX_QUERY_CHARS} characters or fewer.")
    if not 0.0 <= temperature <= 1.0:
        raise ValueError("Temperature must be between 0.0 and 1.0.")
    if not 50 <= max_tokens <= 1000:
        raise ValueError("Max tokens must be between 50 and 1000.")
    return cleaned_query


def _build_local_response(query: str, mode: AgentMode, temperature: float, max_tokens: int) -> str:
    guidance = {
        "Concise": "Keep the response short and practical.",
        "Balanced": "Give a clear explanation with useful detail.",
        "Detailed": "Provide a structured, in-depth explanation.",
    }

    response = (
        f"Mode: {mode}\n"
        f"Temperature: {temperature:.2f}\n"
        f"Instruction: {guidance.get(mode, guidance['Balanced'])}\n\n"
        f"Answer draft for your query:\n{query}"
    )

    # Soft output cap so dashboard behavior is predictable.
    return response[:max_tokens]


def _system_prompt_for_mode(mode: AgentMode) -> str:
    if mode == "Concise":
        return (
            "You are a helpful assistant. Answer clearly and briefly. "
            "Prefer short paragraphs or bullet points. Avoid unnecessary preamble."
        )
    if mode == "Detailed":
        return (
            "You are a helpful assistant. Give a thorough answer with structure "
            "(headings or numbered steps when appropriate). Include brief examples where useful."
        )
    return (
        "You are a helpful assistant. Give a clear, accurate answer with enough "
        "detail to be useful, but stay focused on the user's question."
    )


def _deepseek_chat_completion(
    api_key: str,
    user_message: str,
    mode: AgentMode,
    temperature: float,
    max_tokens: int,
) -> str:
    url = os.getenv("DEEPSEEK_API_URL", DEFAULT_DEEPSEEK_URL).strip() or DEFAULT_DEEPSEEK_URL
    model = os.getenv("DEEPSEEK_MODEL", DEFAULT_DEEPSEEK_MODEL).strip() or DEFAULT_DEEPSEEK_MODEL

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _system_prompt_for_mode(mode)},
            {"role": "user", "content": user_message},
        ],
        "temperature": float(temperature),
        "max_tokens": int(max_tokens),
        "stream": False,
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(
            f"DeepSeek API returned HTTP {exc.code}. Check your API key and account balance. {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Could not reach the DeepSeek API. Check your network connection and try again."
        ) from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("DeepSeek API returned an invalid JSON response.") from exc

    if isinstance(data, dict) and data.get("error"):
        err = data["error"]
        if isinstance(err, dict):
            err_msg = err.get("message", err)
        else:
            err_msg = err
        raise RuntimeError(f"DeepSeek API error: {err_msg}")

    try:
        choice = data["choices"][0]
        message = choice.get("message") or {}
        content = (message.get("content") or "").strip()
        reasoning = (message.get("reasoning_content") or "").strip()

        # `deepseek-reasoner` may populate `reasoning_content`, `content`, or both.
        if reasoning and content:
            return f"**Reasoning**\n\n{reasoning}\n\n**Answer**\n\n{content}"
        if content:
            return content
        if reasoning:
            return reasoning
        raise KeyError("empty message content")
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            "Unexpected response shape from DeepSeek API. "
            f"Raw preview: {raw[:500]!r}"
        ) from exc


def process(query: str, model_mode: AgentMode = "Balanced", temperature: float = 0.3, max_tokens: int = 300) -> str:
    """
    Process a user query and return an agent response.

    If `DEEPSEEK_API_KEY` is set, calls the DeepSeek chat completions API
    (OpenAI-compatible). Otherwise returns a local preview response.
    """
    cleaned_query = _validate_inputs(query, temperature, max_tokens)

    try:
        if os.getenv("AGENT_FORCE_ERROR", "").strip() == "1":
            raise RuntimeError("Simulated agent failure (AGENT_FORCE_ERROR=1).")
        api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        if api_key:
            return _deepseek_chat_completion(
                api_key=api_key,
                user_message=cleaned_query,
                mode=model_mode,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        return _build_local_response(cleaned_query, model_mode, temperature, max_tokens)
    except RuntimeError:
        raise
    except Exception as exc:  # pragma: no cover - defensive path
        raise RuntimeError("Agent processing failed. Please try again.") from exc
