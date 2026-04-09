#!/usr/bin/env python3
"""
Test script for FallbackChatModel.

Tests:
1. Basic functionality (.predict() method)
2. LangChain compatibility (.invoke() method)
3. OpenAI → Claude fallback behavior
4. Usage statistics tracking
"""

import os
import sys


def test_basic_predict():
    """Test basic .predict() method."""
    print("=" * 70)
    print("TEST 1: Basic .predict() Method")
    print("=" * 70)

    from utils.llm_client import FallbackChatModel

    llm = FallbackChatModel()

    try:
        response = llm.predict("What is 2+2? Answer with just the number.")
        print(f"✅ Response: {response}")
        print(f"📊 Stats: {llm.get_usage_stats()}")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_langchain_invoke():
    """Test LangChain .invoke() method."""
    print("\n" + "=" * 70)
    print("TEST 2: LangChain .invoke() Method")
    print("=" * 70)

    from utils.llm_client import FallbackChatModel
    from langchain.schema import HumanMessage, SystemMessage

    llm = FallbackChatModel()

    try:
        messages = [
            SystemMessage(content="You are a helpful math assistant."),
            HumanMessage(content="What is 3+3? Answer with just the number."),
        ]

        response = llm.invoke(messages)
        print(f"✅ Response: {response.content}")
        print(f"📊 Stats: {llm.get_usage_stats()}")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fallback_behavior():
    """Test fallback from OpenAI to Claude."""
    print("\n" + "=" * 70)
    print("TEST 3: Fallback Behavior (Force OpenAI to Fail)")
    print("=" * 70)

    from utils.llm_client import FallbackChatModel

    # Create client with invalid OpenAI key to force fallback
    llm = FallbackChatModel(openai_api_key="sk-invalid-key-for-testing")

    try:
        response = llm.predict("What is 5+5? Answer with just the number.")
        print(f"✅ Response: {response}")
        print(f"📊 Stats: {llm.get_usage_stats()}")

        stats = llm.get_usage_stats()
        if stats["claude_calls"] > 0:
            print(f"✅ Fallback worked! Used Claude after OpenAI failed.")
            return True
        else:
            print(f"⚠️  Expected Claude fallback but didn't happen")
            return False

    except Exception as e:
        print(f"❌ Fallback failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_reusability():
    """Test that client can be reused for multiple calls."""
    print("\n" + "=" * 70)
    print("TEST 4: Client Reusability")
    print("=" * 70)

    from utils.llm_client import FallbackChatModel

    llm = FallbackChatModel()

    queries = [
        "What is 1+1?",
        "What is 2+2?",
        "What is 3+3?",
    ]

    try:
        for i, query in enumerate(queries, 1):
            response = llm.predict(query)
            print(f"  Query {i}: {response[:50]}...")

        print(f"\n📊 Final Stats: {llm.get_usage_stats()}")
        print(f"✅ Client successfully reused for {len(queries)} queries")
        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all tests."""
    print("\n🧪 Testing FallbackChatModel\n")

    # Check API keys
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    print(f"API Keys Available:")
    print(f"  OpenAI: {'✅' if has_openai else '❌'}")
    print()

    if not has_openai:
        print("⚠️  No OpenAI key - will use Claude fallback for all tests")
        print()

    # Run tests
    results = []
    results.append(("Basic .predict()", test_basic_predict()))
    results.append(("LangChain .invoke()", test_langchain_invoke()))
    results.append(("Fallback behavior", test_fallback_behavior()))
    results.append(("Reusability", test_reusability()))

    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)

    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")

    total_passed = sum(1 for _, passed in results if passed)
    total_tests = len(results)

    print(f"\nResults: {total_passed}/{total_tests} tests passed")

    if total_passed == total_tests:
        print("✅ ALL TESTS PASSED!")
        return 0
    else:
        print("❌ SOME TESTS FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
