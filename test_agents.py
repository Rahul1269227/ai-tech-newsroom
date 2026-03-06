#!/usr/bin/env python3
"""
Test script to validate all agents work properly
"""
import asyncio
import sys
import os

# Add backend to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ai-tech-newsroom', 'backend'))

from services.llm_service import llm_service
from agents.writer_agent import writer_agent
from agents.reviewer_agent import reviewer_agent
from agents.seo_optimizer_agent import seo_optimizer_agent
from models import ArticleCategory


async def test_writer_agent():
    """Test writer agent JSON generation"""
    print("\n" + "="*60)
    print("Testing Writer Agent")
    print("="*60)

    try:
        article = await writer_agent.write_article(
            topic="AI News Update: Latest Developments",
            category=ArticleCategory.AI,
            research_data={"summary": "Recent AI news including new model releases and partnerships"}
        )

        # Check required fields
        required_fields = ['title', 'excerpt', 'content', 'keywords']
        missing = [f for f in required_fields if f not in article]

        if missing:
            print(f"❌ FAILED: Missing fields: {missing}")
            return False

        # Check for escaped characters
        content = article.get('content', '')
        if '\\ ' in content or '\\$' in content:
            print(f"❌ FAILED: Content has escaped characters")
            print(f"Content preview: {content[:200]}")
            return False

        print(f"✅ PASSED")
        print(f"Title: {article['title']}")
        print(f"Word count: {len(article['content'].split())}")
        return True

    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def test_reviewer_agent():
    """Test reviewer agent JSON generation"""
    print("\n" + "="*60)
    print("Testing Reviewer Agent")
    print("="*60)

    try:
        test_article = {
            "title": "Test Article",
            "content": "## Introduction\n\nThis is a test article about AI.\n\n## Main Content\n\nAI is advancing rapidly.",
            "category": "AI",
            "readability_score": 75
        }

        result = await reviewer_agent.review(test_article)

        # Check required fields
        required_fields = ['approved', 'quality_score', 'issues', 'suggestions']
        missing = [f for f in required_fields if f not in result]

        if missing:
            print(f"❌ FAILED: Missing fields: {missing}")
            return False

        print(f"✅ PASSED")
        print(f"Approved: {result['approved']}")
        print(f"Quality Score: {result['quality_score']}")
        print(f"Issues: {len(result['issues'])}")
        return True

    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def test_seo_agent():
    """Test SEO optimizer agent JSON generation"""
    print("\n" + "="*60)
    print("Testing SEO Optimizer Agent")
    print("="*60)

    try:
        test_article = {
            "title": "Test Article",
            "content": "## Introduction\n\nThis is a test article about AI.\n\n## Main Content\n\nAI is advancing rapidly.",
        }

        result = await seo_optimizer_agent.optimize(test_article, primary_keyword="AI")

        # Check required fields
        required_fields = ['meta_title', 'meta_description', 'seo_score', 'readability_score']
        missing = [f for f in required_fields if f not in result]

        if missing:
            print(f"❌ FAILED: Missing fields: {missing}")
            return False

        print(f"✅ PASSED")
        print(f"Meta Title: {result['meta_title']}")
        print(f"SEO Score: {result['seo_score']}")
        print(f"Readability Score: {result['readability_score']}")
        return True

    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("AGENT VALIDATION TEST SUITE")
    print("="*60)

    results = {}

    # Test each agent
    results['writer'] = await test_writer_agent()
    results['reviewer'] = await test_reviewer_agent()
    results['seo'] = await test_seo_agent()

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    for agent, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{agent.upper()}: {status}")

    all_passed = all(results.values())

    if all_passed:
        print("\n🎉 All agents working correctly!")
        return 0
    else:
        print("\n⚠️ Some agents failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
