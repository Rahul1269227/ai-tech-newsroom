"""
Ranking Agent - Prioritizes topics by trend velocity and traffic potential

Scores topics based on:
- Trend velocity (Google Trends)
- Search volume potential
- Social engagement (Reddit, Twitter)
- Relevance to categories
- Competition level
"""
from typing import List, Dict, Any
from datetime import datetime, timedelta
import asyncio

from config.settings import settings
from services.llm_service import LLMService


class RankingAgent:
    """
    Agent responsible for ranking and prioritizing topics

    Ensures we write about topics with highest traffic/revenue potential
    """

    def __init__(self):
        self.llm = LLMService()

    async def rank_topics(
        self, topics: List[Dict[str, Any]], target_count: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Rank topics by potential and return top N

        Args:
            topics: List of topic dictionaries from search agent
            target_count: Number of top topics to return

        Returns:
            Sorted list of topics with scores
        """
        print(f"📊 Ranking {len(topics)} topics...")

        scored_topics = []

        for topic in topics:
            try:
                # Calculate composite score
                score = await self._calculate_topic_score(topic)

                topic["ranking_score"] = score["total_score"]
                topic["ranking_breakdown"] = score["breakdown"]
                topic["ranking_reasons"] = score["reasons"]

                scored_topics.append(topic)

            except Exception as e:
                print(f"❌ Error scoring topic {topic.get('title')}: {e}")
                # Give low default score
                topic["ranking_score"] = 30.0
                scored_topics.append(topic)

        # Sort by score (highest first)
        scored_topics.sort(key=lambda x: x.get("ranking_score", 0), reverse=True)

        # Log top topics
        print(f"\n🏆 Top {min(target_count, len(scored_topics))} Topics:")
        for i, topic in enumerate(scored_topics[:target_count]):
            score = topic.get("ranking_score", 0)
            title = topic.get("title", "Unknown")
            print(f"  {i+1}. [{score:.1f}] {title}")

        return scored_topics[:target_count]

    async def _calculate_topic_score(
        self, topic: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive score for a topic

        Score components:
        - Trend velocity (0-30 points): How fast is it trending?
        - Search volume (0-25 points): Estimated traffic potential
        - Social engagement (0-20 points): Reddit/Twitter activity
        - Relevance (0-15 points): Fit with our categories
        - Competition (0-10 points): Keyword difficulty

        Total: 0-100 points
        """
        breakdown = {}
        reasons = []

        # 1. Trend Velocity (0-30 points)
        velocity_score = self._score_trend_velocity(topic)
        breakdown["trend_velocity"] = velocity_score
        if velocity_score > 20:
            reasons.append("📈 High trending velocity")

        # 2. Search Volume (0-25 points)
        volume_score = await self._score_search_volume(topic)
        breakdown["search_volume"] = volume_score
        if volume_score > 15:
            reasons.append("🔍 High search potential")

        # 3. Social Engagement (0-20 points)
        social_score = self._score_social_engagement(topic)
        breakdown["social_engagement"] = social_score
        if social_score > 12:
            reasons.append("💬 Strong social buzz")

        # 4. Relevance (0-15 points)
        relevance_score = self._score_relevance(topic)
        breakdown["relevance"] = relevance_score
        if relevance_score > 10:
            reasons.append("🎯 Highly relevant")

        # 5. Competition (0-10 points - inverse of difficulty)
        competition_score = self._score_competition(topic)
        breakdown["competition"] = competition_score
        if competition_score > 7:
            reasons.append("🚀 Low competition")

        # Total score
        total_score = sum(breakdown.values())

        return {
            "total_score": round(total_score, 1),
            "breakdown": breakdown,
            "reasons": reasons,
        }

    def _score_trend_velocity(self, topic: Dict[str, Any]) -> float:
        """
        Score based on trend velocity (0-30 points)

        Uses topic metadata from search agent
        """
        # Get trend indicators
        reddit_score = topic.get("reddit_score", 0)
        news_count = len(topic.get("news_articles", []))

        # Higher velocity = more recent articles + higher Reddit score
        velocity = 0.0

        # Reddit score component (0-15 points)
        if reddit_score > 1000:
            velocity += 15
        elif reddit_score > 500:
            velocity += 12
        elif reddit_score > 100:
            velocity += 8
        else:
            velocity += max(0, reddit_score / 20)  # Up to 5 points

        # News count component (0-15 points)
        if news_count >= 10:
            velocity += 15
        elif news_count >= 5:
            velocity += 10
        elif news_count >= 2:
            velocity += 5
        else:
            velocity += max(0, news_count * 2)

        return min(velocity, 30.0)

    async def _score_search_volume(self, topic: Dict[str, Any]) -> float:
        """
        Score based on estimated search volume (0-25 points)

        Uses LLM to estimate potential search volume
        """
        title = topic.get("title", "")
        category = topic.get("category", "")

        # Use LLM to estimate search volume potential
        prompt = f"""Estimate the monthly search volume potential for this topic:

Topic: {title}
Category: {category}

Consider:
- Keyword popularity
- Related searches
- Seasonal trends
- Tech news cycle

Respond with a JSON object:
{{
    "estimated_monthly_searches": <number>,
    "confidence": <"low", "medium", "high">,
    "reasoning": "<brief explanation>"
}}
"""

        try:
            response = await self.llm.generate_json(
                system_prompt="You are a search volume estimation expert.",
                user_prompt=prompt
            )

            monthly_searches = response.get("estimated_monthly_searches", 0)
            confidence = response.get("confidence", "low")

            # Score based on estimated searches
            if monthly_searches > 100000:
                score = 25
            elif monthly_searches > 50000:
                score = 20
            elif monthly_searches > 10000:
                score = 15
            elif monthly_searches > 5000:
                score = 10
            else:
                score = max(0, monthly_searches / 1000)  # Up to 5 points

            # Reduce score for low confidence
            if confidence == "low":
                score *= 0.6
            elif confidence == "medium":
                score *= 0.8

            return min(score, 25.0)

        except Exception as e:
            print(f"❌ Error estimating search volume: {e}")
            # Default medium score
            return 12.0

    def _score_social_engagement(self, topic: Dict[str, Any]) -> float:
        """
        Score based on social media engagement (0-20 points)
        """
        reddit_score = topic.get("reddit_score", 0)
        reddit_comments = topic.get("reddit_comments", 0)

        engagement = 0.0

        # Reddit upvotes (0-12 points)
        if reddit_score > 5000:
            engagement += 12
        elif reddit_score > 1000:
            engagement += 10
        elif reddit_score > 500:
            engagement += 7
        else:
            engagement += min(reddit_score / 100, 5)

        # Reddit comments (0-8 points)
        if reddit_comments > 500:
            engagement += 8
        elif reddit_comments > 100:
            engagement += 6
        elif reddit_comments > 50:
            engagement += 4
        else:
            engagement += min(reddit_comments / 20, 3)

        return min(engagement, 20.0)

    def _score_relevance(self, topic: Dict[str, Any]) -> float:
        """
        Score based on relevance to our categories (0-15 points)
        """
        category = topic.get("category", "")
        title = topic.get("title", "").lower()

        # High-value categories
        high_value = ["ai", "mobile", "software"]
        medium_value = ["cloud", "security", "hardware"]
        low_value = ["startups"]

        base_score = 0.0
        if category.lower() in high_value:
            base_score = 15
        elif category.lower() in medium_value:
            base_score = 12
        elif category.lower() in low_value:
            base_score = 8
        else:
            base_score = 5

        # Boost for product mentions (better for affiliate revenue)
        product_keywords = ["iphone", "android", "macbook", "laptop", "phone", "app", "tool", "software"]
        if any(keyword in title for keyword in product_keywords):
            base_score = min(base_score + 3, 15)

        return base_score

    def _score_competition(self, topic: Dict[str, Any]) -> float:
        """
        Score based on competition level (0-10 points)

        Lower competition = higher score
        """
        news_count = len(topic.get("news_articles", []))

        # More news articles = higher competition
        if news_count > 20:
            return 3.0  # Very competitive
        elif news_count > 10:
            return 5.0  # Competitive
        elif news_count > 5:
            return 7.0  # Moderate
        else:
            return 10.0  # Low competition (good!)

    async def prioritize_for_revenue(
        self, topics: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Additional prioritization focused on revenue potential

        Boosts topics that:
        - Mention products (affiliate opportunity)
        - Have buying intent keywords
        - Are in high-CPM categories
        """
        for topic in topics:
            title = topic.get("title", "").lower()

            # Revenue boost multiplier
            revenue_multiplier = 1.0

            # Product mentions
            if any(word in title for word in ["best", "top", "review", "vs", "comparison"]):
                revenue_multiplier += 0.2

            # Buying intent
            if any(word in title for word in ["buy", "price", "deal", "discount", "sale"]):
                revenue_multiplier += 0.15

            # High-CPM categories
            if topic.get("category", "").lower() in ["mobile", "hardware"]:
                revenue_multiplier += 0.1

            # Apply boost
            if revenue_multiplier > 1.0:
                original_score = topic.get("ranking_score", 50)
                topic["ranking_score"] = original_score * revenue_multiplier
                topic["revenue_boosted"] = True
                topic["revenue_multiplier"] = revenue_multiplier

        # Re-sort by updated scores
        topics.sort(key=lambda x: x.get("ranking_score", 0), reverse=True)

        return topics


# Global instance
ranking_agent = RankingAgent()
