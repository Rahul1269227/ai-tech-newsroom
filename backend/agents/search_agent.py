"""
Search Agent - Discovers trending topics from multiple sources
"""
from typing import List, Dict, Any
import asyncio
from datetime import datetime, timedelta
import httpx
from newsapi import NewsApiClient

from config.settings import settings
from config.prompts import SEARCH_AGENT_PROMPT
from services.llm_service import llm_service
from models import ArticleCategory


class SearchAgent:
    """
    Agent responsible for discovering trending topics in tech

    Data sources:
    - NewsAPI (tech news)
    - Reddit (r/technology, r/programming, r/artificial)
    - Twitter/X trending hashtags (if configured)
    - Google Trends (via API)
    """

    def __init__(self):
        self.news_api = NewsApiClient(api_key=settings.NEWS_API_KEY)

    async def discover_topics(
        self, categories: List[ArticleCategory] = None, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Discover trending topics across all sources

        Args:
            categories: Optional list of categories to focus on
            limit: Maximum number of topics to return

        Returns:
            List of topic dictionaries with trend scores
        """
        if categories is None:
            categories = list(ArticleCategory)

        # Gather data from all sources concurrently
        tasks = [
            self._fetch_news_api_trends(),
            self._fetch_reddit_trends(),
            self._fetch_techcrunch_trends(),
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Combine and filter results
        all_trends = []
        for result in results:
            if isinstance(result, list):
                all_trends.extend(result)

        # Use LLM to analyze and rank topics
        ranked_topics = await self._rank_topics_with_llm(all_trends, categories, limit)

        return ranked_topics

    async def _fetch_news_api_trends(self) -> List[Dict[str, Any]]:
        """Fetch trending tech news from NewsAPI"""
        try:
            # Run blocking NewsAPI call in thread pool to avoid blocking event loop
            top_headlines = await asyncio.to_thread(
                self.news_api.get_top_headlines,
                category="technology",
                language="en",
                page_size=20
            )

            trends = []
            for article in top_headlines.get("articles", []):
                trends.append(
                    {
                        "title": article["title"],
                        "description": article.get("description", ""),
                        "source": "newsapi",
                        "url": article["url"],
                        "published_at": article["publishedAt"],
                    }
                )

            return trends
        except Exception as e:
            print(f"Error fetching NewsAPI trends: {e}")
            return []

    async def _fetch_reddit_trends(self) -> List[Dict[str, Any]]:
        """Fetch trending topics from tech subreddits"""
        try:
            if not settings.REDDIT_CLIENT_ID:
                return []

            # This is a placeholder - would need praw library
            # import praw
            # reddit = praw.Reddit(...)
            # Fetch top posts from r/technology, r/programming, etc.

            return []
        except Exception as e:
            print(f"Error fetching Reddit trends: {e}")
            return []

    async def _fetch_techcrunch_trends(self) -> List[Dict[str, Any]]:
        """Scrape trending topics from TechCrunch"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://techcrunch.com/", timeout=10.0, follow_redirects=True
                )

                if response.status_code == 200:
                    # Simple extraction - in production, use BeautifulSoup
                    # This is a placeholder
                    return []
        except Exception as e:
            print(f"Error fetching TechCrunch trends: {e}")
            return []

    async def _rank_topics_with_llm(
        self,
        trends: List[Dict[str, Any]],
        categories: List[ArticleCategory],
        limit: int,
    ) -> List[Dict[str, Any]]:
        """
        Use LLM to analyze trends and return top topics

        Args:
            trends: Raw trend data from various sources
            categories: Categories to focus on
            limit: Number of topics to return

        Returns:
            Ranked list of topics with metadata
        """
        if not trends:
            return []

        # Prepare data for LLM
        sources_data = "\n\n".join(
            [
                f"Source: {t['source']}\nTitle: {t['title']}\nDescription: {t.get('description', 'N/A')}"
                for t in trends[:50]  # Limit to avoid token overflow
            ]
        )

        prompt = SEARCH_AGENT_PROMPT.format(sources_data=sources_data)

        try:
            result = await llm_service.generate_json(
                system_prompt="You are a trending topic analysis expert.",
                user_prompt=prompt,
                temperature=0.3,
            )

            topics = result.get("topics", [])

            # Filter by categories if specified
            if categories:
                category_names = [c.value for c in categories]
                topics = [t for t in topics if t.get("category") in category_names]

            # Add news articles to each topic for scraping
            for topic in topics:
                topic_title = topic.get("title", "")
                # Find related news articles from trends
                related_articles = [
                    {
                        "url": t["url"],
                        "title": t["title"],
                        "source": t["source"],
                        "published_at": t.get("published_at"),
                        "description": t.get("description", ""),
                    }
                    for t in trends
                    if self._is_related(topic_title, t["title"])
                ][:10]  # Limit to 10 articles per topic

                topic["news_articles"] = related_articles
                topic["reddit_score"] = 0  # Default for ranking agent
                topic["reddit_comments"] = 0

            # Sort by trend score and limit
            topics.sort(key=lambda x: x.get("trend_score", 0), reverse=True)
            return topics[:limit]

        except Exception as e:
            print(f"Error ranking topics with LLM: {e}")
            # Fallback: return raw trends with news articles
            fallback_topics = []
            for t in trends[:limit]:
                fallback_topics.append({
                    "title": t["title"],
                    "category": "AI",  # Default
                    "trend_score": 50,
                    "keywords": [],
                    "sources": [t["source"]],
                    "news_articles": [{
                        "url": t["url"],
                        "title": t["title"],
                        "source": t["source"],
                        "published_at": t.get("published_at"),
                        "description": t.get("description", ""),
                    }],
                    "reddit_score": 0,
                    "reddit_comments": 0,
                })
            return fallback_topics

    def _is_related(self, topic_title: str, article_title: str) -> bool:
        """Check if article is related to topic"""
        # Simple keyword matching
        topic_words = set(topic_title.lower().split())
        article_words = set(article_title.lower().split())

        # Remove common words
        common_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with"}
        topic_words -= common_words
        article_words -= common_words

        # Check for overlap
        overlap = len(topic_words & article_words)
        return overlap >= 2 or any(word in article_title.lower() for word in topic_words if len(word) > 4)

    async def get_topic_details(self, topic: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific topic for article writing

        Args:
            topic: Topic to research

        Returns:
            Dictionary with research data
        """
        # Search NewsAPI for recent articles on this topic
        try:
            # Format date as YYYY-MM-DD (NewsAPI requirement)
            from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

            # Run blocking NewsAPI call in thread pool
            articles = await asyncio.to_thread(
                self.news_api.get_everything,
                q=topic,
                language="en",
                sort_by="relevancy",
                page_size=10,
                from_param=from_date,
            )

            research_data = {
                "topic": topic,
                "articles": [],
                "key_points": [],
                "sources": [],
            }

            for article in articles.get("articles", []):
                research_data["articles"].append(
                    {
                        "title": article["title"],
                        "description": article.get("description", ""),
                        "content": article.get("content", ""),
                        "source": article["source"]["name"],
                        "url": article["url"],
                        "published_at": article["publishedAt"],
                    }
                )

            return research_data

        except Exception as e:
            print(f"Error getting topic details: {e}")
            return {"topic": topic, "articles": [], "key_points": [], "sources": []}


# Singleton instance
search_agent = SearchAgent()
