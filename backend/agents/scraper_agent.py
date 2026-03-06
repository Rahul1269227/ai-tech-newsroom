"""
Scraper Agent - Aggregates content from multiple sources

Fetches and consolidates:
- News articles (5-10 sources)
- Blog posts
- Official announcements
- Reddit discussions
- Technical documentation
"""
from typing import List, Dict, Any, Optional
import asyncio
from datetime import datetime
import httpx
from bs4 import BeautifulSoup

from config.settings import settings
from services.llm_service import LLMService


class ScraperAgent:
    """
    Agent responsible for deep content scraping and aggregation

    Separates scraping from writing for better quality
    """

    def __init__(self):
        self.llm = LLMService()
        self.timeout = httpx.Timeout(30.0)

    async def scrape_topic_content(
        self, topic: Dict[str, Any], source_limit: int = 10
    ) -> Dict[str, Any]:
        """
        Scrape comprehensive content for a topic

        Args:
            topic: Topic dict with title, category, news_articles
            source_limit: Max number of sources to scrape

        Returns:
            Aggregated content with sources
        """
        title = topic.get("title", "")
        print(f"🕷️ Scraping content for: {title}")

        scraped_content = {
            "topic": title,
            "category": topic.get("category"),
            "sources": [],
            "total_words": 0,
            "key_points": [],
            "quotes": [],
            "statistics": [],
            "links": [],
        }

        # Get news articles from topic
        news_articles = topic.get("news_articles", [])[:source_limit]

        # Scrape each article
        scrape_tasks = []
        for article in news_articles:
            task = self._scrape_article(article)
            scrape_tasks.append(task)

        # Run scraping in parallel
        results = await asyncio.gather(*scrape_tasks, return_exceptions=True)

        # Collect results
        successful_scrapes = 0
        for result in results:
            if isinstance(result, dict) and result.get("content"):
                scraped_content["sources"].append(result)
                scraped_content["total_words"] += result.get("word_count", 0)
                successful_scrapes += 1

        print(f"✅ Successfully scraped {successful_scrapes}/{len(news_articles)} sources")

        # Extract key information using LLM
        if scraped_content["sources"]:
            analysis = await self._analyze_scraped_content(scraped_content)
            scraped_content.update(analysis)

        return scraped_content

    async def _scrape_article(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        Scrape a single article

        Returns:
            Dict with content, metadata, and extracted text
        """
        url = article.get("url", "")
        title = article.get("title", "")

        result = {
            "url": url,
            "title": title,
            "source": article.get("source", ""),
            "published_at": article.get("published_at"),
            "content": "",
            "word_count": 0,
            "success": False,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                    },
                )

                if response.status_code == 200:
                    # Parse HTML
                    soup = BeautifulSoup(response.text, "html.parser")

                    # Remove script and style elements
                    for script in soup(["script", "style", "nav", "footer", "header"]):
                        script.decompose()

                    # Extract main content
                    # Try common article selectors
                    article_content = None
                    for selector in [
                        "article",
                        '[class*="article"]',
                        '[class*="content"]',
                        '[class*="post"]',
                        "main",
                    ]:
                        article_content = soup.select_one(selector)
                        if article_content:
                            break

                    if not article_content:
                        # Fallback to body
                        article_content = soup.find("body")

                    if article_content:
                        # Extract text
                        text = article_content.get_text(separator=" ", strip=True)

                        # Clean up
                        text = " ".join(text.split())  # Remove extra whitespace

                        # Limit to reasonable length
                        max_words = 2000
                        words = text.split()[:max_words]
                        text = " ".join(words)

                        result["content"] = text
                        result["word_count"] = len(words)
                        result["success"] = True

        except Exception as e:
            print(f"❌ Failed to scrape {url}: {str(e)[:100]}")
            result["error"] = str(e)

        return result

    async def _analyze_scraped_content(
        self, scraped_content: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use LLM to extract key insights from scraped content

        Extracts:
        - Key points (main takeaways)
        - Quotes (for attribution)
        - Statistics (numbers, data)
        - Important links
        """
        # Combine content from all sources
        all_content = []
        for source in scraped_content["sources"][:5]:  # Limit to top 5 for LLM
            content = source.get("content", "")
            if content:
                all_content.append(f"Source: {source['title']}\n{content[:1000]}")  # First 1000 chars

        combined_text = "\n\n---\n\n".join(all_content)

        # Use LLM to extract insights
        prompt = f"""Analyze these news articles and extract key information:

{combined_text}

Provide a JSON response with:
{{
    "key_points": [
        "main takeaway 1",
        "main takeaway 2",
        ...
    ],
    "quotes": [
        {{"text": "quote text", "source": "person or org"}},
        ...
    ],
    "statistics": [
        {{"value": "stat or number", "context": "what it means"}},
        ...
    ],
    "important_links": [
        {{"url": "link", "description": "what it is"}},
        ...
    ]
}}

Focus on:
- Concrete facts and data
- Expert quotes
- Key statistics
- Official statements
"""

        try:
            analysis = await self.llm.generate_json(
                system_prompt="You are a content analysis expert extracting key insights from articles.",
                user_prompt=prompt
            )

            return {
                "key_points": analysis.get("key_points", []),
                "quotes": analysis.get("quotes", []),
                "statistics": analysis.get("statistics", []),
                "important_links": analysis.get("important_links", []),
            }

        except Exception as e:
            print(f"❌ Error analyzing content: {e}")
            return {
                "key_points": [],
                "quotes": [],
                "statistics": [],
                "important_links": [],
            }

    async def scrape_product_info(
        self, product_name: str, category: str
    ) -> Dict[str, Any]:
        """
        Scrape product information for affiliate content

        Args:
            product_name: Name of product
            category: Product category

        Returns:
            Product details, specs, reviews summary
        """
        print(f"🛍️ Scraping product info: {product_name}")

        # Use LLM to find product info (simulated web search)
        prompt = f"""Provide detailed information about this product:

Product: {product_name}
Category: {category}

Include:
- Key specifications
- Price range
- Pros and cons
- Main features
- Target audience

Respond with JSON:
{{
    "name": "product name",
    "specs": ["spec 1", "spec 2", ...],
    "price_range": "price range",
    "pros": ["pro 1", "pro 2", ...],
    "cons": ["con 1", "con 2", ...],
    "features": ["feature 1", "feature 2", ...],
    "target_audience": "who it's for"
}}
"""

        try:
            product_info = await self.llm.generate_json(
                system_prompt="You are a product research specialist with expertise in tech products.",
                user_prompt=prompt
            )
            product_info["scraped_at"] = datetime.now().isoformat()
            return product_info

        except Exception as e:
            print(f"❌ Error scraping product info: {e}")
            return {}

    async def scrape_reddit_discussion(
        self, topic_title: str, subreddit: str = "technology"
    ) -> Dict[str, Any]:
        """
        Scrape Reddit discussion for community insights

        Args:
            topic_title: Topic to search for
            subreddit: Which subreddit to check

        Returns:
            Top comments and community sentiment
        """
        # Placeholder - would use PRAW (Reddit API) in production
        # For now, return structure

        return {
            "subreddit": subreddit,
            "topic": topic_title,
            "top_comments": [],
            "sentiment": "neutral",
            "community_opinion": "",
        }


# Global instance
scraper_agent = ScraperAgent()
