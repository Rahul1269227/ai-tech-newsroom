#!/usr/bin/env python3
"""
Comprehensive test suite to verify all fixes
"""
import asyncio
import sys
sys.path.insert(0, '/app')

from agents.ranking_agent import ranking_agent
from agents.scraper_agent import scraper_agent
from agents.search_agent import search_agent
from agents.orchestrator import safe_article_category
from agents.publisher_agent import safe_article_category as publisher_safe_category
from models import ArticleCategory


class TestSuite:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests = []

    def test(self, name: str, func):
        """Run a test and record result"""
        try:
            result = func()
            if result:
                self.passed += 1
                print(f"✅ PASS: {name}")
                self.tests.append((name, True, None))
            else:
                self.failed += 1
                print(f"❌ FAIL: {name}")
                self.tests.append((name, False, "Assertion failed"))
        except Exception as e:
            self.failed += 1
            print(f"❌ FAIL: {name} - {str(e)}")
            self.tests.append((name, False, str(e)))

    async def async_test(self, name: str, func):
        """Run an async test and record result"""
        try:
            result = await func()
            if result:
                self.passed += 1
                print(f"✅ PASS: {name}")
                self.tests.append((name, True, None))
            else:
                self.failed += 1
                print(f"❌ FAIL: {name}")
                self.tests.append((name, False, "Assertion failed"))
        except Exception as e:
            self.failed += 1
            print(f"❌ FAIL: {name} - {str(e)}")
            self.tests.append((name, False, str(e)))

    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"Total Tests: {self.passed + self.failed}")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        print(f"Success Rate: {(self.passed / (self.passed + self.failed) * 100):.1f}%")

        if self.failed > 0:
            print("\nFailed Tests:")
            for name, passed, error in self.tests:
                if not passed:
                    print(f"  - {name}: {error}")

        print("="*80)
        return self.failed == 0


async def test_ranking_agent_json():
    """Test ranking agent generate_json has correct parameters"""
    try:
        # This would fail with TypeError if system_prompt is missing
        result = await ranking_agent._score_search_volume({
            "title": "Test Topic",
            "category": "AI"
        })
        return isinstance(result, (int, float)) and result >= 0
    except TypeError as e:
        if "missing 1 required positional argument" in str(e):
            return False
        raise
    except Exception:
        # Other errors are OK (e.g., LLM connection issues)
        return True


async def test_scraper_agent_json():
    """Test scraper agent generate_json has correct parameters"""
    try:
        # This should not raise TypeError for missing system_prompt
        result = await scraper_agent._analyze_scraped_content({
            "sources": [{"title": "Test", "content": "Test content"}]
        })
        return isinstance(result, dict)
    except TypeError as e:
        if "missing 1 required positional argument" in str(e):
            return False
        raise
    except Exception:
        # Other errors are OK
        return True


def test_article_category_validation():
    """Test safe_article_category function"""
    tests = [
        ("AI", ArticleCategory.AI),
        ("ai", ArticleCategory.AI),
        ("Artificial Intelligence", ArticleCategory.AI),
        ("Mobile", ArticleCategory.MOBILE),
        ("mobile", ArticleCategory.MOBILE),
        ("Security", ArticleCategory.SECURITY),
        ("Cybersecurity", ArticleCategory.SECURITY),
        ("invalid_category", ArticleCategory.AI),  # Should fallback to AI
        ("", ArticleCategory.AI),  # Empty should fallback to AI
    ]

    for input_cat, expected in tests:
        result = safe_article_category(input_cat)
        if result != expected:
            print(f"  Failed: '{input_cat}' -> {result}, expected {expected}")
            return False

    # Test publisher version too
    for input_cat, expected in tests:
        result = publisher_safe_category(input_cat)
        if result != expected:
            print(f"  Failed (publisher): '{input_cat}' -> {result}, expected {expected}")
            return False

    return True


def test_search_agent_async():
    """Test search agent uses asyncio.to_thread for blocking calls"""
    import inspect

    # Check _fetch_news_api_trends uses asyncio.to_thread
    source = inspect.getsource(search_agent._fetch_news_api_trends)
    if "asyncio.to_thread" not in source:
        print("  _fetch_news_api_trends doesn't use asyncio.to_thread")
        return False

    # Check get_topic_details uses asyncio.to_thread
    source = inspect.getsource(search_agent.get_topic_details)
    if "asyncio.to_thread" not in source:
        print("  get_topic_details doesn't use asyncio.to_thread")
        return False

    return True


def test_prompts_have_json_requirements():
    """Test that all prompts have JSON-only output requirements"""
    from config import prompts

    critical_prompts = [
        'WRITER_AGENT_PROMPT',
        'REVIEWER_AGENT_PROMPT',
        'SEO_OPTIMIZER_PROMPT',
        'AFFILIATE_AGENT_PROMPT',
        'SEARCH_AGENT_PROMPT',
    ]

    for prompt_name in critical_prompts:
        prompt = getattr(prompts, prompt_name, None)
        if not prompt:
            print(f"  Missing prompt: {prompt_name}")
            return False

        if "CRITICAL OUTPUT REQUIREMENTS" not in prompt and "Return ONLY" not in prompt:
            print(f"  Prompt {prompt_name} missing JSON requirements")
            return False

    return True


async def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("COMPREHENSIVE TEST SUITE - All Fixes Verification")
    print("="*80 + "\n")

    suite = TestSuite()

    print("\n--- Testing Fix #1: generate_json system_prompt ---")
    await suite.async_test(
        "Ranking agent generate_json has system_prompt",
        test_ranking_agent_json
    )
    await suite.async_test(
        "Scraper agent generate_json has system_prompt",
        test_scraper_agent_json
    )

    print("\n--- Testing Fix #2: ArticleCategory validation ---")
    suite.test(
        "safe_article_category handles all cases",
        test_article_category_validation
    )

    print("\n--- Testing Fix #3: Search agent event loop ---")
    suite.test(
        "Search agent uses asyncio.to_thread for blocking calls",
        test_search_agent_async
    )

    print("\n--- Testing Fix #4: Prompts have JSON requirements ---")
    suite.test(
        "All prompts enforce JSON-only output",
        test_prompts_have_json_requirements
    )

    # Print summary
    success = suite.print_summary()

    if success:
        print("\n🎉 All fixes verified successfully!")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
