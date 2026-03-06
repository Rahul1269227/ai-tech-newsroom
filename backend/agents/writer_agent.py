"""
Writer Agent - Creates high-quality tech articles from topics
"""
from typing import Dict, Any, List
from datetime import datetime
from slugify import slugify
import re

from config.prompts import WRITER_AGENT_PROMPT
from services.llm_service import llm_service
from agents.search_agent import search_agent
from models import ArticleCategory


class WriterAgent:
    """
    Agent responsible for writing comprehensive tech articles

    Process:
    1. Research the topic from multiple sources
    2. Generate well-structured article (800-1500 words)
    3. Create SEO-friendly title and excerpt
    4. Extract keywords and product mentions
    """

    async def write_article(
        self, topic: str, category: ArticleCategory, research_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Write a complete article on the given topic

        Args:
            topic: Topic to write about
            category: Article category (AI, Mobile, etc.)
            research_data: Optional pre-fetched research data

        Returns:
            Dictionary with article data
        """
        # Clean topic title to remove source attribution
        clean_topic = self._clean_topic_title(topic)

        # Research topic if no data provided
        if not research_data:
            research_data = await search_agent.get_topic_details(clean_topic)

        # Prepare research summary for LLM
        research_summary = self._prepare_research_summary(research_data)

        # Generate article using LLM
        prompt = WRITER_AGENT_PROMPT.format(
            topic=clean_topic, category=category.value, research_data=research_summary
        )

        try:
            result = await llm_service.generate_json(
                system_prompt="You are an expert tech journalist with deep knowledge in AI, software, and technology trends. Write engaging, informative articles.",
                user_prompt=prompt,
                temperature=0.7,
            )

            # Extract and validate article data
            article_title = result.get("title", clean_topic)
            # Clean the generated title too (in case LLM added sources)
            article_title = self._clean_topic_title(article_title)

            article = {
                "title": article_title,
                "slug": slugify(article_title),
                "content": result.get("content", ""),
                "excerpt": result.get("excerpt", ""),
                "category": category.value,
                "keywords": result.get("keywords", []),
                "products": result.get("products", []),
                "word_count": self._count_words(result.get("content", "")),
                "meta_title": self._generate_meta_title(article_title),
                "meta_description": result.get("excerpt", "")[:160],
            }

            # Validate article meets requirements
            if article["word_count"] < 800:
                # Article too short, ask LLM to expand
                article = await self._expand_article(article, clean_topic, research_summary)

            return article

        except Exception as e:
            print(f"Error writing article: {e}")
            # Return fallback article
            return self._create_fallback_article(clean_topic, category)

    async def _expand_article(
        self, article: Dict[str, Any], topic: str, research_data: str
    ) -> Dict[str, Any]:
        """Expand a short article to meet word count requirements"""
        expansion_prompt = f"""
The following article about "{topic}" is too short ({article['word_count']} words).
Expand it to at least 1000 words by:
1. Adding more detailed explanations
2. Including real-world examples
3. Adding expert perspectives
4. Discussing implications and future outlook

Current article:
{article['content']}

Research data:
{research_data}

Return the expanded article in the same JSON format.
"""

        try:
            result = await llm_service.generate_json(
                system_prompt="You are a tech content expert. Expand articles while maintaining quality and relevance.",
                user_prompt=expansion_prompt,
                temperature=0.7,
            )

            article["content"] = result.get("content", article["content"])
            article["word_count"] = self._count_words(article["content"])

            return article
        except:
            return article

    def _prepare_research_summary(self, research_data: Dict[str, Any]) -> str:
        """Format research data for LLM consumption"""
        summary_parts = []

        # Add topic
        if research_data.get("topic"):
            summary_parts.append(f"Topic: {research_data['topic']}\n")

        # Add articles
        if research_data.get("articles"):
            summary_parts.append("Recent Articles:\n")
            for i, article in enumerate(research_data["articles"][:5], 1):
                summary_parts.append(
                    f"{i}. {article.get('title', 'N/A')}\n"
                    f"   Source: {article.get('source', 'Unknown')}\n"
                    f"   {article.get('description', 'N/A')}\n"
                )

        # Add key points if available
        if research_data.get("key_points"):
            summary_parts.append("\nKey Points:\n")
            for point in research_data["key_points"]:
                summary_parts.append(f"- {point}\n")

        return "\n".join(summary_parts) if summary_parts else "No research data available"

    def _count_words(self, text: str) -> int:
        """Count words in text"""
        # Remove markdown syntax for accurate count
        clean_text = re.sub(r"[#*`\[\]()]+", "", text)
        words = clean_text.split()
        return len(words)

    def _generate_meta_title(self, title: str) -> str:
        """Generate SEO-friendly meta title (50-60 chars)"""
        if len(title) <= 60:
            return title

        # Truncate and add ellipsis
        return title[:57] + "..."

    def _create_fallback_article(
        self, topic: str, category: ArticleCategory
    ) -> Dict[str, Any]:
        """Create a basic article structure when LLM fails"""
        # Remove source attribution from topic
        clean_topic = self._clean_topic_title(topic)

        return {
            "title": clean_topic,
            "slug": slugify(clean_topic),
            "content": f"# {clean_topic}\n\nAn in-depth look at {clean_topic} in the {category.value} space.",
            "excerpt": f"Explore the latest developments in {clean_topic}.",
            "category": category.value,
            "keywords": [clean_topic.lower()],
            "products": [],
            "word_count": 50,
            "meta_title": clean_topic,
            "meta_description": f"Explore the latest developments in {clean_topic}.",
        }

    def _clean_topic_title(self, topic: str) -> str:
        """Remove source attribution and clean up topic title"""
        import re

        # Remove source names (various formats):
        # - "- 9to5Google", "- Bloomberg.com", "- TechCrunch", etc.
        # Match: dash/em-dash followed by website/publication name at end of string
        topic = re.sub(r'\s*[-–—]\s*[\w\-\.]+(?:\.com|\.org|\.net)?\s*$', '', topic, flags=re.IGNORECASE)

        # Also remove common source prefixes like "via", "from", etc.
        topic = re.sub(r'\s*(?:via|from|by)\s+[\w\-\.]+\s*$', '', topic, flags=re.IGNORECASE)

        # Remove "Understanding" prefix if present
        topic = re.sub(r'^Understanding\s+', '', topic, flags=re.IGNORECASE)

        # Clean up extra whitespace
        topic = ' '.join(topic.split())

        return topic.strip()

    async def generate_title_variations(
        self, title: str, count: int = 5
    ) -> List[str]:
        """
        Generate alternative titles for A/B testing

        Args:
            title: Original title
            count: Number of variations to generate

        Returns:
            List of alternative titles
        """
        prompt = f"""
Generate {count} alternative headlines for this article title: "{title}"

Requirements:
- Keep them under 60 characters
- Make them click-worthy but not clickbait
- Vary the style (question, how-to, listicle, etc.)
- Maintain the core topic

Return as a JSON array of strings.
"""

        try:
            result = await llm_service.generate_text(
                system_prompt="You are a headline optimization expert.",
                user_prompt=prompt,
                temperature=0.9,  # Higher temp for creativity
            )

            # Parse JSON array
            import json

            titles = json.loads(result.strip())
            return titles if isinstance(titles, list) else [title]

        except:
            return [title]

    async def improve_readability(self, content: str) -> str:
        """
        Improve article readability

        Args:
            content: Article content

        Returns:
            Improved content
        """
        prompt = f"""
Improve the readability of this article:

{content}

Make it:
1. More scannable (add bullet points, shorter paragraphs)
2. More engaging (add questions, examples)
3. Easier to understand (simplify complex terms)
4. Better structured (clear headings)

Return the improved article in markdown format.
"""

        try:
            improved = await llm_service.generate_text(
                system_prompt="You are a content editor specializing in readability.",
                user_prompt=prompt,
                temperature=0.5,
            )
            return improved

        except:
            return content

    async def create_listicle(
        self, topic: str, count: int = 10, category: ArticleCategory = ArticleCategory.AI
    ) -> Dict[str, Any]:
        """
        Create a listicle-style article (Top 5, Top 10, etc.)

        Args:
            topic: Topic for the listicle
            count: Number of items in the list
            category: Article category

        Returns:
            Article dictionary
        """
        prompt = f"""
Write a comprehensive listicle article: "Top {count} {topic}"

Category: {category.value}

Structure:
1. Brief introduction (2-3 sentences)
2. Each item should have:
   - Clear heading
   - 2-3 paragraphs of explanation
   - Why it matters
   - Key features/benefits
3. Conclusion with key takeaway

Make it informative, engaging, and SEO-friendly.
Include specific examples and data where relevant.

Return in JSON format:
{{
    "title": "Top {count} {topic}",
    "excerpt": "Brief summary",
    "content": "Full article in markdown",
    "keywords": ["keyword1", "keyword2"],
    "products": ["product1", "product2"]
}}
"""

        try:
            result = await llm_service.generate_json(
                system_prompt="You are a tech journalist specializing in listicle content.",
                user_prompt=prompt,
                temperature=0.7,
            )

            return {
                "title": result.get("title", f"Top {count} {topic}"),
                "slug": slugify(result.get("title", topic)),
                "content": result.get("content", ""),
                "excerpt": result.get("excerpt", ""),
                "category": category.value,
                "keywords": result.get("keywords", []),
                "products": result.get("products", []),
                "word_count": self._count_words(result.get("content", "")),
                "meta_title": self._generate_meta_title(result.get("title", topic)),
                "meta_description": result.get("excerpt", "")[:160],
            }

        except Exception as e:
            print(f"Error creating listicle: {e}")
            return self._create_fallback_article(f"Top {count} {topic}", category)


# Singleton instance
writer_agent = WriterAgent()
