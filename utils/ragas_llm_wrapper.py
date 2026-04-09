"""
RAGAS 0.4.x LLM Wrapper using Claude Agent SDK.

Implements InstructorBaseRagasLLM for the new ragas collection metrics.
Uses claude-agent-sdk query() with native JSON output_format for structured output.
Falls back to OpenAI if available.
"""

import asyncio
import json
import logging
import os
from typing import Type, TypeVar

from json_repair import repair_json
from openai import OpenAI
from pydantic import BaseModel
from ragas.llms.base import InstructorBaseRagasLLM

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class ClaudeCLIRagasLLM(InstructorBaseRagasLLM):
    """
    RAGAS-compatible LLM that uses Claude Agent SDK (with OpenAI fallback).

    Implements the InstructorBaseRagasLLM interface required by ragas 0.4.x
    collection metrics (AnswerAccuracy, ResponseGroundedness, etc.).

    Uses claude-agent-sdk's native output_format for JSON schema enforcement,
    matching the Messages API structure:
        {"type": "json_schema", "schema": { ... }}
    """

    def __init__(
        self,
        claude_model: str = "claude-opus-4-6",
        openai_api_key: str | None = None,
        openai_model: str = "gpt-4o-2024-08-06",
        max_retries: int = 3,
    ):
        self.claude_model = claude_model
        self.openai_model = openai_model
        self.max_retries = max_retries

        # OpenAI client (primary)
        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self._openai_client = OpenAI(api_key=api_key) if api_key else None

        # Usage tracking
        self._openai_calls = 0
        self._claude_calls = 0
        self._failures = 0

    def _build_json_schema(self, response_model: Type[T]) -> dict:
        """Build output_format dict from Pydantic model for Claude SDK."""
        schema = response_model.model_json_schema()
        return {
            "type": "json_schema",
            "schema": schema,
        }

    def _parse_response(self, text: str, response_model: Type[T]) -> T:
        """Parse LLM text response into the Pydantic model."""
        repaired = repair_json(text)
        parsed = json.loads(repaired)

        # Handle list responses (some LLMs wrap in array)
        if isinstance(parsed, list) and len(parsed) > 0 and isinstance(parsed[0], dict):
            parsed = parsed[0]

        return response_model(**parsed)

    # --- OpenAI ---

    def _call_openai_sync(self, prompt: str, response_model: Type[T]) -> T:
        """Call OpenAI synchronously with structured output."""
        response = self._openai_client.chat.completions.create(
            model=self.openai_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=1024,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "schema": response_model.model_json_schema(),
                    "strict": False,
                },
            },
        )

        text = response.choices[0].message.content
        result = self._parse_response(text, response_model)
        self._openai_calls += 1
        return result

    async def _call_openai_async(self, prompt: str, response_model: Type[T]) -> T:
        """Call OpenAI async (runs sync in executor)."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._call_openai_sync, prompt, response_model
        )

    # --- Claude Agent SDK ---

    async def _call_claude_async(self, prompt: str, response_model: Type[T]) -> T:
        """Call Claude via claude-agent-sdk query() with native JSON output_format."""
        from claude_agent_sdk import ClaudeAgentOptions, query as claude_query

        options = ClaudeAgentOptions(
            model=self.claude_model,
            allowed_tools=[],
            max_turns=1,
            permission_mode="bypassPermissions",
            output_format=self._build_json_schema(response_model),
        )

        response_text = ""
        async for message in claude_query(prompt=prompt, options=options):
            if hasattr(message, "content"):
                if isinstance(message.content, str):
                    response_text += message.content
                elif isinstance(message.content, list):
                    for block in message.content:
                        if hasattr(block, "text"):
                            response_text += block.text

        if not response_text:
            raise RuntimeError("Claude CLI returned empty response")

        result = self._parse_response(response_text, response_model)
        self._claude_calls += 1
        return result

    def _call_claude_sync(self, prompt: str, response_model: Type[T]) -> T:
        """Call Claude synchronously (wraps async)."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(
                        asyncio.run,
                        self._call_claude_async(prompt, response_model)
                    )
                    return future.result(timeout=120)
            else:
                return loop.run_until_complete(
                    self._call_claude_async(prompt, response_model)
                )
        except RuntimeError:
            return asyncio.run(self._call_claude_async(prompt, response_model))

    # --- InstructorBaseRagasLLM interface ---

    def generate(self, prompt: str, response_model: Type[T]) -> T:
        """Generate structured response (sync). Required by InstructorBaseRagasLLM."""
        last_error = None

        for attempt in range(self.max_retries):
            # Try OpenAI first
            if self._openai_client:
                try:
                    return self._call_openai_sync(prompt, response_model)
                except Exception as e:
                    logger.warning(f"OpenAI failed (attempt {attempt + 1}): {e}")

            # Fallback to Claude
            try:
                return self._call_claude_sync(prompt, response_model)
            except Exception as e:
                last_error = e
                logger.warning(f"Claude failed (attempt {attempt + 1}): {e}")

        self._failures += 1
        raise RuntimeError(
            f"Both OpenAI and Claude failed after {self.max_retries} retries. "
            f"Last error: {last_error}"
        )

    async def agenerate(self, prompt: str, response_model: Type[T]) -> T:
        """Generate structured response (async). Required by InstructorBaseRagasLLM."""
        last_error = None

        for attempt in range(self.max_retries):
            # Try OpenAI first
            if self._openai_client:
                try:
                    return await self._call_openai_async(prompt, response_model)
                except Exception as e:
                    logger.warning(f"OpenAI failed (attempt {attempt + 1}): {e}")

            # Fallback to Claude
            try:
                return await self._call_claude_async(prompt, response_model)
            except Exception as e:
                last_error = e
                logger.warning(f"Claude failed (attempt {attempt + 1}): {e}")

        self._failures += 1
        raise RuntimeError(
            f"Both OpenAI and Claude failed after {self.max_retries} retries. "
            f"Last error: {last_error}"
        )

    def get_usage_stats(self) -> dict:
        """Get usage statistics."""
        return {
            "openai_calls": self._openai_calls,
            "claude_calls": self._claude_calls,
            "failures": self._failures,
            "total_calls": self._openai_calls + self._claude_calls,
            "primary_provider": "openai" if self._openai_client else "claude",
        }
