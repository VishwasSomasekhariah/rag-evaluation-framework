"""
LLM Client with OpenAI → Claude Agent SDK fallback.

Provides a LangChain-compatible LLM that automatically falls back from
OpenAI to Claude Code CLI when OpenAI fails.
"""

import os
import subprocess
from typing import Any, List, Optional, Mapping
from langchain.chat_models.base import BaseChatModel
from langchain.schema import (
    BaseMessage,
    ChatGeneration,
    ChatResult,
    HumanMessage,
    AIMessage,
    SystemMessage,
)
from langchain.callbacks.manager import CallbackManagerForLLMRun
from langchain_core.embeddings import Embeddings
from pydantic import Field
from openai import OpenAI


class FallbackChatModel(BaseChatModel):
    """
    LangChain-compatible chat model with OpenAI → Claude fallback.

    This model tries OpenAI first, and falls back to Claude Code CLI
    (via claude-agent-sdk) if OpenAI fails.

    Features:
    - Inherits from BaseChatModel → automatically gets .predict() and .invoke()
    - Works with RAGAS (LangChain-compatible)
    - Works with BenchmarkQED/RAGChecker (.predict() method)
    - Tracks usage statistics
    - Reusable (create once, use many times)

    Example:
        llm = FallbackChatModel()

        # Use with RAGAS
        result = evaluate(dataset=dataset, llm=llm, ...)

        # Use directly
        response = llm.predict("What is 2+2?")

        # Check usage
        print(llm.get_usage_stats())
    """

    openai_api_key: Optional[str] = Field(default=None)
    openai_model: str = Field(default="gpt-4o-2024-08-06")
    # claude_model: str = Field(default="claude-sonnet-4-6")
    claude_model: str = Field(default="claude-opus-4-6")
    temperature: float = Field(default=0.0)
    max_tokens: int = Field(default=4096)

    # Internal state (not part of Pydantic model)
    _openai_client: Optional[OpenAI] = None
    _openai_calls: int = 0
    _claude_calls: int = 0
    _failures: int = 0

    def __init__(self, **kwargs):
        """Initialize the fallback chat model."""
        super().__init__(**kwargs)

        # Get API key
        api_key = self.openai_api_key or os.getenv("OPENAI_API_KEY")

        # Initialize OpenAI client if key available
        if api_key:
            self._openai_client = OpenAI(api_key=api_key)

        # Initialize counters
        self._openai_calls = 0
        self._claude_calls = 0
        self._failures = 0

    @property
    def _llm_type(self) -> str:
        """Return identifier for this LLM type."""
        return "fallback_chat_model"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """
        Generate response with OpenAI → Claude fallback.

        This is the core method that BaseChatModel calls.
        All other methods (.predict(), .invoke(), etc.) use this.
        """

        # Try OpenAI first
        if self._openai_client:
            try:
                response = self._call_openai(messages, stop, **kwargs)
                self._openai_calls += 1
                return response
            except Exception as e:
                print(f"⚠️  OpenAI failed: {str(e)[:100]}")
                print(f"🔄 Falling back to Claude Code CLI...")

        # Fallback to Claude
        try:
            response = self._call_claude(messages, stop, **kwargs)
            self._claude_calls += 1
            return response
        except Exception as e:
            self._failures += 1
            raise Exception(f"Both OpenAI and Claude failed. Claude error: {e}")

    def _call_openai(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Call OpenAI API."""
        # Convert LangChain messages to OpenAI format
        openai_messages = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                openai_messages.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                openai_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                openai_messages.append({"role": "assistant", "content": msg.content})
            else:
                openai_messages.append({"role": "user", "content": str(msg.content)})

        # Call OpenAI
        response = self._openai_client.chat.completions.create(
            model=self.openai_model,
            messages=openai_messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stop=stop,
            **kwargs
        )

        # Convert to LangChain format
        message = AIMessage(content=response.choices[0].message.content)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    def _call_claude(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Call Claude via claude-agent-sdk (async wrapper)."""
        # Build prompt from messages
        prompt_parts = []
        system_prompt = None

        for msg in messages:
            if isinstance(msg, SystemMessage):
                system_prompt = msg.content
            elif isinstance(msg, HumanMessage):
                prompt_parts.append(f"User: {msg.content}")
            elif isinstance(msg, AIMessage):
                prompt_parts.append(f"Assistant: {msg.content}")

        # Combine into single prompt
        if system_prompt:
            prompt = f"System: {system_prompt}\n\n" + "\n\n".join(prompt_parts)
        else:
            prompt = "\n\n".join(prompt_parts)

        # Call Claude synchronously (wraps async query)
        response_text = self._query_claude_sync(prompt)

        # Convert to LangChain format
        message = AIMessage(content=response_text)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    def _query_claude_sync(self, prompt: str) -> str:
        """
        Call Claude CLI via plain stdin.

        Pipes the prompt as plain text to `claude --print` stdin.
        This bypasses both ARG_MAX (prompt is not a CLI argument) and the
        1MB per-message buffer of --input-format stream-json (no JSON framing).
        """
        result = subprocess.run(
            ["claude", "--print", "--model", self.claude_model],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            print(f"⚠️  Claude CLI exited with code {result.returncode}: {result.stderr[:200]}")
            return ""
        output = result.stdout.strip()
        if not output and result.stderr:
            print(f"⚠️  Claude CLI returned empty stdout. stderr: {result.stderr[:200]}")
        return output

    def get_usage_stats(self) -> dict:
        """Get usage statistics for this client."""
        return {
            "openai_calls": self._openai_calls,
            "claude_calls": self._claude_calls,
            "failures": self._failures,
            "total_calls": self._openai_calls + self._claude_calls,
            "primary_provider": "openai" if self._openai_client else "claude",
        }

    @property
    def _identifying_params(self) -> Mapping[str, Any]:
        """Get identifying parameters."""
        return {
            "model": self.openai_model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }


class FallbackEmbeddings(Embeddings):
    """
    LangChain-compatible embeddings with OpenAI → Local HuggingFace fallback.

    This embeddings model tries OpenAI first, and falls back to a local
    HuggingFace model (BAAI/bge-small-en-v1.5) if OpenAI fails.

    Features:
    - Inherits from Embeddings → LangChain-compatible
    - Works with RAGAS for similarity metrics
    - Automatic fallback on OpenAI failures
    - Tracks usage statistics

    Example:
        embeddings = FallbackEmbeddings()
        vectors = embeddings.embed_documents(["text1", "text2"])
        query_vector = embeddings.embed_query("search text")
    """

    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        openai_model: str = "text-embedding-ada-002",
        local_model: str = "BAAI/bge-small-en-v1.5"
    ):
        """Initialize the fallback embeddings model."""
        super().__init__()

        self.openai_api_key = openai_api_key
        self.openai_model = openai_model
        self.local_model = local_model

        # Get API key
        api_key = self.openai_api_key or os.getenv("OPENAI_API_KEY")

        # Initialize OpenAI client if key available
        self._openai_client = None
        if api_key:
            try:
                from langchain_openai import OpenAIEmbeddings
                self._openai_client = OpenAIEmbeddings(
                    api_key=api_key,
                    model=self.openai_model
                )
            except Exception as e:
                print(f"⚠️  Could not initialize OpenAI embeddings: {e}")

        # Initialize counters and state
        self._openai_calls = 0
        self._local_calls = 0
        self._failures = 0
        self._local_embeddings = None

    def _ensure_local_embeddings(self):
        """Lazy load local embeddings model."""
        if self._local_embeddings is None:
            print(f"📥 Loading local embeddings model: {self.local_model}")
            from langchain_huggingface import HuggingFaceEmbeddings
            self._local_embeddings = HuggingFaceEmbeddings(
                model_name=self.local_model,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            print(f"✅ Local embeddings model loaded")

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed documents with OpenAI → Local fallback."""
        # Try OpenAI first
        if self._openai_client:
            try:
                result = self._openai_client.embed_documents(texts)
                self._openai_calls += 1
                return result
            except Exception as e:
                print(f"⚠️  OpenAI embeddings failed: {str(e)[:100]}")
                print(f"🔄 Falling back to local embeddings ({self.local_model})...")

        # Fallback to local
        try:
            self._ensure_local_embeddings()
            result = self._local_embeddings.embed_documents(texts)
            self._local_calls += 1
            return result
        except Exception as e:
            self._failures += 1
            raise Exception(f"Both OpenAI and local embeddings failed. Local error: {e}")

    def embed_query(self, text: str) -> List[float]:
        """Embed query with OpenAI → Local fallback."""
        # Try OpenAI first
        if self._openai_client:
            try:
                result = self._openai_client.embed_query(text)
                self._openai_calls += 1
                return result
            except Exception as e:
                print(f"⚠️  OpenAI embeddings failed: {str(e)[:100]}")
                print(f"🔄 Falling back to local embeddings ({self.local_model})...")

        # Fallback to local
        try:
            self._ensure_local_embeddings()
            result = self._local_embeddings.embed_query(text)
            self._local_calls += 1
            return result
        except Exception as e:
            self._failures += 1
            raise Exception(f"Both OpenAI and local embeddings failed. Local error: {e}")

    def get_usage_stats(self) -> dict:
        """Get usage statistics for this embeddings client."""
        return {
            "openai_calls": self._openai_calls,
            "local_calls": self._local_calls,
            "failures": self._failures,
            "total_calls": self._openai_calls + self._local_calls,
            "primary_provider": "openai" if self._openai_client else "local",
            "local_model": self.local_model,
        }
