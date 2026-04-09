"""Utility modules for RAG evaluation framework."""

from .llm_client import FallbackChatModel, FallbackEmbeddings

__all__ = ["FallbackChatModel", "FallbackEmbeddings"]
