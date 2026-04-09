"""Custom Claude fallback provider for benchmark-qed.

Implements the ChatModel protocol. Tries OpenAI first; falls back to the
Claude Code CLI subprocess when OpenAI returns a rate-limit (429) error.
The same messages/prompts that would have gone to OpenAI are forwarded to
Claude - no evaluation logic is changed.
"""

import asyncio
import subprocess
from typing import Any

from benchmark_qed.config.llm_config import LLMConfig
from benchmark_qed.llm.type.base import BaseModelOutput, BaseModelResponse, Usage


class ClaudeFallbackChat:
    """ChatModel that tries OpenAI first, falls back to Claude CLI on 429."""

    def __init__(self, llm_config: LLMConfig) -> None:
        from openai import AsyncOpenAI, RateLimitError

        self._model = llm_config.model
        self._api_key = llm_config.api_key.get_secret_value()
        self._semaphore = asyncio.Semaphore(llm_config.concurrent_requests)
        self._usage = Usage(model=llm_config.model)
        self._client = AsyncOpenAI(api_key=self._api_key)
        self._RateLimitError = RateLimitError

        # Counters for diagnostics
        self._openai_success = 0
        self._claude_fallback_triggered = 0
        self._claude_success = 0
        self._claude_empty = 0
        self._claude_error = 0

    def get_usage(self) -> dict[str, Any]:
        usage = self._usage.model_dump()
        usage.update({
            "openai_success": self._openai_success,
            "claude_fallback_triggered": self._claude_fallback_triggered,
            "claude_success": self._claude_success,
            "claude_empty_responses": self._claude_empty,
            "claude_errors": self._claude_error,
        })
        return usage

    async def chat(
        self, messages: list[dict[str, str]], **kwargs: Any
    ) -> BaseModelResponse:
        async with self._semaphore:
            try:
                response = await self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,  # type: ignore
                    **kwargs,  # type: ignore
                )
                self._usage.add_usage(
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=response.usage.completion_tokens,
                )
                self._openai_success += 1
                content = response.choices[0].message.content or ""
                return BaseModelResponse(
                    output=BaseModelOutput(content=content),
                    history=[
                        *messages,
                        {"role": "assistant", "content": content},
                    ],
                    usage=response.usage.to_dict(),
                )
            except self._RateLimitError:
                self._claude_fallback_triggered += 1
                return await self._claude_fallback(messages)

    async def _claude_fallback(
        self, messages: list[dict[str, str]]
    ) -> BaseModelResponse:
        """Forward the same messages to the Claude Code CLI via stdin."""
        parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                parts.insert(0, content)
            else:
                parts.append(content)

        full_prompt = "\n\n".join(p for p in parts if p)

        loop = asyncio.get_event_loop()

        def _run_subprocess() -> str:
            try:
                result = subprocess.run(
                    ["claude", "--print"],
                    input=full_prompt,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if result.returncode != 0:
                    print(
                        f"⚠️  Claude CLI error (rc={result.returncode}): "
                        f"{result.stderr[:120]}"
                    )
                    return ""
                out = result.stdout.strip()
                if not out:
                    print(
                        f"⚠️  Claude CLI returned empty response. "
                        f"stderr: {result.stderr[:120]}"
                    )
                return out
            except subprocess.TimeoutExpired:
                print("⚠️  Claude CLI timed out after 120s")
                return ""
            except Exception as exc:
                print(f"⚠️  Claude CLI exception: {exc}")
                return ""

        content = await loop.run_in_executor(None, _run_subprocess)

        if content:
            self._claude_success += 1
        else:
            self._claude_empty += 1

        return BaseModelResponse(
            output=BaseModelOutput(content=content),
            history=[*messages, {"role": "assistant", "content": content}],
            usage={},
        )
